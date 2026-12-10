# Alpha CertSig Elite — unified native operator website

Primary product: Operator Version, an independently operated Business-in-a-Box. Secondary product: direct certificate and NFT services when qualified. Intended fulfillment: signed buyer-named certificate and personalized KL-NFT bound to the signed license, without IP ownership transfer.

## Native WSL build and qualification

Required stack: React + Vite + React Router + FastAPI. The deployed entry point, port 3700 and frontend/dist directory are preserved. 27 independently prerendered public URLs, a separate noindex demonstration studio and account entry routes. Private account routes are served only by FastAPI.

From the repository root:
```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
cd frontend
npm ci
npm test
SITE_URL=https://alphacertsig.com npm run build
npm run test:site
cd ..
python -m pytest backend/tests backend/test_accounts.py backend/test_finance.py
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 3700
```

Do not start a second process on an occupied production port. Qualify in an isolated checkout and alternate port before authorized service updates. No containerization, tunnel changes, port changes or True Mark changes.

## Alpha CertSig APEX_DOC

Alpha CertSig owns an independent, ordinary source directory at `backend/apex_doc/` within this repository. No Git submodule, nested .git directory, external runtime checkout or dependency on APEX_2.0 is required. The initial source snapshot is taken from the previously tested APEX_2.0 commit a963d4b3ad3d6150e6e814cda02064b2f5354f9e; subsequent changes to this copy belong to Alpha CertSig. Preserve its proprietary license and source provenance. Install its dependencies from the repository copy:

```bash
python -m pip install -r backend/apex_doc/requirements.txt
```

The existing ALPHA_DEMO_TOKEN gate controls /studio demonstration. Keep disabled for public use until qualified. No authoritative issuance, minting, registration, rights grant or production keys. Never commit secrets or production records.

**Deployment caution:** the currently running checkout may have an ignored, locally imported `backend/apex_doc` directory. Before updating to main, preserve and compare that local copy in a separate secure backup. Do not force checkout, delete it or overwrite local changes. Qualify the merged release in a separate checkout first.

## Account and financing program

Registration disabled by default. Enable only after approving privacy terms, verifying HTTPS origin, configuring a privately managed random 32-byte hex ACS_ACCOUNT_KEY, restricting ACS_DATA to the service account and qualifying security/operations. Never commit keys. The existing /api/health, /api/status, /api/demo/operator and /demo-record contracts remain; account status is separate at /api/account/status.

Local administrative review: python -m backend.admin verification-code EMAIL; python -m backend.admin list; python -m backend.admin review ACCOUNT; python -m backend.admin decide ACCOUNT DECISION. Deliver verification codes privately to actual mailbox. No automated email, password recovery or web admin console. Qualify proxy rate limits, backup, restore and key recovery before accepting real data.

Calculator is illustrative until operator prices and discounts approved. Contract execution, live seat allocation, payments and license activation are not implemented. See docs/operator-program.md and draft installment agreement. An NFT image is not a minted token.

## Repository governance
Main is the authoritative website branch after reconciliation. Both original histories are retained. Legacy Next.js and container files are not active and are removed from the merged tree. Do not independently develop conflicting long-lived branches. Deployment remains a separate, qualified action.

## Development log
See [DEVLOG.md](DEVLOG.md) for recent repository and deployment notes.
