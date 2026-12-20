# NowHawk API: Semana grátis

The free-week sign-up for nowhawk.com, hosted on Netlify (project `nowhawk-api`, https://nowhawk-api.netlify.app).

- `POST /api/teste` `{email, setor}`: e-mails a signed link to confirm. The answer is the same whatever the address.
- `POST /api/confirmar` `{t}`: from nowhawk.com/teste/confirmar/, after the click. Creates the contact in the
  Resend lists "Morning Brief" and "Semana grátis", with the sector, and sends the welcome.
- Only nowhawk.com may call it; 5 sign-ups and 10 confirmations a minute per address at most.
- The robot `engine/asaas.py sync` ends each week after 7 days (one e-mail with the links to subscribe).

Needs one environment variable on Netlify, scope Functions: `RESEND_API_KEY` (full access). Nothing else is secret:
`lib/config.json` holds the public list and sector ids. To deploy after a change to the sectors, run
`python3 api/sync_config.py` and deploy this folder.
