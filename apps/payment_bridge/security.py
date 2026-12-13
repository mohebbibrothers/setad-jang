"""HMAC v1: method/path/body-bound requests; persistent replay prevention."""

import hashlib
import hmac
import re
import time
from functools import wraps

from django.conf import settings
from django.db import IntegrityError, transaction
from django.http import JsonResponse

from .models import BridgeNonce


def signed_endpoint(view):
    """Verify the request signature, timestamp, key, and persistent one-use nonce."""

    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not getattr(settings, "PAYMENT_BRIDGE_ENABLED", False):
            return JsonResponse({"code": "bridge_disabled"}, status=503)
        if request.method != "POST":
            return JsonResponse({"code": "method_not_allowed"}, status=405)
        if len(request.body) > 8192 or request.META.get("QUERY_STRING"):
            return JsonResponse({"code": "invalid_request"}, status=400)
        kid = request.headers.get("X-Bridge-Key", "")
        stamp = request.headers.get("X-Bridge-Time", "")
        nonce = request.headers.get("X-Bridge-Nonce", "")
        signature = request.headers.get("X-Bridge-Signature", "")
        key = getattr(settings, "PAYMENT_BRIDGE_KEYS", {}).get(kid, "")
        if (
            not isinstance(key, str)
            or len(key) < 32
            or not re.fullmatch(r"[0-9]{10}", stamp)
            or not re.fullmatch(r"[a-f0-9]{32}", nonce)
        ):
            return JsonResponse({"code": "unauthorized"}, status=401)
        canonical = "\n".join(
            [stamp, nonce, request.method, request.path, hashlib.sha256(request.body).hexdigest()]
        )
        expected = hmac.new(key.encode(), canonical.encode(), hashlib.sha256).hexdigest()
        if abs(time.time() - int(stamp)) > 90 or not hmac.compare_digest(signature, expected):
            return JsonResponse({"code": "unauthorized"}, status=401)
        digest = hashlib.sha256(f"{kid}:{nonce}".encode()).hexdigest()
        try:
            with transaction.atomic():
                BridgeNonce.objects.create(digest=digest)
        except IntegrityError:
            return JsonResponse({"code": "replay"}, status=409)
        return view(request, *args, **kwargs)

    return wrapped
