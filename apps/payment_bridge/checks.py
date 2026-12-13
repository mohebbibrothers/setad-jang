"""Fail deployment checks when an enabled bridge is misconfigured."""

from django.conf import settings
from django.core.checks import Error, register


@register()
def bridge_configuration(app_configs, **kwargs):
    """Validate deployment origins, signing keys, and merchant only when enabled."""
    if not getattr(settings, "PAYMENT_BRIDGE_ENABLED", False):
        return []
    errors = []
    keys = getattr(settings, "PAYMENT_BRIDGE_KEYS", {})
    if (
        not isinstance(keys, dict)
        or not keys
        or any(not isinstance(key, str) or len(key) < 32 for key in keys.values())
    ):
        errors.append(
            Error(
                "Payment bridge requires independent HMAC keys (32+ characters).",
                id="payment_bridge.E001",
            )
        )
    merchant = getattr(settings, "PAYMENT_BRIDGE_ZIBAL_MERCHANT", "")
    if not merchant or (
        not settings.DEBUG and merchant == "zibal" and not getattr(settings, "TESTING", False)
    ):
        errors.append(
            Error(
                "Payment bridge requires a configured merchant; test merchant is not allowed in production.",
                id="payment_bridge.E002",
            )
        )
    from .services import origin, result_url

    try:
        origin()
        result_url("check")
    except Exception:
        errors.append(
            Error("Payment bridge URLs must be fixed HTTPS URLs.", id="payment_bridge.E003")
        )
    return errors
