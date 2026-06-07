from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from models.contact import Contact


@dataclass
class MockOceanClient:
    settings: Any

    def find_similar_companies(self, domain: str, limit: int) -> list[str]:
        base = domain.split(".")[0]
        return [f"{base}-peer-1.com", f"{base}-peer-2.com", f"{base}-peer-3.com"]


@dataclass
class MockProspeoClient:
    settings: Any

    def find_decision_makers(self, company_domain: str, limit: int) -> list[Contact]:
        out: list[Contact] = []
        base = company_domain.split(".")[0]
        for i in range(1, min(4, limit + 1)):
            name = f"{base.capitalize()} Leader {i}"
            linkedin = f"https://linkedin.com/in/{base}-leader-{i}"
            title = "VP of Engineering" if i == 1 else "Director"
            out.append(Contact(company=company_domain, name=name, title=title, linkedin=linkedin))
        return out


@dataclass
class MockEazyreachClient:
    settings: Any

    def find_emails(self, contacts: list[Contact], batch_size: int) -> list[Contact]:
        for c in contacts:
            if not c.email:
                local = c.name.split()[0].lower().replace("\n", "")
                c.email = f"{local}@{c.company}"
        return contacts


@dataclass
class MockBrevoClient:
    settings: Any

    def send_personalized_email(self, *, to_email: str, to_name: str, subject: str, body: str) -> None:
        # Simulate send by logging to stdout (kept minimal to avoid extra deps)
        print(f"[MOCK BREVO] Sending to {to_name} <{to_email}> subject={subject}")
