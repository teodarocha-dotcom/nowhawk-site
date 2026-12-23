# NowHawk API: Morning Brief grátis

The free Morning Brief sign-up for nowhawk.com, hosted on Netlify (project `nowhawk-api`, https://nowhawk-api.netlify.app).

- `POST /api/teste` `{email, setor}`: e-mails a signed link to confirm. The answer is the same whatever the address.
- `POST /api/confirmar` `{t}`: from nowhawk.com/teste/confirmar/, after the click. Creates the contact in the
  Resend list "Morning Brief", with the sector, and sends the welcome.
- Only nowhawk.com may call it; 5 sign-ups and 10 confirmations a minute per address at most.

Needs one environment variable on Netlify, scope Functions: `RESEND_API_KEY` (full access). Nothing else is secret:
`lib/config.json` holds the public list and sector ids. To deploy after a change to the sectors, run
`python3 api/sync_config.py` and deploy this folder.
