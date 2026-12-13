"""Run every minute: capture callbacks lost by browsers/network, without new charges."""

from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.payment_bridge.models import BridgePayment
from apps.payment_bridge.services import reconcile


class Command(BaseCommand):
    """Run the documented bridge maintenance operation from Django management."""

    help = "Reconcile existing Zibal track IDs; never create or automatically retry a charge."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options):
        if not getattr(settings, "PAYMENT_BRIDGE_ENABLED", False):
            self.stdout.write("bridge_disabled")
            return
        BridgePayment.objects.filter(
            state="creating", created_at__lt=timezone.now() - timedelta(minutes=3)
        ).update(state="unknown")
        payments = BridgePayment.objects.filter(
            state__in=["pending", "unknown"], track_id__isnull=False
        ).order_by("checked_at")[: max(1, min(options["limit"], 1000))]
        count = 0
        for payment in payments:
            reconcile(payment.pk)
            count += 1
        self.stdout.write(f"checked={count}")
