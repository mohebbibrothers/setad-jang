"""Prune expired replay protection records after the signature acceptance window."""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.payment_bridge.models import BridgeNonce


class Command(BaseCommand):
    """Run the documented bridge maintenance operation from Django management."""

    help = "Delete replay nonces older than 24h (well beyond the 90s acceptance window)."

    def handle(self, *args, **options):
        count, _ = BridgeNonce.objects.filter(
            created_at__lt=timezone.now() - timedelta(days=1)
        ).delete()
        self.stdout.write(str(count))
