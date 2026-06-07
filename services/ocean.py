from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import requests

from config import Settings


@dataclass
class OceanClient:
    settings: Settings

    def _headers(self) -> dict[str, str]:
        if not self.settings.OCEAN_API_KEY:
            raise RuntimeError(
                "Missing OCEAN_API_KEY. Set it in outreach-pipeline/.env (see .env.example)."
            )
        # Placeholder auth header; Ocean.io may use a different scheme.
        # Update to the exact header required by Ocean's docs.
        # Ocean.io v2 example uses `x-api-token` header.
        return {"x-api-token": self.settings.OCEAN_API_KEY}

    def _request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        retries = self.settings.MAX_RETRIES
        timeout = self.settings.REQUEST_TIMEOUT_S
        backoff = 1.5
        last_err: Exception | None = None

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
                    raise RuntimeError(f"Ocean API transient error {resp.status_code}: {resp.text[:400]}")
                if resp.status_code == 422:
                    # Provide response body for debugging (Ocean returns a detailed validation error).
                    raise RuntimeError(f"Ocean API validation error 422: {resp.text[:1000]}")
                resp.raise_for_status()
                return resp.json()

            except Exception as e:  # noqa: BLE001
                last_err = e
                if attempt >= retries:
                    raise
                sleep_s = backoff ** attempt
                time.sleep(sleep_s)

        assert last_err
        raise last_err

    def find_similar_companies(self, domain: str, limit: int) -> list[str]:
        """Return list of company domains similar to `domain`.

        Uses Ocean.io v2 company search endpoint.
        The provided cURL uses:
          POST {OCEAN_BASE_URL}/v2/search/companies
          headers: x-api-token: <token>
          JSON body: { size, from, companiesFilters: { lookalikeDomains: [<domain>] }, fields: [...] }

        Notes:
        - This is configured to return lookalikeDomains only.
        - If your Ocean account requires additional params (minScore, etc.), extend payload accordingly.
        """
        if not domain:
            return []

        url = f"{self.settings.OCEAN_BASE_URL}/v2/search/companies"

        # Payload should match Ocean's v2 request shape (see provided cURL).
        # Using the same required structure reduces 422 risk.
        payload: dict[str, Any] = {
            "size": limit,
            "from": 1,

            "companiesFilters": {
                "lookalikeDomains": [domain],
            },

            "fields": ["domain", "rootUrl"],
        }






        # Endpoint uses JSON body (POST), not query params.

        data = self._request("POST", url, json=payload)


        # Expected shapes vary by vendor; handle common patterns.
        # Replace this mapping based on actual API response.
        candidates = []
        for item in data.get("companies", []) or data.get("data", []) or []:
            d = item.get("domain") or item.get("website") or item.get("company_domain")
            if d:
                candidates.append(d)

        # fallback: if API already returns list
        if isinstance(data.get("companies"), list) and not candidates:
            for d in data["companies"]:
                if isinstance(d, str):
                    candidates.append(d)

        # Dedup while preserving order
        seen = set()
        out = []
        for c in candidates:
            if c not in seen and c != domain:
                seen.add(c)
                out.append(c)
        return out

