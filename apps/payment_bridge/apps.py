"""Register the independent payment bridge and its configuration checks."""

from django.apps import AppConfig


class PaymentBridgeConfig(AppConfig):
    """Keep collection records isolated from existing charity-domain models."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.payment_bridge"
    verbose_name = "واسط پرداخت همسهم"

    def ready(self):
        from . import checks  # noqa: F401
