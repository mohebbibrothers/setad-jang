"""Run without Django bootstrap: python -m unittest tests.test_zibal_transport_isolated.

These are transport unit tests with mocked HTTP, NOT live payment or bridge tests.
"""

import unittest
from unittest.mock import Mock, patch

from apps.madadkar.payment_providers.zibal import ZibalProvider


class ZibalTransportTests(unittest.TestCase):
    def setUp(self):
        self.provider = ZibalProvider(merchant="test-only", callback_origin="https://besat.me")
        self.http = patch("apps.madadkar.payment_providers.zibal.requests.post").start()
        self.addCleanup(patch.stopall)

    @staticmethod
    def response(body, status=200):
        return Mock(status_code=status, json=Mock(return_value=body))

    def request(self, **kwargs):
        return self.provider.request_payment(
            amount=kwargs.pop("amount", 12000),
            callback_url=kwargs.pop("callback_url", "https://besat.me/payment/callback"),
            description="test",
            **kwargs,
        )

    def test_request_converts_toman_to_rial_and_disables_redirects(self):
        self.http.return_value = self.response({"result": 100, "trackId": 123})
        result = self.request()
        self.assertTrue(result.success)
        self.assertEqual(result.gateway_url, "https://gateway.zibal.ir/start/123")
        self.assertEqual(self.http.call_args.kwargs["json"]["amount"], 120000)
        self.assertFalse(self.http.call_args.kwargs["allow_redirects"])

    def test_invalid_amounts_never_call_network(self):
        for amount in [True, 0, -1, 1.5, "1000"]:
            self.assertFalse(self.request(amount=amount).success)
        self.http.assert_not_called()

    def test_callback_origin_is_exact(self):
        for callback in [
            "https://besat.me.evil.test/cb",
            "http://besat.me/cb",
            "https://user@besat.me/cb",
            "https://besat.me:8443/cb",
            "https://besat.me/cb#x",
            "//besat.me/cb",
        ]:
            self.assertFalse(self.request(callback_url=callback).success)
        self.http.assert_not_called()

    def test_malformed_responses_fail_closed(self):
        for body in [
            [],
            None,
            {},
            {"result": 100, "trackId": True},
            {"result": 100, "trackId": "123/x"},
        ]:
            self.http.return_value = self.response(body)
            self.assertFalse(self.request().success)

    def test_redirect_is_not_followed(self):
        self.http.return_value = self.response({}, 302)
        self.assertEqual(self.request().gateway_status, "unknown")

    def test_timeout_is_unknown_not_rejected(self):
        import requests

        self.http.side_effect = requests.Timeout()
        self.assertEqual(self.request().gateway_status, "unknown")
        self.assertEqual(
            self.provider.verify_payment(authority="123", amount=12000).gateway_status, "unknown"
        )

    def test_first_and_repeated_verify_require_inquiry(self):
        for code in [100, 201]:
            self.http.side_effect = [
                self.response({"result": code}),
                self.response(
                    {
                        "result": 100,
                        "amount": 120000,
                        "status": 1,
                        "refNumber": 999,
                    }
                ),
            ]
            result = self.provider.verify_payment(authority="123", amount=12000)
            self.assertTrue(result.success)
            self.assertEqual(result.verified_amount, 12000)
            self.assertEqual(result.already_verified, code == 201)

    def test_inquiry_mismatch_never_marks_paid(self):
        valid = {"result": 100, "amount": 120000, "status": 1, "refNumber": 999}
        for overrides in [
            {"amount": 12000},
            {"amount": True},
            {"status": 2},
            {"status": 15},
            {"refNumber": None},
            {"result": 203},
        ]:
            self.http.side_effect = [
                self.response({"result": 100}),
                self.response({**valid, **overrides}),
            ]
            result = self.provider.verify_payment(authority="123", amount=12000)
            self.assertFalse(result.success)

    def test_rejected_verify_does_not_query_inquiry(self):
        self.http.return_value = self.response({"result": 203})
        self.assertFalse(self.provider.verify_payment(authority="123", amount=12000).success)
        self.assertEqual(self.http.call_count, 1)

    def test_cancellation_requires_matching_authenticated_inquiry(self):
        for amount, status, expected in [
            (120000, 3, "declined"),
            (12000, 3, "inquiry_mismatch"),
            (120000, 15, "inquiry_mismatch"),
        ]:
            self.http.side_effect = [
                self.response({"result": 202}),
                self.response(
                    {"result": 100, "amount": amount, "status": status, "refNumber": None}
                ),
            ]
            result = self.provider.verify_payment(authority="123", amount=12000)
            self.assertFalse(result.success)
            self.assertEqual(result.gateway_status, expected)

    def test_invalid_authority_never_calls_network(self):
        for authority in ["", "-1", "x", "123/x", "۱۲۳"]:
            self.assertFalse(
                self.provider.verify_payment(authority=authority, amount=12000).success
            )
        self.http.assert_not_called()


if __name__ == "__main__":
    unittest.main()
