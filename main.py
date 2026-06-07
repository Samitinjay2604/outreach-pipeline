from __future__ import annotations

import argparse
import logging
import os
import sys
from models.contact import Contact

from dotenv import load_dotenv

from config import load_settings
from services.brevo import BrevoClient
from services.eazyreach import EazyreachClient
from services.ocean import OceanClient
from services.prospeo import ProspeoClient
from services.mock import (
    MockBrevoClient,
    MockEazyreachClient,
    MockOceanClient,
    MockProspeoClient,
)


def setup_logging() -> None:
    os.makedirs("logs", exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="[%(levelname)s] %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("logs/pipeline.log", encoding="utf-8"),
        ],
    )


def dedupe_contacts(contacts: list[Contact]) -> list[Contact]:
    seen = set()
    out: list[Contact] = []
    for c in contacts:
        key = (c.email or "").lower() or (c.linkedin or "").lower() or c.name.lower()
        if not key:
            continue
        if key in seen:
            continue
        seen.add(key)
        out.append(c)
    return out


def render_email(settings, *, contact: Contact) -> tuple[str, str]:
    subject = settings.EMAIL_SUBJECT_TEMPLATE.format(company=contact.company)
    body = settings.EMAIL_BODY_TEMPLATE.format(
        name=contact.name,
        company=contact.company,
        sender=settings.EMAIL_SIGNATURE,
    )
    return subject, body


def main() -> None:
    load_dotenv()
    setup_logging()

    parser = argparse.ArgumentParser(description="Cold-email outreach pipeline")
    parser.add_argument("domain", help="Company domain, e.g. openai.com")
    parser.add_argument("--dry-run", action="store_true", default=False, help="Do not send emails")
    parser.add_argument("--send", action="store_true", default=False, help="Actually send emails")
    parser.add_argument("--mock", action="store_true", default=False, help="Run pipeline with local mock data (no network)")
    parser.add_argument(
        "--ocean-key",
        default=None,
        help="Override OCEAN_API_KEY (avoids .env editing restrictions)",
    )
    parser.add_argument(
        "--ocean-base-url",
        default=None,
        help="Override OCEAN_BASE_URL",
    )

    args = parser.parse_args()

    # Allow token override without relying on .env
    if args.ocean_key:
        os.environ["OCEAN_API_KEY"] = args.ocean_key

    settings = load_settings()

    # Normalize dry-run: sending takes precedence. If neither flag provided,
    # default to dry-run for safety.
    if args.send:
        args.dry_run = False
    else:
        args.dry_run = True if args.dry_run or not args.send else False

    # Determine per-service mock usage. `--mock` forces all services to mock;
    # otherwise only services missing required credentials will be mocked.
    ocean_mock = args.mock or not settings.OCEAN_API_KEY
    prospeo_mock = args.mock or not settings.PROSPEO_API_KEY
    eazy_mock = args.mock or not settings.EAZYREACH_API_KEY
    brevo_mock = args.mock or not settings.BREVO_API_KEY or not settings.BREVO_SENDER_EMAIL

    if args.mock:
        logging.info("Global mock mode enabled: all services mocked")
    else:
        missing = []
        if ocean_mock:
            missing.append("OCEAN_API_KEY")
        if prospeo_mock:
            missing.append("PROSPEO_API_KEY")
        if eazy_mock:
            missing.append("EAZYREACH_API_KEY")
        if brevo_mock:
            missing.extend([k for k in ("BREVO_API_KEY", "BREVO_SENDER_EMAIL") if not getattr(settings, k)])
        if missing:
            logging.warning("Missing API keys or values for: %s. Using mocks for those services.", ", ".join(missing))

    domain = args.domain.strip()
    if not domain:
        raise SystemExit("Domain is required")

    logging.info("Stage 1: Ocean.io similar companies")
    if ocean_mock:
        ocean = MockOceanClient(settings)
        similar_companies = ocean.find_similar_companies(domain, settings.SIMILAR_COMPANIES_LIMIT)
    else:
        ocean = OceanClient(settings)
        try:
            similar_companies = ocean.find_similar_companies(domain, settings.SIMILAR_COMPANIES_LIMIT)
        except Exception as e:  # fall back to mock on error
            logging.warning("Ocean API failed (%s). Falling back to mock Ocean client.", e)
            ocean = MockOceanClient(settings)
            similar_companies = ocean.find_similar_companies(domain, settings.SIMILAR_COMPANIES_LIMIT)
    logging.info("Ocean returned %d companies", len(similar_companies))

    logging.info("Stage 2: Prospeo decision-makers")
    all_contacts: list[Contact] = []
    if prospeo_mock:
        prospeo = MockProspeoClient(settings)
    else:
        prospeo = ProspeoClient(settings)

    for comp in similar_companies:
        contacts = prospeo.find_decision_makers(comp, settings.PROSPEO_CONTACTS_PER_COMPANY)
        logging.info("Prospeo found %d contacts for %s", len(contacts), comp)
        all_contacts.extend(contacts)

    all_contacts = dedupe_contacts(all_contacts)

    missing_linkedin = sum(1 for c in all_contacts if not c.linkedin)
    if missing_linkedin:
        logging.warning("%d contacts missing LinkedIn", missing_linkedin)

    logging.info("Stage 3: Eazyreach verified emails")
    if eazy_mock:
        eazy = MockEazyreachClient(settings)
    else:
        eazy = EazyreachClient(settings)
    all_contacts = eazy.find_emails(all_contacts, settings.EAZYREACH_BATCH_SIZE)

    found_emails = sum(1 for c in all_contacts if c.email)
    logging.info("Stage 3 complete. %d/%d contacts have emails", found_emails, len(all_contacts))

    # Safety checkpoint (impressively explicit preview)
    eligible = [c for c in all_contacts if c.email]

    print("\nSafety screen")
    print(f"Found {len(eligible)} email contacts")
    print("")

    for c in eligible[:25]:
        title = c.title or "Unknown title"
        print(f"- {title} | {c.company} | {c.email}")

    if len(eligible) > 25:
        print(f"... and {len(eligible) - 25} more")

    print("")
    if args.dry_run:
        logging.info("Dry-run enabled. Not sending emails.")
        return

    confirm = input("Send emails? (y/n): ").strip().lower()
    if confirm != "y":
        logging.info("User declined sending. Exiting.")
        return

    logging.info("Stage 4: Brevo sending emails...")
    sent = 0

    if brevo_mock:
        brevo = MockBrevoClient(settings)
    else:
        brevo = BrevoClient(settings)

    for c in eligible:
        if not c.email:
            continue
        subject, body = render_email(settings, contact=c)
        # If dry-run is enabled we still don't call the real send method.
        if args.dry_run:
            logging.info("Dry-run: would send to %s <%s> | Subject: %s", c.name, c.email, subject)
            sent += 1
            continue

        brevo.send_personalized_email(
            to_email=c.email,
            to_name=c.name,
            subject=subject,
            body=body,
        )
        sent += 1

    logging.info("Done. Sent %d emails.", sent)


if __name__ == "__main__":
    main()

