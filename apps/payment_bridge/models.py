"""Isolated collection ledger: never creates a Madadkar participation/receipt."""

import uuid

from django.db import models


class BridgePayment(models.Model):
    """Store one idempotent Hamsahm order and its monotonic bank verification state."""

    class State(models.TextChoices):
        NEW = "new", "آمادهٔ پرداخت"
        CREATING = "creating", "در حال ایجاد درگاه"
        PENDING = "pending", "در انتظار پرداخت"
        UNKNOWN = "unknown", "نیازمند بررسی"
        PAID = "paid", "تأییدشده"
        FAILED = "failed", "ناموفق"
        EXPIRED = "expired", "مهلت شروع تمام شده"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order_id = models.UUIDField(unique=True)
    amount_rial = models.PositiveBigIntegerField()
    state = models.CharField(max_length=16, choices=State.choices, default=State.NEW)
    track_id = models.CharField(max_length=40, unique=True, null=True, blank=True)
    ref_id = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    checked_at = models.DateTimeField(null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount_rial__gte=10000), name="bridge_min_amount"
            )
        ]

    def __str__(self):
        return f"{self.pk}: {self.state}"


class BridgeNonce(models.Model):
    # DB uniqueness, not process-local cache, protects all web workers.
    """Reject replayed authenticated requests within the accepted timestamp window."""

    digest = models.CharField(max_length=64, primary_key=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    def __str__(self):
        return self.digest[:12]
