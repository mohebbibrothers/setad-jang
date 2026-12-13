"""Money transitions. A crash/timeout during creation NEVER triggers a new charge."""

from datetime import timedelta
from urllib.parse import urlencode, urlsplit

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import transaction
from django.utils import timezone

from apps.madadkar.payment_providers.zibal import ZibalProvider

from .models import BridgePayment


def origin():
    """Return the trusted HTTPS bank callback origin from server configuration."""
    value = settings.PAYMENT_BRIDGE_PUBLIC_ORIGIN.rstrip("/")
    parsed = urlsplit(value)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.path
        or parsed.query
        or parsed.fragment
        or parsed.port not in (None, 443)
    ):
        raise ImproperlyConfigured("PAYMENT_BRIDGE_PUBLIC_ORIGIN must be an HTTPS origin")
    return value


def result_url(authority):
    # Destination is deployment configuration, never browser/request input.
    """Construct a fixed Hamsahm result URL without trusting browser destinations."""
    target = settings.PAYMENT_BRIDGE_RESULT_URL
    parsed = urlsplit(target)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.port not in (None, 443)
    ):
        raise ImproperlyConfigured("PAYMENT_BRIDGE_RESULT_URL must be a fixed HTTPS URL")
    return f"{target}?{urlencode({'authority': str(authority)})}"


def provider():
    """Create the bridge-specific bank adapter without using Madadkar credentials."""
    return ZibalProvider(merchant=settings.PAYMENT_BRIDGE_ZIBAL_MERCHANT, callback_origin=origin())


def snapshot(payment):
    """Serialize the authoritative order state and expose references only after payment."""
    return {
        "authority": str(payment.pk),
        "order_id": str(payment.order_id),
        "amount_rial": payment.amount_rial,
        "state": payment.state,
        "ref_id": payment.ref_id if payment.state == BridgePayment.State.PAID else "",
        "redirect_url": f"{origin()}/api/v1/payment-bridge/start/{payment.pk}/",
        "expires_at": payment.expires_at.isoformat(),
    }


def launch(authority):
    """Commit a creating intent before bank I/O and never retry ambiguous creation."""
    with transaction.atomic():
        payment = BridgePayment.objects.select_for_update().get(pk=authority)
        if payment.state == BridgePayment.State.NEW:
            if not getattr(settings, "PAYMENT_BRIDGE_ACCEPT_NEW", True):
                return None
            if payment.expires_at <= timezone.now():
                payment.state = BridgePayment.State.EXPIRED
                payment.save(update_fields=["state"])
                return None
            # Persist intent BEFORE I/O. Even a killed worker cannot re-request.
            payment.state = BridgePayment.State.CREATING
            payment.save(update_fields=["state"])
        elif payment.state == BridgePayment.State.PENDING and payment.track_id:
            return f"{ZibalProvider.API_BASE}/start/{payment.track_id}"
        else:
            return None
    try:
        answer = provider().request_payment(
            amount=payment.amount_rial // 10,
            description="مشارکت همسهم — پردازش پرداخت توسط بعثت",
            callback_url=f"{origin()}/api/v1/payment-bridge/callback/",
            metadata={"order_id": str(payment.order_id)},
        )
    except Exception:
        # Do not expose/log exceptions carrying provider credentials.
        BridgePayment.objects.filter(pk=authority, state="creating").update(state="unknown")
        return None
    with transaction.atomic():
        payment = BridgePayment.objects.select_for_update().get(pk=authority)
        if answer.success:
            payment.track_id = answer.authority
            payment.state = BridgePayment.State.PENDING
        else:
            payment.state = (
                BridgePayment.State.UNKNOWN
                if answer.gateway_status == "unknown"
                else BridgePayment.State.FAILED
            )
        payment.save(update_fields=["state", "track_id"])
    return answer.gateway_url if answer.success else None


def reconcile(authority):
    """Verify a persisted bank session and preserve unknown or already-paid outcomes."""
    with transaction.atomic():
        payment = BridgePayment.objects.select_for_update().get(pk=authority)
        if payment.state == "new" and payment.expires_at <= timezone.now():
            payment.state = BridgePayment.State.EXPIRED
            payment.save(update_fields=["state"])
        if payment.state in {"paid", "failed", "expired", "new"} or not payment.track_id:
            return payment
        now = timezone.now()
        if payment.checked_at and now - payment.checked_at < timedelta(seconds=8):
            return payment
        payment.checked_at = now
        payment.save(update_fields=["checked_at"])
    try:
        answer = provider().verify_payment(
            authority=payment.track_id, amount=payment.amount_rial // 10
        )
    except Exception:
        return payment
    with transaction.atomic():
        current = BridgePayment.objects.select_for_update().get(pk=authority)
        if current.state == BridgePayment.State.PAID:
            return current
        if answer.success and answer.verified_amount * 10 == current.amount_rial and answer.ref_id:
            current.state = BridgePayment.State.PAID
            current.ref_id = answer.ref_id
            current.verified_at = timezone.now()
            current.save(update_fields=["state", "ref_id", "verified_at"])
        elif answer.gateway_status == "declined":
            current.state = BridgePayment.State.FAILED
            current.save(update_fields=["state"])
        # Negative browser callbacks, timeout, 202 and malformed responses do
        # not prove failure. Keep the record queryable for reconciliation.
        return current


@transaction.atomic
def get_or_create_order(order_id, amount):
    """Persist an idempotent order without contacting the bank or changing its amount."""
    payment, _created = BridgePayment.objects.get_or_create(
        order_id=order_id,
        defaults={"amount_rial": amount, "expires_at": timezone.now() + timedelta(minutes=15)},
    )
    return payment
