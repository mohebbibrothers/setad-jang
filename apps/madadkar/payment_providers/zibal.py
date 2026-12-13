"""Zibal transport adapter. Not registered until the payment bridge is integrated.

Internal amounts are integer toman; Zibal amounts are integer rial. No database
writes, redirects, retries or raw provider responses are exposed by this module.
A timeout is an UNKNOWN outcome, never proof that money was not collected.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

import requests

from .base import AbstractPaymentProvider, PaymentRequestResult, PaymentVerifyResult

_TRANSPORT_ERRORS = (requests.RequestException, ValueError)


class ZibalProvider(AbstractPaymentProvider):
    """Explicitly constructed adapter; intentionally not enabled by the factory."""

    name = "zibal"
    API_BASE = "https://gateway.zibal.ir"

    def __init__(self, *, merchant: str, callback_origin: str) -> None:
        parsed = urlsplit(callback_origin)
        if (
            not merchant.strip()
            or parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.path not in {"", "/"}
            or parsed.port not in {None, 443}
        ):
            raise ValueError("A merchant and an exact HTTPS callback origin are required")
        self._merchant = merchant.strip()
        self._origin = (parsed.hostname.lower(), parsed.port or 443)

    @staticmethod
    def _positive_int(value: object) -> int | None:
        # bool is an int subclass; floats must not silently truncate money.
        if type(value) is int and value > 0:
            return value
        if isinstance(value, str) and value.isascii() and value.isdecimal():
            parsed = int(value)
            return parsed if parsed > 0 else None
        return None

    def _post(self, operation: str, payload: dict[str, Any]) -> dict[str, Any] | None:
        try:
            response = requests.post(
                f"{self.API_BASE}/v1/{operation}",
                json={"merchant": self._merchant, **payload},
                timeout=(4, 12),
                allow_redirects=False,
            )
            if response.status_code != 200:
                return None
            result = response.json()
            return result if isinstance(result, dict) else None
        except _TRANSPORT_ERRORS:
            # Never log exception bodies: they can contain credentials/PII.
            return None

    def request_payment(
        self,
        *,
        amount: int,
        description: str,
        callback_url: str,
        mobile: str = "",
        email: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> PaymentRequestResult:
        del email
        if type(amount) is not int or amount <= 0:
            return PaymentRequestResult(success=False, gateway_status="invalid_amount")
        try:
            callback = urlsplit(callback_url)
            allowed = (
                callback.scheme == "https"
                and (callback.hostname, callback.port or 443) == self._origin
                and not callback.username
                and not callback.password
                and not callback.fragment
                and len(callback_url) <= 5000
            )
        except ValueError:
            allowed = False
        if not allowed:
            return PaymentRequestResult(success=False, gateway_status="invalid_callback")
        payload: dict[str, Any] = {
            "amount": amount * 10,
            "callbackUrl": callback_url,
            "description": description[:250],
        }
        if mobile:
            payload["mobile"] = mobile
        if metadata and metadata.get("order_id"):
            payload["orderId"] = str(metadata["order_id"])
        result = self._post("request", payload)
        if result is None:
            return PaymentRequestResult(success=False, gateway_status="unknown")
        track_id = self._positive_int(result.get("trackId"))
        if self._positive_int(result.get("result")) != 100 or track_id is None:
            return PaymentRequestResult(success=False, gateway_status="request_rejected")
        return PaymentRequestResult(
            success=True,
            authority=str(track_id),
            gateway_url=f"{self.API_BASE}/start/{track_id}",
            gateway_status="100",
        )

    def verify_payment(self, *, authority: str, amount: int) -> PaymentVerifyResult:
        track_id = self._positive_int(authority)
        if track_id is None or type(amount) is not int or amount <= 0:
            return PaymentVerifyResult(success=False, gateway_status="invalid_input")
        result = self._post("verify", {"trackId": track_id})
        if result is None:
            return PaymentVerifyResult(success=False, gateway_status="unknown")
        code = self._positive_int(result.get("result"))
        if code not in {100, 201, 202}:
            return PaymentVerifyResult(
                success=False, gateway_status=str(code or "invalid_response")
            )
        # A repeated verify (201) alone proves neither the amount nor current
        # settlement state. Query authenticated inquiry in both success paths.
        inquiry = self._post("inquiry", {"trackId": track_id})
        if inquiry is None:
            return PaymentVerifyResult(success=False, gateway_status="unknown")
        paid_amount = self._positive_int(inquiry.get("amount"))
        reference = self._positive_int(inquiry.get("refNumber"))
        if (
            code == 202
            and self._positive_int(inquiry.get("result")) == 100
            and paid_amount == amount * 10
            and self._positive_int(inquiry.get("status")) in {3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 21}
        ):
            return PaymentVerifyResult(success=False, gateway_status="declined")
        if (
            self._positive_int(inquiry.get("result")) != 100
            or self._positive_int(inquiry.get("status")) != 1
            or paid_amount != amount * 10
            or reference is None
        ):
            return PaymentVerifyResult(success=False, gateway_status="inquiry_mismatch")
        return PaymentVerifyResult(
            success=True,
            already_verified=code == 201,
            ref_id=str(reference),
            verified_amount=paid_amount // 10,
            gateway_status=str(code),
        )
