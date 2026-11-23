"""Network Client (AC-NetworkClient) – the status check ("ping") of the email assistant (INT-010, ADR-007)."""

import json
import urllib.error
import urllib.request

from monitoring.contract import Contract


class NoAnswer(Exception):
    """The email assistant did not answer the status check (in time or in the contract's format)."""


class NetworkClient:
    def __init__(self, url: str, contract: Contract):
        self.url = url
        self.contract = contract

    def status(self, timeout_seconds: int) -> dict:
        """GET /status -> Status (API-InquiryProcessingStatus 0.1.0)."""
        try:
            with urllib.request.urlopen(self.url, timeout=timeout_seconds) as response:
                status = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, OSError, ValueError) as error:
            raise NoAnswer(str(getattr(error, "reason", error))[:150]) from None
        errors = self.contract.errors("Status", status)
        if errors:
            raise NoAnswer(f"unexpected answer: {errors[0][:120]}")
        return status
