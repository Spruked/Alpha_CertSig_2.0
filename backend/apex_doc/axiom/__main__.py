"""Axiom command line.

  python -m axiom keys init --signing-key keys/signing.pem --content-key keys/content.key
  python -m axiom issue --config axiom.json --request request.json [--authoritative]
  python -m axiom verify --config axiom.json --certificate output/DEMO-TM-... [--trusted-key HEX]
  python -m axiom classic --config axiom.json --request classic.json
  python -m axiom classic-batch --config axiom.json --template template.json --csv recipients.csv
  python -m axiom profiles --config axiom.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import load_config
from .core import AxiomEngine, IssueMode
from .crypto import write_new_content_key, write_new_signing_key
from .errors import AxiomError
from .frame_catalog import list_frames
from .layer_profiles import list_layer_profiles


def engine_classic_designs(config):
    from .render.classic import load_designs

    if not config.classic_designs_path:
        return {}
    return {k: v["name"] for k, v in load_designs(config.classic_designs_path)["designs"].items()}


def read_csv_rows(path: Path):
    """CSV columns map to certificate fields; signature_name/title and signature2_name/title build signatures."""
    import csv

    rows = []
    with open(path, newline="", encoding="utf-8-sig") as handle:
        for raw in csv.DictReader(handle):
            row = {k.strip(): (v or "").strip() for k, v in raw.items() if k}
            signatures = []
            for prefix in ("signature", "signature2"):
                if row.get(f"{prefix}_name"):
                    signatures.append({"name": row.pop(f"{prefix}_name"), "title": row.pop(f"{prefix}_title", "")})
                else:
                    row.pop(f"{prefix}_name", None)
                    row.pop(f"{prefix}_title", None)
            if signatures:
                row["signatures"] = signatures
            rows.append(row)
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="axiom", description="Axiom forensic certificate engine")
    sub = parser.add_subparsers(dest="command", required=True)

    keys = sub.add_parser("keys", help="Key management")
    keys_sub = keys.add_subparsers(dest="keys_command", required=True)
    init = keys_sub.add_parser("init", help="Create new signing and content keys (never overwrites)")
    init.add_argument("--signing-key", required=True)
    init.add_argument("--content-key", required=True)

    issue = sub.add_parser("issue", help="Issue a certificate")
    issue.add_argument("--config", required=True)
    issue.add_argument("--request", required=True, help="Path to a JSON issuance request")
    issue.add_argument("--authoritative", action="store_true",
                       help="Authoritative issuance with configured keys and providers. Default is demonstration.")

    verify = sub.add_parser("verify", help="Verify a certificate folder")
    verify.add_argument("--config", required=True)
    verify.add_argument("--certificate", required=True)
    verify.add_argument("--trusted-key", action="append", help="Hex Ed25519 public key to trust (repeatable)")
    verify.add_argument("--no-rerender", action="store_true")

    classic = sub.add_parser("classic", help="Create a Classic (0-layer) certificate")
    classic.add_argument("--config", required=True)
    classic.add_argument("--request", required=True)

    batch = sub.add_parser("classic-batch", help="Create Classic certificates from a master template and a CSV")
    batch.add_argument("--config", required=True)
    batch.add_argument("--template", required=True, help="JSON master template (design, title, organization...)")
    batch.add_argument("--csv", required=True, help="One row per certificate; columns override the template")

    profiles = sub.add_parser("profiles", help="List layer profiles, frames and classes")
    profiles.add_argument("--config", required=True)

    args = parser.parse_args(argv)
    try:
        if args.command == "keys":
            fingerprint = write_new_signing_key(Path(args.signing_key))
            write_new_content_key(Path(args.content_key))
            print(json.dumps({"signing_key": args.signing_key, "fingerprint": fingerprint,
                              "content_key": args.content_key}, indent=2))
            return 0

        config = load_config(args.config)
        if args.command == "profiles":
            print(json.dumps({
                "classes": {k: v.name for k, v in config.certificate_profile.classes.items()},
                "retired_classes": config.certificate_profile.retired_classes,
                "layer_profiles": [p["label"] for p in list_layer_profiles()],
                "frames": [f["frame_id"] for f in list_frames()],
                "classic_designs": list(engine_classic_designs(config)),
            }, indent=2))
            return 0

        engine = AxiomEngine(config)
        if args.command == "classic":
            request = json.loads(Path(args.request).read_text(encoding="utf-8"))
            print(json.dumps(engine.create_classic(request), indent=2))
            return 0
        if args.command == "classic-batch":
            template = json.loads(Path(args.template).read_text(encoding="utf-8"))
            rows = read_csv_rows(Path(args.csv))
            results = engine.create_classic_batch(template, rows)
            print(json.dumps({"created": len(results), "documents": [r["document_id"] for r in results]}, indent=2))
            return 0
        if args.command == "issue":
            request = json.loads(Path(args.request).read_text(encoding="utf-8"))
            mode = IssueMode.AUTHORITATIVE if args.authoritative else IssueMode.DEMONSTRATION
            print(json.dumps(engine.issue(request, mode), indent=2))
            return 0
        if args.command == "verify":
            result = engine.verify(args.certificate, trusted_keys=args.trusted_key, rerender=not args.no_rerender)
            print(json.dumps(result, indent=2))
            return 0 if result["valid"] else 1
    except AxiomError as error:
        print(json.dumps({"error": type(error).__name__, "message": str(error)}), file=sys.stderr)
        return 2
    return 1


if __name__ == "__main__":
    sys.exit(main())
