# Alpha CertSig Elite — native migration candidate

Primary product: Operator Version, an independently operated Business-in-a-Box.
Secondary product: direct certificate and NFT services when qualified.
The Operator Version fulfillment target is a signed buyer-named certificate and personalized KL-NFT bound to the signed license; no IP ownership transfer is implied.

## Native WSL development

From repository root, with Node compatible with the pinned Vite lock and Python 3.10+:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
cd frontend
npm ci
npm run build
cd ..
python -m pytest backend/tests
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 3700
```

FastAPI serves the built React/Vite site and API on port 3700. For hot reload run npm run dev in frontend separately. The existing Cloudflare hostname/origin remains unchanged. Do not expose or restart the site without owner approval.

## Independent APEX_DOC integration

The proprietary engine is not duplicated into this public website repository. The explicit local import makes a standalone runtime copy at backend/apex_doc, pinned to APEX_2.0 commit a963d4b3ad3d6150e6e814cda02064b2f5354f9e, without nested git or submodule. Review licensing before distribution.

```bash
python scripts/install_apex_doc.py
python -m pip install -r backend/apex_doc/requirements.txt
```

To enable operator-only demonstration on a controlled local origin, set ALPHA_DEMO_TOKEN to a randomly generated secret of at least 32 ASCII characters in the server environment. Never commit or publish the token. Leave disabled for public deployment until access controls, rate limits and end-to-end tests are qualified. The /studio page calls the real engine to create a buyer-named, demonstration-only signed KL certificate and NFT image package. No real license is issued and no NFT is minted by this route.

Authoritative issuance, checkout, live multi-chain anchoring, CertSig registry, GOAT/APEX adapter and license-first smart contract minting are not implemented in this migration. Do not present them as operational. No customer production keys are used.

## Preservation and release

The existing homepage JSX was migrated and its original CSS extracted unchanged. The existing Next.js source is retained as reference; the active frontend is src/main.jsx with Vite. Alpha CertSig uses native deployment exclusively. Legacy Docker and NGINX deployment files have been removed. Cloudflare routing changes require owner approval and successful local validation. The previous main commit remains the recovery checkpoint. Validate native builds and real engine rendering before promotion or deployment.

Public terminology: NFT image, not art. An image is not a minted token.
