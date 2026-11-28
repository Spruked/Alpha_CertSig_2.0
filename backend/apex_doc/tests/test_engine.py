"""Axiom acceptance tests: determinism, fail-closed issuance, honest providers."""

import json
import shutil
from pathlib import Path

import pytest

from axiom import AxiomEngine, IssueMode, load_config
from axiom.chain import batch_anchor_hash, verify_chain
from axiom.crypto import write_new_content_key, write_new_signing_key
from axiom.errors import (
    AuthorizationError,
    KeyAuthorityError,
    ProviderError,
    TaxonomyError,
    VaultIntegrityError,
)
from axiom.identifiers import allocate_certificate_number, is_valid_certificate_number

ROOT = Path(__file__).resolve().parents[1]

AUTH = {"approved_by": "test-operator", "approved_at": "2026-11-27T00:00:00Z", "scope": "issue"}


@pytest.fixture()
def workspace(tmp_path):
    config = json.loads((ROOT / "examples" / "truemark.config.json").read_text())
    config["brand"] = str(ROOT / "profiles/brands/truemark.json")
    config["certificate_profile"] = str(ROOT / "profiles/certificates/standard.json")
    config["paths"] = {
        "frames_dir": str(ROOT / "assets/frames"),
        "output_dir": str(tmp_path / "output"),
        "vault_dir": str(tmp_path / "vault"),
        "classic_designs": str(ROOT / "profiles/designs/classic.json"),
        "fonts_dir": str(ROOT / "assets/fonts"),
    }
    config["keys"] = {"signing_key": str(tmp_path / "keys/signing.pem"), "content_key": str(tmp_path / "keys/content.key")}
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config))
    return tmp_path, path


def make_engine(config_path, **providers):
    return AxiomEngine(load_config(config_path), **providers)


def request(**overrides):
    base = {"certificate_class": "K", "layer_count": 13, "asset_title": "Test certificate", "owner": "Test Owner"}
    base.update(overrides)
    return base


def init_keys(tmp_path):
    write_new_signing_key(tmp_path / "keys/signing.pem")
    write_new_content_key(tmp_path / "keys/content.key")


# --- demonstration ---------------------------------------------------------

def test_demonstration_is_labeled_and_never_registered(workspace):
    tmp, cfg = workspace
    result = make_engine(cfg).issue(request(nft_backed=True), IssueMode.DEMONSTRATION)
    assert result["certificate_number"].startswith("DEMO-")
    assert result["artifacts"]["pdf"].endswith("_DEMONSTRATION.pdf")
    assert result["registration"]["status"] == "not_registered"
    assert result["vault_event"] is None
    assert not (tmp / "vault/audit/events.jsonl").exists()


def test_rerender_is_byte_identical(workspace):
    _, cfg = workspace
    engine = make_engine(cfg)
    result = engine.issue(request(nft_backed=True), IssueMode.DEMONSTRATION)
    report = engine.verify(result["output_dir"])
    assert report["valid"]
    assert all(report["checks"]["deterministic_rerender"].values())


def test_different_records_render_differently(workspace):
    _, cfg = workspace
    engine = make_engine(cfg)
    a = engine.issue(request(), IssueMode.DEMONSTRATION)
    b = engine.issue(request(), IssueMode.DEMONSTRATION)
    pa = Path(a["artifacts"]["pdf"]).read_bytes()
    pb = Path(b["artifacts"]["pdf"]).read_bytes()
    assert pa != pb


@pytest.mark.parametrize("layers", [3, 5, 7, 11, 13])
def test_every_governed_depth_renders(workspace, layers):
    _, cfg = workspace
    result = make_engine(cfg).issue(request(layer_count=layers), IssueMode.DEMONSTRATION)
    assert Path(result["artifacts"]["pdf"]).stat().st_size > 1000


# --- taxonomy --------------------------------------------------------------

@pytest.mark.parametrize("code", ["B", "BL", "B-NFT"])
def test_business_classes_are_retired(workspace, code):
    _, cfg = workspace
    with pytest.raises(TaxonomyError):
        make_engine(cfg).issue(request(certificate_class=code), IssueMode.DEMONSTRATION)


@pytest.mark.parametrize("code", ["K", "H", "L", "KL", "HL", "LL", "C"])
def test_active_classes_issue(workspace, code):
    _, cfg = workspace
    result = make_engine(cfg).issue(request(certificate_class=code, layer_count=3), IssueMode.DEMONSTRATION)
    assert result["certificate_number"]


# --- authoritative: fail closed ---------------------------------------------

def test_authoritative_without_keys_fails_closed(workspace):
    _, cfg = workspace
    with pytest.raises(KeyAuthorityError):
        make_engine(cfg).issue(request(authorization=AUTH), IssueMode.AUTHORITATIVE)


def test_authoritative_without_authorization_fails_closed(workspace):
    tmp, cfg = workspace
    init_keys(tmp)
    with pytest.raises(AuthorizationError):
        make_engine(cfg).issue(request(), IssueMode.AUTHORITATIVE)


def test_authoritative_issue_records_vault_and_stays_honest_offline(workspace):
    tmp, cfg = workspace
    init_keys(tmp)
    evidence = tmp / "evidence.txt"
    evidence.write_text("private source evidence")
    engine = make_engine(cfg)
    result = engine.issue(request(authorization=AUTH, private_evidence_path=str(evidence)), IssueMode.AUTHORITATIVE)
    assert is_valid_certificate_number(result["certificate_number"])
    assert result["artifacts"]["pdf"].endswith("_OFFICIAL.pdf")
    assert result["anchor"]["status"] == "not_anchored"
    assert result["registration"]["status"] == "not_registered"
    assert result["vault_event"]["event_id"] == 1
    package = json.loads((Path(result["output_dir"]) / "private_evidence.enc.json").read_text())
    assert package["algorithm"] == "ChaCha20-Poly1305"
    assert "private source evidence" not in json.dumps(package)
    report = engine.verify(result["output_dir"], trusted_keys=[result["verifying_key"]])
    assert report["valid"]


def test_tampered_artifact_is_detected(workspace):
    tmp, cfg = workspace
    init_keys(tmp)
    engine = make_engine(cfg)
    result = engine.issue(request(authorization=AUTH), IssueMode.AUTHORITATIVE)
    pdf = Path(result["artifacts"]["pdf"])
    pdf.write_bytes(pdf.read_bytes() + b"%tampered")
    assert not engine.verify(result["output_dir"])["valid"]


def test_untrusted_key_fails_verification(workspace):
    tmp, cfg = workspace
    init_keys(tmp)
    engine = make_engine(cfg)
    result = engine.issue(request(authorization=AUTH), IssueMode.AUTHORITATIVE)
    assert not engine.verify(result["output_dir"], trusted_keys=["00" * 32], rerender=False)["valid"]


# --- providers may not fabricate --------------------------------------------

class FabricatingAnchor:
    provider_id = "fabricating"
    demonstration_only = False

    def anchor(self, digest_hex, context):
        return {"status": "confirmed", "chain": "polygon"}  # no transaction, no block


def test_unsupported_confirmation_is_rejected(workspace):
    tmp, cfg = workspace
    init_keys(tmp)
    with pytest.raises(ProviderError):
        make_engine(cfg, anchor=FabricatingAnchor()).issue(request(authorization=AUTH), IssueMode.AUTHORITATIVE)


def test_vault_chain_fails_closed_on_corruption(workspace):
    tmp, cfg = workspace
    init_keys(tmp)
    engine = make_engine(cfg)
    engine.issue(request(authorization=AUTH), IssueMode.AUTHORITATIVE)
    log = tmp / "vault/audit/events.jsonl"
    log.write_text(log.read_text() + "{not json\n")
    with pytest.raises(VaultIntegrityError):
        engine.issue(request(authorization=AUTH), IssueMode.AUTHORITATIVE)


# --- batch chain (preserved from Axiom v1) ----------------------------------

def test_batch_chain_links_and_verifies(workspace):
    tmp, cfg = workspace
    init_keys(tmp)
    engine = make_engine(cfg)
    anchor_hash = batch_anchor_hash("APX-TEST", 2, "ORG", {})
    first = engine.issue(request(authorization=AUTH, batch={"batch_id": "APX-TEST", "ordinal": 1, "total": 2, "anchor_hash": anchor_hash}), IssueMode.AUTHORITATIVE)
    rec1 = json.loads((Path(first["output_dir"]) / "record.json").read_text())["record"]
    from axiom.crypto import payload_hash

    body1 = {k: v for k, v in rec1.items() if k != "batch"}
    second = engine.issue(
        request(authorization=AUTH, batch={"batch_id": "APX-TEST", "ordinal": 2, "total": 2,
                                           "anchor_hash": anchor_hash, "previous_record_hash": payload_hash(body1)}),
        IssueMode.AUTHORITATIVE,
    )
    rec2 = json.loads((Path(second["output_dir"]) / "record.json").read_text())["record"]
    body2 = {k: v for k, v in rec2.items() if k != "batch"}
    report = verify_chain([
        {"record_hash": payload_hash(body1), "link": rec1["batch"]},
        {"record_hash": payload_hash(body2), "link": rec2["batch"]},
    ])
    assert report["valid"]


def test_certificate_numbers_carry_check_character():
    number = allocate_certificate_number("TM")
    assert is_valid_certificate_number(number)
    broken = number[:-1] + ("0" if number[-1] != "0" else "1")
    assert not is_valid_certificate_number(broken)


def test_asset_manifest_matches_assets():
    import hashlib

    manifest = json.loads((ROOT / "assets/ASSET_MANIFEST.json").read_text())
    for relative, digest in manifest["files"].items():
        assert hashlib.sha256((ROOT / "assets" / relative).read_bytes()).hexdigest() == digest, relative


# --- profile 0: Classic ------------------------------------------------------

def test_two_layer_profile_is_retired(workspace):
    from axiom.errors import ConfigurationError

    _, cfg = workspace
    with pytest.raises(ConfigurationError):
        make_engine(cfg).issue(request(layer_count=2), IssueMode.DEMONSTRATION)


def test_forensic_certificates_include_square_marketplace_image(workspace):
    from PIL import Image

    _, cfg = workspace
    result = make_engine(cfg).issue(request(), IssueMode.DEMONSTRATION)
    with Image.open(result["artifacts"]["nft_image"]) as image:
        assert image.size == (3000, 3000)
    with Image.open(result["artifacts"]["png"]) as image:
        assert image.size == (3300, 2550)


CLASSIC = {
    "layer_count": 0, "title": "Certificate of Achievement", "organization": "Test Organization",
    "recipient": "Test Recipient", "description": "For testing.", "date": "November 27, 2026",
    "signatures": [{"name": "Test Signer", "title": "Director"}],
}


def test_all_24_classic_designs_render(workspace):
    from PIL import Image

    _, cfg = workspace
    engine = make_engine(cfg)
    designs = list(engine.classic.designs)
    assert len(designs) == 24
    for design_id in designs:
        result = engine.issue({**CLASSIC, "design_id": design_id})
        assert result["mode"] == "classic"
        with Image.open(result["artifacts"]["nft_image"]) as image:
            assert image.size == (3000, 3000)


def test_classic_is_deterministic_and_carries_no_forensic_claims(workspace):
    import fitz

    tmp, cfg = workspace
    engine = make_engine(cfg)
    a = engine.create_classic({**CLASSIC, "design_id": "royal-navy", "document_id": "A"})
    b = engine.create_classic({**CLASSIC, "design_id": "royal-navy", "document_id": "B"})
    assert Path(a["artifacts"]["pdf"]).read_bytes() == Path(b["artifacts"]["pdf"]).read_bytes()
    text = fitz.open(a["artifacts"]["pdf"])[0].get_text().upper()
    for claim in ("VERIFICATION", "RECORD HASH", "SIGNATURE ID", "SCAN TO VERIFY"):
        assert claim not in text
    assert not (tmp / "vault/audit/events.jsonl").exists()


def test_classic_batch_from_template(workspace):
    _, cfg = workspace
    engine = make_engine(cfg)
    results = engine.create_classic_batch({**CLASSIC, "design_id": "greek-academy"},
                                          [{"recipient": "One"}, {"recipient": "Two"}])
    assert len({r["document_id"] for r in results}) == 2
