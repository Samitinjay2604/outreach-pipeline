from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Contact:
    company: str
    name: str
    title: str | None = None
    linkedin: str | None = None
    email: str | None = None

