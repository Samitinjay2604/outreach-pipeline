# Outreach Pipeline (Ocean.io → Prospeo → Eazyreach → Brevo)

## What this project does
End-to-end automated cold-email outreach pipeline:
1. **Ocean.io** finds similar companies
2. **Prospeo** finds decision-makers (CEO/CTO/Founder/VP Engineering/VP Product)
3. **Eazyreach** verifies work emails from LinkedIn
4. **Brevo** sends personalized cold emails

## Important
API endpoints and request/response mappings are **placeholders** inside `services/` and must be aligned with each vendor’s official docs.

## Setup
### 1) Create a virtual environment (recommended)
```bash
pip install -r requirements.txt
```

### 2) Environment variables (.env)
Create `outreach-pipeline/.env` with at least:
```env
OCEAN_API_KEY=
PROSPEO_API_KEY=
EAZYREACH_API_KEY=
BREVO_API_KEY=
BREVO_SENDER_EMAIL=your@email.com
EMAIL_SIGNATURE=Samit

# Optional
SIMILAR_COMPANIES_LIMIT=20
PROSPEO_CONTACTS_PER_COMPANY=10
EAZYREACH_BATCH_SIZE=20
MAX_RETRIES=4
REQUEST_TIMEOUT_S=30
```

## Run
Dry-run (no sending):
```bash
python main.py openai.com --dry-run
```

Send (will prompt for confirmation):
```bash
python main.py openai.com --send
```

## Logs
- `outreach-pipeline/logs/pipeline.log`

## Troubleshooting

- Ocean API: if you receive a 400 error with message
	`{"detail":"Plan version not supported for this endpoint"}` you likely
	need a different Ocean plan or a different endpoint/base URL. You can
	try:

	- Passing an override on the CLI: `--ocean-key` and `--ocean-base-url`.
	- Checking your Ocean account or support to confirm which API version
		and endpoints are available for your plan.

- If you don't have working API keys for all vendors, run with
	`--dry-run` to exercise the orchestration and safety checks without
	sending emails. Some vendor calls may still return HTTP errors in
	dry-run if the API rejects the request (e.g., unsupported plan).

## Quick tips

- To provide keys without creating `.env`, use CLI overrides where supported:

```bash
python main.py openai.com --dry-run --ocean-key "<token>" --ocean-base-url "https://api.ocean.io"
```

- The `services/` implementations contain placeholder endpoints and
	request shapes; align them with each vendor's official docs before
	running in production.

## Code structure
- `main.py` orchestrates the pipeline and does safety checkpoint + dedupe
- `services/*.py` contains one integration per API
- `models/contact.py` defines the Contact dataclass

