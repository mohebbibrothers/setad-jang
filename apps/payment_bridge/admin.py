"""Read-only operational inspection of bridge payment records."""

from django.contrib import admin

from .models import BridgePayment


@admin.register(BridgePayment)
class BridgePaymentAdmin(admin.ModelAdmin):
    """Expose bridge records for incident review without permitting manual financial edits."""

    list_display = ("id", "order_id", "amount_rial", "state", "track_id", "created_at")
    list_filter = ("state",)
    search_fields = ("=id", "=order_id", "=track_id", "=ref_id")
    readonly_fields = tuple(field.name for field in BridgePayment._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
