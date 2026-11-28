"""Product adapter for the pinned local APEX_DOC/AXIOM copy."""
import io
import json
from pathlib import Path
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / "backend" / "apex_doc"
PIN = "a963d4b3ad3d6150e6e814cda02064b2f5354f9e"


def engine_available():
    stamp = ENGINE / ".source-commit"
    return (ENGINE / "axiom" / "__init__.py").is_file() and stamp.is_file() and stamp.read_text().strip() == PIN


def render_operator_demo(owner: str) -> bytes:
    if not engine_available():
        raise RuntimeError("Pinned engine not installed.")
    if str(ENGINE) not in sys.path:
        sys.path.insert(0, str(ENGINE))
    from axiom import AxiomEngine, IssueMode, load_config

    with tempfile.TemporaryDirectory(prefix="alpha-demo-") as tmp:
        work = Path(tmp)
        brand = json.loads((ENGINE / "profiles/brands/axiom-neutral.json").read_text())
        brand.update({"brand_id": "alpha-certsig-demo", "house_name": "ALPHA CERTSIG ELITE",
                      "certificate_prefix": "ACS", "pdf_author": "Alpha CertSig Elite",
                      "subtitle": "OPERATOR LICENSE DEMONSTRATION",
                      "seal_text": ["ALPHA CERTSIG", "DEMONSTRATION"],
                      "assets_root": str(ROOT / "frontend/public"),
                      "assets": {"logo": "alpha-crest.png"}})
        brand["palette"].update({"primary_blue":"#0A1016","gold":"#E3AD55","dark_slate":"#202A32","brown":"#80382B"})
        (work / "brand.json").write_text(json.dumps(brand))
        config = {
            "schema_version": "axiom.config/1", "issuer_id": "alpha-certsig-demonstration",
            "brand": "brand.json", "certificate_profile": str(ENGINE / "profiles/certificates/standard.json"),
            "paths": {"frames_dir": str(ENGINE / "assets/frames"), "output_dir": "output",
                      "vault_dir": "vault", "classic_designs": str(ENGINE / "profiles/designs/classic.json"),
                      "fonts_dir": str(ENGINE / "assets/fonts")},
            "keys": {},
            "providers": {"timestamp": {"type": "system"}, "anchor": {"type": "offline"},
                          "registry": {"type": "offline", "verify_base_url": "https://alphacertsig.com/demo-record"},
                          "governance": {"type": "require_authorization"}}
        }
        cfg = work / "config.json"
        cfg.write_text(json.dumps(config))
        engine = AxiomEngine(load_config(cfg))
        result = engine.issue({"certificate_class": "KL", "layer_count": 13,
                               "asset_title": "Operator License Demonstration",
                               "owner": owner, "nft_backed": False, "export_images": True},
                              IssueMode.DEMONSTRATION)
        if (result["mode"] != "demonstration" or result["anchor"]["status"] != "not_anchored"
                or result["registration"]["status"] != "not_registered" or result["vault_event"] is not None):
            raise RuntimeError("Unsafe demonstration result.")
        output = Path(result["output_dir"]).resolve()
        if not output.is_relative_to(work):
            raise RuntimeError("Unexpected output location.")
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            for file in sorted(output.iterdir()):
                if file.is_file() and not file.is_symlink():
                    archive.write(file, file.name)
            archive.writestr("DEMONSTRATION.txt",
                             "Demonstration only. No rights granted, no authoritative license issued, no token minted, no anchor or registry registration. The NFT image is not a minted NFT. Demo signing keys are temporary.\n")
        return buffer.getvalue()
