from django.apps import AppConfig


class PaymentBridgeConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.payment_bridge"
    verbose_name = "واسط پرداخت همسهم"

    def ready(self):
        from . import checks  # noqa: F401
