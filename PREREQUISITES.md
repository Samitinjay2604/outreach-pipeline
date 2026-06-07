# Outreach Pipeline — Setup & Gotchas

## Domain first (the gotcha)
The pipeline requires `company.domain` as the single human input.

**Order matters:**
1. Get a domain first (Namecheap)
2. Create a company email: `you@yourdomain`
3. Sign up for **Ocean.io** using that company email
4. Create accounts for **Prospeo**, **Eazyreach**, and **Brevo**
5. Configure API keys in `.env`

Why this matters:
- Ocean.io needs a company email to sign up.
- Without the domain → no company email → you can’t create Ocean.io account.

## Accounts / Tool signup (as provided)
- Namecheap: https://namecheap.com
- Ocean.io: https://ocean.io
- Prospeo: https://app.prospeo.io/api
- Eazyreach: https://eazyreach.app
- Brevo: https://app.brevo.com

## Safety / demo expectations
- The pipeline must run end-to-end: Domain → Ocean → Prospeo → Eazyreach → Brevo.
- No manual steps or copy/paste between stages.
- Before sending emails, show a summary of discovered contacts and ask for confirmation.

## Integration docs placeholders
API endpoint paths and request/response mappings are currently **placeholders** in `services/`.
Update them to match each provider’s official API docs.

