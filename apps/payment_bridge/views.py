"""Validate HTTP input and delegate financial writes to bridge services."""

import json
from uuid import UUID

from django.conf import settings
from django.db import transaction
from django.http import Http404, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from django.views.decorators.http import require_http_methods

from .models import BridgePayment
from .security import signed_endpoint
from .services import get_or_create_order, launch, reconcile, result_url, snapshot

_INPUT_ERRORS = (TypeError, KeyError, ValueError)


def read_json(request):
    """Read a JSON object while rejecting malformed or non-object request bodies."""
    try:
        body = json.loads(request.body)
        if not isinstance(body, dict):
            raise ValueError
        return body
    except ValueError:
        return None


@csrf_exempt
@never_cache
@signed_endpoint
def create(request):
    """Validate an authenticated order request and return its idempotent snapshot."""
    body = read_json(request)
    try:
        order_id = UUID(str(body["order_id"]))
        amount = body["amount_rial"]
        if type(amount) is not int or not 10000 <= amount <= 4_000_000_000 or amount % 10:
            raise ValueError
    except _INPUT_ERRORS:
        return JsonResponse({"code": "invalid_order"}, status=400)
    if not getattr(settings, "PAYMENT_BRIDGE_ACCEPT_NEW", True):
        existing = BridgePayment.objects.filter(order_id=order_id).first()
        if existing is None:
            return JsonResponse({"code": "new_payments_paused"}, status=503)
        if existing.amount_rial != amount:
            return JsonResponse({"code": "order_conflict"}, status=409)
        return JsonResponse(snapshot(existing))
    payment = get_or_create_order(order_id, amount)
    if payment.amount_rial != amount:
        return JsonResponse({"code": "order_conflict"}, status=409)
    return JsonResponse(snapshot(payment))


@csrf_exempt
@never_cache
@signed_endpoint
def status(request):
    """Reconcile an authenticated authority before reporting its current state."""
    body = read_json(request)
    try:
        authority = UUID(str(body["authority"]))
    except _INPUT_ERRORS:
        return JsonResponse({"code": "invalid_authority"}, status=400)
    get_object_or_404(BridgePayment, pk=authority)
    return JsonResponse(snapshot(reconcile(authority)))


@transaction.non_atomic_requests
@never_cache
@csrf_protect
@require_http_methods(["GET", "POST"])
def start(request, authority):
    """Require CSRF-protected consent before starting a configured bank session."""
    if not getattr(settings, "PAYMENT_BRIDGE_ENABLED", False):
        raise Http404
    payment = get_object_or_404(BridgePayment, pk=authority)
    if request.method == "POST":
        redirect_url = launch(authority)
        if redirect_url:
            response = HttpResponseRedirect(redirect_url)
            response.status_code = 303
            response["Referrer-Policy"] = "no-referrer"
            return response
        payment.refresh_from_db()
    response = render(
        request,
        "payment_bridge/start.html",
        {
            "payment": payment,
            "amount_toman": f"{payment.amount_rial // 10:,}",
            "can_start": (
                payment.state == "pending"
                or (payment.state == "new" and getattr(settings, "PAYMENT_BRIDGE_ACCEPT_NEW", True))
            )
            and payment.expires_at > timezone.now(),
            "paused": payment.state == "new"
            and not getattr(settings, "PAYMENT_BRIDGE_ACCEPT_NEW", True),
            "result_url": result_url(authority),
        },
    )
    response["Referrer-Policy"] = "no-referrer"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response


@never_cache
@require_http_methods(["GET"])
def callback(request):
    """Treat callback input as a lookup hint and verify the bank state server-side."""
    if not getattr(settings, "PAYMENT_BRIDGE_ENABLED", False):
        raise Http404
    # success/status/orderId in a public URL are not financial evidence.
    track = request.GET.get("trackId", "")
    if not track.isascii() or not track.isdecimal() or len(track) > 40:
        raise Http404
    payment = get_object_or_404(BridgePayment, track_id=track)
    reconcile(payment.pk)
    response = HttpResponseRedirect(result_url(payment.pk))
    response["Referrer-Policy"] = "no-referrer"
    return response
