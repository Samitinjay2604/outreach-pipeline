from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    # Ocean.io
    OCEAN_API_KEY: str | None
    OCEAN_BASE_URL: str

    # Prospeo
    PROSPEO_API_KEY: str | None
    PROSPEO_BASE_URL: str

    # Eazyreach
    EAZYREACH_API_KEY: str | None
    EAZYREACH_BASE_URL: str

    # Brevo (Sendinblue)
    BREVO_API_KEY: str | None
    BREVO_BASE_URL: str
    BREVO_SENDER_EMAIL: str | None

    # Email template
    EMAIL_SUBJECT_TEMPLATE: str
    EMAIL_BODY_TEMPLATE: str
    EMAIL_SIGNATURE: str

    # Pipeline behavior
    SIMILAR_COMPANIES_LIMIT: int
    PROSPEO_CONTACTS_PER_COMPANY: int
    EAZYREACH_BATCH_SIZE: int
    MAX_RETRIES: int
    REQUEST_TIMEOUT_S: int


def _get_env(name: str, default: str | None = None) -> str | None:
    v = os.getenv(name)
    if v is None:
        return default
    v = v.strip()
    return v if v else default


def load_settings() -> Settings:
    # NOTE: Base URLs are placeholders; replace with vendor docs if different.
    return Settings(
        OCEAN_API_KEY=_get_env("OCEAN_API_KEY"),
        OCEAN_BASE_URL=_get_env("OCEAN_BASE_URL", "https://api.ocean.io") or "https://api.ocean.io",
        PROSPEO_API_KEY=_get_env("PROSPEO_API_KEY"),
        PROSPEO_BASE_URL=_get_env("PROSPEO_BASE_URL", "https://api.prospeo.io") or "https://api.prospeo.io",
        EAZYREACH_API_KEY=_get_env("EAZYREACH_API_KEY"),
        EAZYREACH_BASE_URL=_get_env("EAZYREACH_BASE_URL", "https://api.eazyreach.com") or "https://api.eazyreach.com",
        BREVO_API_KEY=_get_env("BREVO_API_KEY"),
        BREVO_BASE_URL=_get_env("BREVO_BASE_URL", "https://api.brevo.com/v3") or "https://api.brevo.com/v3",
        BREVO_SENDER_EMAIL=_get_env("BREVO_SENDER_EMAIL"),
        EMAIL_SUBJECT_TEMPLATE=_get_env("EMAIL_SUBJECT_TEMPLATE", "Helping {company} scale outreach")
        or "Helping {company} scale outreach",
        EMAIL_BODY_TEMPLATE=_get_env(
            "EMAIL_BODY_TEMPLATE",
            "Hi {name},\n\nI noticed {company} is growing rapidly and wanted to see how we can help you scale outreach—without sacrificing personalization.\n\nRegards,\n{sender}",
        )
        or "Hi {name},\n\nI noticed {company} is growing rapidly and wanted to see how we can help you scale outreach—without sacrificing personalization.\n\nRegards,\n{sender}",
        EMAIL_SIGNATURE=_get_env("EMAIL_SIGNATURE", "Samit") or "Samit",
        SIMILAR_COMPANIES_LIMIT=int(_get_env("SIMILAR_COMPANIES_LIMIT", "20") or "20"),
        PROSPEO_CONTACTS_PER_COMPANY=int(_get_env("PROSPEO_CONTACTS_PER_COMPANY", "10") or "10"),
        EAZYREACH_BATCH_SIZE=int(_get_env("EAZYREACH_BATCH_SIZE", "20") or "20"),
        MAX_RETRIES=int(_get_env("MAX_RETRIES", "4") or "4"),
        REQUEST_TIMEOUT_S=int(_get_env("REQUEST_TIMEOUT_S", "30") or "30"),
    )

