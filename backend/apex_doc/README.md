# Axiom Protocol Elite X

Product-agnostic forensic certificate engine. Axiom renders, signs, seals and
records forensic certificates. It doesn't know which product is calling it:
True Mark Mint, Alpha CertSig Elite and future applications each supply their
own brand, certificate profile and providers.

Consumers copy this repository's files into their own codebase (no submodules,
no nested git). This repository is the master copy.

## What it does

1. Governance authorizes the request.
2. The timestamp provider stamps it.
3. A canonical record is built and signed with Ed25519.
4. The record hash is anchored, or honestly left "not anchored" when offline.
5. The certificate is rendered deterministically from the signed record
   (up to 13 governed layers).
6. Artifacts are hashed into a manifest, which is signed.
7. The manifest goes to the registry, or is left "not registered" when offline.
8. The vault stores the record and manifest and appends a hash-chained audit event.

## Architecture

| Component | Module | Responsibility |
| --- | --- | --- |
| Axiom Core | `axiom/core.py` | Issuance, verification, lifecycle |
| ForensicCertificateRenderer | `axiom/render/renderer.py` | Up to 13 forensic layers (from forge v2.0) |
| Brand Profile | `profiles/brands/*.json` | House name, artwork, seal, palettes, officer |
| Certificate Profile | `profiles/certificates/*.json` | Taxonomy, fields, permitted depths |
| Crypto Provider | `axiom/crypto.py` | Ed25519 signing, ChaCha20-Poly1305 encryption |
| Timestamp Provider | `axiom/providers/timestamp.py` | ISS (existing module) or labeled system clock |
| Anchor Provider | `axiom/providers/network.py` | Offline provider; real chains plug in |
| Registry Provider | `axiom/providers/network.py` | Offline provider; CertSig plugs in |
| Vault Provider | `axiom/providers/vault.py` | Hash-chained audit log that fails closed |
| Governance | `axiom/providers/governance.py` | Explicit authorization; GOAT/APEX plugs in |
| Key Authority | `axiom/providers/governance.py` | Operator key files; demonstration keys |

Interfaces for every provider are in `axiom/providers/base.py`.

## Outputs

Every certificate, Classic or forensic, produces:
- a printable PDF (US Letter);
- 300 DPI PNG and JPEG print images;
- a 3000 x 3000 square marketplace image (`*_NFT_3000.png`) with the whole
  certificate fitted, uncropped, on a mat. Marketplaces show item images as
  1:1 squares, so nothing is cut off in a grid.

## Profiles

`0` Classic, `3`, `5`, `7`, `11`, `13`. Profile 0 replaced the former 2-layer
profile. A Classic certificate is just a certificate: one of 24 versioned
designs (`profiles/designs/classic.json`), generic fields (title, recipient,
description, date, organization, up to two signatures, logo), no forensic
layers and no verification claims. It needs no keys, registry or vault.

Rendered layers are visual. A certificate never claims an evidence profile
that requires a confirmed anchor or registration it doesn't have.

## Modes

- **Demonstration** (default): throwaway in-memory keys, offline providers,
  `DEMO-` certificate numbers, `_DEMONSTRATION` files and a printed notice.
  Never registered, never written to the vault.
- **Authoritative** (`--authoritative`): requires the operator's signing key,
  an authorization record (`approved_by`, `approved_at`, `scope: "issue"`) and
  non-demonstration providers. Any missing piece stops issuance.

Providers never report a confirmation they didn't obtain. Axiom rejects a
"confirmed" anchor without chain, transaction, block and the bound digest, and a
"registered" result without a readback matching the manifest.

## Use

```bash
pip install -r requirements.txt

# demonstration
python -m axiom issue --config examples/truemark.config.json --request examples/demonstration.request.json

# authoritative
python -m axiom keys init --signing-key keys/signing.pem --content-key keys/content.key
python -m axiom issue --config examples/truemark.config.json --request request.json --authoritative

# Classic certificate, and bulk from a master template plus a CSV
python -m axiom classic --config examples/truemark.config.json --request examples/classic.request.json
python -m axiom classic-batch --config examples/truemark.config.json --template examples/classic.template.json --csv examples/classic.recipients.csv

# verify (signatures, artifact hashes and byte-identical re-render)
python -m axiom verify --config examples/truemark.config.json --certificate output/<number> --trusted-key <hex>

python -m pytest
```

Python API:

```python
from axiom import AxiomEngine, IssueMode, load_config
engine = AxiomEngine(load_config("axiom.json"), anchor=MyChainAnchor(), registry=MyCertSigClient())
result = engine.issue(request, IssueMode.AUTHORITATIVE)
```

## Determinism

Every randomized forensic artifact (parchment texture, watermark rotation,
baseline drift, micro-noise) is drawn from a stream seeded by the record hash
and the layer name. PDFs are written in ReportLab's invariant mode. The same
signed record, renderer version and assets always reproduce byte-identical
files. Each record pins `renderer_version`, brand and profile versions and the
SHA-256 of every asset (`assets/ASSET_MANIFEST.json`).

## Versioned schemas

`axiom.config/1`, `axiom.brand/1`, `axiom.certificate_profile/1`,
`axiom.record/1`, `axiom.manifest/1`, `axiom.vault_event/1`,
`axiom.asset_manifest/1`. Bump `RENDERER_VERSION` in `axiom/versions.py` for
any change that could alter rendered output.

## Taxonomy

Forensic certificates: K, H, L (owned outright), KL, HL, LL (licensable), C (custom contract).
Retired: B, BL. Edit `profiles/certificates/standard.json` to change it.

## Lineage

- Renderer, layer profiles, forensic module registry, frame catalog and frames:
  True_Mark `certificate_generator_2x/truemark/forge_v2.0` and `templates/`.
- Signing scheme and ChaCha20-Poly1305: forge v2.0 `crypto_anchor.py` and `crypto_vault.py`.
- Classic designs, ornament and the marketplace image are new in this engine.
  Note: the 50 frame SVGs carried over from forge v2.0 are simple placeholders
  (one or two rectangles and corner circles each); the forensic renderer still
  uses them, layered over its procedural border.
- Batch chain linking and certificate seal approach: Axiom v1, `legacy/apex_v1/`.
- The Axiom v1 source (e-commerce API, CLI, original anchoring code) is preserved
  unchanged in `legacy/apex_v1/` and in git history (tag `pre-axiom-engine-checkpoint`).
  Its blockchain anchoring is kept there until its live behaviour is established.
