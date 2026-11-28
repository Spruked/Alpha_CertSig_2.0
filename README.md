# Alpha CertSig Elite — multipage operator program
Active frontend: `frontend/` (Next.js App Router, static export). Root-level legacy source files are retained for provenance and are not the active build.
 
## Native development / public build
```bash
cd frontend
npm ci
npm test
npm run build
npm run test:site
```
Serve `frontend/out` with an HTTP server supporting extensionless HTML paths and correct 404 responses. Existing deployment files are retained without change. Do not containerize a new release or modify Cloudflare until approved.

The public pages use independent URL paths, shared semantic navigation, per-page metadata, canonical URLs and generated sitemap/robots. Private account URLs are excluded from indexing. Static account entry pages are intentionally fail-closed until a native account service is configured. The public calculator uses integer cents and illustrative prices only, not a commercial quote.
 
No live discount amounts, license prices, seat availability, customer records, checkout, issuance or financing activation are authorized by this branch. See `docs/operator-program.md` for remaining qualification and commercial decisions.

## Native account-service preview (not production qualified)

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt httpx
python -m unittest discover -v
uvicorn accounts:APP --host 127.0.0.1 --port 3700
```

The native server serves the frontend export and authenticated account routes. Do not start it on a port already occupied by the existing website. Account registration is disabled by default. Only enable after approving privacy terms, verifying the HTTPS origin, setting a privately managed random 32-byte hex key, restricting the data directory to the service account and completing operational/security qualification. Keep the key outside Git. The local administrator can issue an email verification code using `python admin.py verification-code EMAIL`; delivery is manual to the actual mailbox, never through public pages. Review applications with the local CLI. No contract execution, payment processing, live seat allocation or license activation is implemented or enabled.

Do not expose the CLI to the internet. The shared origin rate limiter is basic; validate reverse proxy forwarding and deploy stronger edge controls before launch. No automated email delivery, password recovery or production administrator console is included. The event table records application events but is not an immutable forensic ledger. Test and approve backup, restore and key recovery before collecting real data.
