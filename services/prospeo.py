from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import requests

from config import Settings
from models.contact import Contact


@dataclass
class ProspeoClient:
    settings: Settings

    def _headers(self) -> dict[str, str]:
        if not self.settings.PROSPEO_API_KEY:
            raise RuntimeError("Missing PROSPEO_API_KEY")
        return {"Authorization": f"Bearer {self.settings.PROSPEO_API_KEY}"}

    def _request(self, method: str, url: str, *, params: dict[str, Any] | None = None) -> dict[str, Any]:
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
                    timeout=timeout,
                )
                if resp.status_code in (429, 500, 502, 503, 504):
                    raise RuntimeError(f"Prospeo API transient error {resp.status_code}: {resp.text[:200]}")
                resp.raise_for_status()
                return resp.json()
            except Exception as e:  # noqa: BLE001
                if attempt >= retries:
                    raise
                time.sleep(backoff ** attempt)

        raise RuntimeError("unreachable")

    def find_decision_makers(self, company_domain: str, limit: int) -> list[Contact]:
        """Return contacts (decision-makers) for a given company domain.

        Endpoint/params are placeholders—replace according to Prospeo docs.
        """
        if not company_domain:
            return []

        url = f"{self.settings.PROSPEO_BASE_URL}/v1/people"  # placeholder
        params = {
            "company": company_domain,
            "limit": limit,
            # Typically you'd pass title filters; placeholders.
            "titles": "CEO,CTO,Founder,VP Engineering,VP Product",
        }
        data = self._request("GET", url, params=params)

        raw = data.get("people") or data.get("data") or []
        contacts: list[Contact] = []
        for p in raw:
            name = p.get("name") or p.get("full_name")
            linkedin = p.get("linkedin") or p.get("linkedin_url")
            title = p.get("title") or p.get("job_title")
            if name:
                contacts.append(Contact(company=company_domain, name=name, title=title, linkedin=linkedin))

        # Dedup by linkedin then name
        seen = set()
        out: list[Contact] = []
        for c in contacts:
            key = (c.linkedin or "").lower() or c.name.lower()
            if key not in seen:
                seen.add(key)
                out.append(c)
        return out

