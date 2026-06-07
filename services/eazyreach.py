from __future__ import annotations

import itertools
import time
from dataclasses import dataclass
from typing import Any

import requests

from config import Settings
from models.contact import Contact


@dataclass
class EazyreachClient:
    settings: Settings

    def _headers(self) -> dict[str, str]:
        if not self.settings.EAZYREACH_API_KEY:
            raise RuntimeError("Missing EAZYREACH_API_KEY")
        return {"Authorization": f"Bearer {self.settings.EAZYREACH_API_KEY}"}

    def _request(self, method: str, url: str, *, params: dict[str, Any] | None = None, json: dict[str, Any] | None = None) -> dict[str, Any]:
        retries = self.settings.MAX_RETRIES
        timeout = self.settings.REQUEST_TIMEOUT_S
        backoff = 1.5

        for attempt in range(retries + 1):
            try:
                resp = requests.request(
                    method,
                    url,
                    headers=self._headers(),
                    params=params,
                    json=json,
                    timeout=timeout,
                )
                if resp.status_code in (429, 500, 502, 503, 504):
                    raise RuntimeError(f"Eazyreach API transient error {resp.status_code}: {resp.text[:200]}")
                resp.raise_for_status()
                return resp.json()
            except Exception:
                if attempt >= retries:
                    raise
                time.sleep(backoff ** attempt)

        raise RuntimeError("unreachable")

    def _chunk(self, items: list[str], size: int) -> list[list[str]]:
        return [items[i : i + size] for i in range(0, len(items), size)]

    def find_emails(self, contacts: list[Contact], batch_size: int) -> list[Contact]:
        """Fill `email` for each contact using their LinkedIn URL.

        Endpoint/params are placeholders—replace according to Eazyreach docs.
        """
        linkedin_urls = [c.linkedin for c in contacts if c.linkedin]
        url_to_contact: dict[str, Contact] = {}
        for c in contacts:
            if c.linkedin:
                url_to_contact[c.linkedin] = c

        if not linkedin_urls:
            return contacts

        url = f"{self.settings.EAZYREACH_BASE_URL}/v1/lookup"  # placeholder

        for batch in self._chunk(linkedin_urls, batch_size):
            payload = {"linkedin_urls": batch}
            data = self._request("POST", url, json=payload)

            results = data.get("results") or data.get("data") or []
            for r in results:
                profile_url = r.get("linkedin") or r.get("linkedin_url")
                email = r.get("email") or r.get("work_email")
                if profile_url and email and profile_url in url_to_contact:
                    url_to_contact[profile_url].email = email

        # Dedup/ensure list order
        return contacts

