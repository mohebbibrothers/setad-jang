import hashlib
import hmac
import json
import secrets
import time
import uuid
from datetime import timedelta
from unittest.mock import patch

from django.conf import settings
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from apps.madadkar.payment_providers.base import PaymentRequestResult, PaymentVerifyResult
from apps.payment_bridge.models import BridgeNonce, BridgePayment
from apps.payment_bridge.services import launch, reconcile


@override_settings(
    PAYMENT_BRIDGE_ENABLED=True,
    PAYMENT_BRIDGE_ACCEPT_NEW=True,
    PAYMENT_BRIDGE_KEYS={"test-v1": "only-for-tests-" + "k" * 32},
    PAYMENT_BRIDGE_ZIBAL_MERCHANT="zibal",
    PAYMENT_BRIDGE_PUBLIC_ORIGIN="https://besat.me",
    PAYMENT_BRIDGE_RESULT_URL="https://alavi-fars.ir/payment/result",
    ROOT_URLCONF="apps.payment_bridge.test_urls",
)
class BridgeTests(TestCase):
    def signed(self, endpoint, payload, *, nonce=None, stamp=None, tamper=False):
        path = f"/api/v1/payment-bridge/{endpoint}/"
        body = json.dumps(payload).encode()
        stamp = str(stamp or int(time.time()))
        nonce = nonce or secrets.token_hex(16)
        text = "\n".join([stamp, nonce, "POST", path, hashlib.sha256(body).hexdigest()])
        signature = hmac.new(
            settings.PAYMENT_BRIDGE_KEYS["test-v1"].encode(), text.encode(), hashlib.sha256
        ).hexdigest()
        return self.client.post(
            path,
            data=body + (b" " if tamper else b""),
            content_type="application/json",
            headers={
                "X-Bridge-Key": "test-v1",
                "X-Bridge-Time": stamp,
                "X-Bridge-Nonce": nonce,
                "X-Bridge-Signature": signature,
            },
        )

    def make_payment(self, **kwargs):
        return BridgePayment.objects.create(
            order_id=uuid.uuid4(),
            amount_rial=120000,
            expires_at=timezone.now() + timedelta(minutes=15),
            **kwargs,
        )

    def test_unsigned_rejected(self):
        self.assertEqual(self.client.post("/api/v1/payment-bridge/requests/").status_code, 401)

    def test_replay_tamper_and_expiry_rejected(self):
        payload = {"order_id": str(uuid.uuid4()), "amount_rial": 120000}
        nonce = secrets.token_hex(16)
        self.assertEqual(self.signed("requests", payload, nonce=nonce).status_code, 200)
        self.assertEqual(self.signed("requests", payload, nonce=nonce).status_code, 409)
        self.assertEqual(self.signed("requests", payload, tamper=True).status_code, 401)
        self.assertEqual(
            self.signed("requests", payload, stamp=int(time.time()) - 1000).status_code, 401
        )
        self.assertEqual(BridgePayment.objects.count(), 1)
        self.assertEqual(BridgeNonce.objects.count(), 1)

    def test_order_idempotency_and_amount_conflict(self):
        payload = {"order_id": str(uuid.uuid4()), "amount_rial": 120000}
        first = self.signed("requests", payload).json()
        self.assertEqual(first, self.signed("requests", payload).json())
        self.assertEqual(
            self.signed("requests", {**payload, "amount_rial": 130000}).status_code, 409
        )
        self.assertEqual(BridgePayment.objects.count(), 1)

    def test_invalid_money_and_input(self):
        for amount in [True, -1, 0, 1000, 10001, 1.2, "120000", 4_000_000_001]:
            self.assertEqual(
                self.signed(
                    "requests", {"order_id": str(uuid.uuid4()), "amount_rial": amount}
                ).status_code,
                400,
            )
        self.assertEqual(self.signed("requests", None).status_code, 400)

    @patch("apps.payment_bridge.services.provider")
    def test_creation_is_lazy_and_launch_only_once(self, provider):
        response = self.signed("requests", {"order_id": str(uuid.uuid4()), "amount_rial": 120000})
        provider.assert_not_called()
        payment = BridgePayment.objects.get(pk=response.json()["authority"])
        provider.return_value.request_payment.return_value = PaymentRequestResult(
            success=True, authority="123", gateway_url="https://gateway.zibal.ir/start/123"
        )
        self.assertEqual(launch(payment.pk), "https://gateway.zibal.ir/start/123")
        self.assertEqual(launch(payment.pk), "https://gateway.zibal.ir/start/123")
        self.assertEqual(provider.return_value.request_payment.call_count, 1)

    @patch("apps.payment_bridge.services.provider")
    def test_unknown_creation_never_retries(self, provider):
        payment = self.make_payment()
        provider.return_value.request_payment.side_effect = TimeoutError()
        self.assertIsNone(launch(payment.pk))
        self.assertIsNone(launch(payment.pk))
        payment.refresh_from_db()
        self.assertEqual(payment.state, "unknown")
        self.assertEqual(provider.return_value.request_payment.call_count, 1)

    @patch("apps.payment_bridge.services.provider")
    def test_expired_never_starts(self, provider):
        payment = self.make_payment()
        payment.expires_at = timezone.now() - timedelta(seconds=1)
        payment.save()
        self.assertIsNone(launch(payment.pk))
        provider.assert_not_called()

    @patch("apps.payment_bridge.services.provider")
    def test_success_idempotent_and_amount_checked(self, provider):
        payment = self.make_payment(state="pending", track_id="123")
        provider.return_value.verify_payment.return_value = PaymentVerifyResult(
            success=True, ref_id="999", verified_amount=12000
        )
        self.assertEqual(reconcile(payment.pk).state, "paid")
        self.assertEqual(reconcile(payment.pk).state, "paid")
        self.assertEqual(provider.return_value.verify_payment.call_count, 1)

    @patch("apps.payment_bridge.services.provider")
    def test_mismatch_and_network_do_not_mark_paid_or_failed(self, provider):
        payment = self.make_payment(state="pending", track_id="123")
        provider.return_value.verify_payment.return_value = PaymentVerifyResult(
            success=True, ref_id="999", verified_amount=1
        )
        self.assertEqual(reconcile(payment.pk).state, "pending")
        payment.checked_at = None
        payment.save(update_fields=["checked_at"])
        provider.return_value.verify_payment.side_effect = TimeoutError()
        self.assertEqual(reconcile(payment.pk).state, "pending")

    @patch("apps.payment_bridge.services.provider")
    def test_forged_browser_success_cannot_mark_paid(self, provider):
        payment = self.make_payment(state="pending", track_id="123")
        provider.return_value.verify_payment.return_value = PaymentVerifyResult(
            success=False, gateway_status="202"
        )
        response = self.client.get(
            "/api/v1/payment-bridge/callback/?trackId=123&success=1&status=1&orderId=evil"
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url, f"https://alavi-fars.ir/payment/result?authority={payment.pk}"
        )
        payment.refresh_from_db()
        self.assertEqual(payment.state, "pending")

    def test_start_post_requires_csrf(self):
        payment = self.make_payment()
        client = Client(enforce_csrf_checks=True)
        url = f"/api/v1/payment-bridge/start/{payment.pk}/"
        self.assertEqual(client.get(url).status_code, 200)
        self.assertEqual(client.post(url).status_code, 403)

    @override_settings(PAYMENT_BRIDGE_ENABLED=False)
    def test_disabled_does_not_fall_back(self):
        self.assertEqual(self.signed("requests", {}).status_code, 503)

    @override_settings(PAYMENT_BRIDGE_ACCEPT_NEW=False)
    @patch("apps.payment_bridge.services.provider")
    def test_pause_blocks_new_charges_but_allows_reconciliation(self, provider):
        response = self.signed("requests", {"order_id": str(uuid.uuid4()), "amount_rial": 120000})
        self.assertEqual(response.status_code, 503)
        unstarted = self.make_payment()
        self.assertIsNone(launch(unstarted.pk))
        provider.assert_not_called()
        pending = self.make_payment(state="pending", track_id="123")
        provider.return_value.verify_payment.return_value = PaymentVerifyResult(
            success=True, ref_id="999", verified_amount=12000
        )
        response = self.signed("status", {"authority": str(pending.pk)})
        self.assertEqual(response.json()["state"], "paid")
