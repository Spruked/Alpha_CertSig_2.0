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
