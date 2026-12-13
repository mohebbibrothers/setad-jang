"""Local-only contract harness. NEVER used by manage.py or deployment.
Creates a SQLite demo DB, injects a fake bank provider, binds to loopback only.
"""

# ruff: noqa: E402 -- Django must be configured before importing app models.

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["DJANGO_SETTINGS_MODULE"] = "tools.bridge_test_settings"
import django
from django.conf import settings

settings.DATABASES["default"]["NAME"] = str(
    Path(__file__).resolve().parents[1] / ".cache" / "bridge-demo.sqlite3"
)
Path(settings.DATABASES["default"]["NAME"]).parent.mkdir(exist_ok=True)
settings.ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
django.setup()
from wsgiref.simple_server import make_server

from django.core.management import call_command
from django.core.wsgi import get_wsgi_application

from apps.madadkar.payment_providers.base import PaymentRequestResult, PaymentVerifyResult
from apps.payment_bridge import services


class FakeBank:
    def request_payment(self, **kwargs):
        track = str(int(kwargs["metadata"]["order_id"].replace("-", ""), 16))
        return PaymentRequestResult(
            success=True, authority=track, gateway_url=f"https://gateway.zibal.ir/start/{track}"
        )

    def verify_payment(self, *, authority, amount):
        return PaymentVerifyResult(
            success=True, ref_id="QA-" + authority[-12:], verified_amount=amount
        )


services.provider = FakeBank
call_command("migrate", verbosity=0)
print("Local bridge harness; FAKE BANK; loopback :3102", flush=True)
make_server("127.0.0.1", 3102, get_wsgi_application()).serve_forever()
