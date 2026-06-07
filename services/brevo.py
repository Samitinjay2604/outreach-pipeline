from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import requests

from config import Settings


@dataclass
class BrevoClient:
    settings: Settings

    def _headers(self) -> dict[str, str]:
        if not self.settings.BREVO_API_KEY:
            raise RuntimeError("Missing BREVO_API_KEY")
        return {
            "api-key": self.settings.BREVO_API_KEY,
            "Content-Type": "application/json",
        }

    def _request(self, method: str, url: str, *, json: dict[str, Any]) -> dict[str, Any]:
        retries = self.settings.MAX_RETRIES
        timeout = self.settings.REQUEST_TIMEOUT_S
        backoff = 1.5

        for attempt in range(retries + 1):
            try:
                resp = requests.request(
                    method,
                    url,
                    headers=self._headers(),
                    json=json,
                    timeout=timeout,
                )
                if resp.status_code in (429, 500, 502, 503, 504):
                    raise RuntimeError(f"Brevo API transient error {resp.status_code}: {resp.text[:200]}")
                resp.raise_for_status()
                return resp.json() if resp.text else {}
            except Exception:
                if attempt >= retries:
                    raise
                time.sleep(backoff ** attempt)

        raise RuntimeError("unreachable")

    def send_personalized_email(
        self,
        *,
        to_email: str,
        to_name: str,
        subject: str,
        body: str,
    ) -> None:
        """Send a one-to-one email.

        Endpoint/params are placeholders—replace according to Brevo docs.
        """
        if not self.settings.BREVO_SENDER_EMAIL:
            raise RuntimeError("Missing BREVO_SENDER_EMAIL")

        url = f"{self.settings.BREVO_BASE_URL}/smtp/email"  # placeholder endpoint
        payload = {
            "sender": {"email": self.settings.BREVO_SENDER_EMAIL, "name": self.settings.EMAIL_SIGNATURE},
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": body.replace("\n", "<br>"),
            "textContent": body,
        }
        self._request("POST", url, json=payload)

