"""Axiom Core: certificate orchestration and lifecycle.

Issuance order:
  1. Governance authorizes the request (authoritative mode needs a record).
  2. The timestamp provider stamps it.
  3. The canonical record is built and signed (Ed25519).
  4. The record hash is anchored (or honestly left not anchored).
  5. The certificate is rendered deterministically from the signed record.
  6. Artifacts are hashed into a manifest, which is signed.
  7. The manifest is submitted to the registry (or left not registered).
  8. The vault stores the record and manifest and appends an audit event.

Demonstration mode uses throwaway keys and offline providers, stamps every
artifact as a demonstration and can never produce an authoritative record.
Authoritative mode fails closed on any missing key, authorization or
invalid provider result.
"""

from __future__ import annotations

import enum
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from .chain import build_link
from .config import AxiomConfig
from .crypto import Signer, payload_hash, sha256_file, verify_payload
from .errors import AxiomError, ConfigurationError, KeyAuthorityError, ProviderError
from .identifiers import allocate_certificate_number
from .layer_profiles import get_layer_profile
from .frame_catalog import get_frame
from .providers.base import require_fields
from .providers.governance import DemonstrationKeyAuthority, FileKeyAuthority, build_governance_provider
from .providers.network import OfflineAnchorProvider, OfflineRegistryProvider, build_anchor_provider, build_registry_provider
from .providers.timestamp import build_timestamp_provider
from .providers.vault import FileVaultProvider
from .render import ForensicCertificateRenderer
from .render.classic import ClassicCertificateRenderer
from .versions import CLASSIC_SCHEMA, ENGINE_VERSION, MANIFEST_SCHEMA, RECORD_SCHEMA, RENDERER_VERSION


class IssueMode(str, enum.Enum):
    DEMONSTRATION = "demonstration"
    AUTHORITATIVE = "authoritative"


SIGNED_RECORD_FIELDS = ("record", "signature")


def _asset_fingerprint(config: AxiomConfig) -> Dict[str, Any]:
    """Hash every rendering input so a record pins the exact assets it used."""
    assets = {}
    for key, path in sorted(config.brand.assets.items()):
        if path is not None:
            assets[key] = sha256_file(path)
    frames = hashlib.sha256()
    for frame_file in sorted(config.frames_dir.glob("*.svg")):
        frames.update(frame_file.name.encode())
        frames.update(sha256_file(frame_file).encode())
    return {
        "brand_assets": assets,
        "frames": frames.hexdigest(),
        "brand_profile": sha256_file(config.brand.source_path) if config.brand.source_path else None,
        "certificate_profile": sha256_file(config.certificate_profile.source_path)
        if config.certificate_profile.source_path
        else None,
    }


class AxiomEngine:
    def __init__(
        self,
        config: AxiomConfig,
        *,
        timestamp=None,
        anchor=None,
        registry=None,
        vault=None,
        governance=None,
        keys=None,
    ):
        """Providers default to those named in config; pass objects to plug in your own."""
        self.config = config
        base = config.source_path.parent if config.source_path else Path.cwd()
        p = config.providers
        self.timestamp = timestamp or build_timestamp_provider(p.get("timestamp", {}), base)
        self.anchor = anchor or build_anchor_provider(p.get("anchor", {}), base)
        self.registry = registry or build_registry_provider(p.get("registry", {}), base)
        self.vault = vault or FileVaultProvider(config.vault_dir)
        self.governance = governance or build_governance_provider(p.get("governance", {}), base)
        self.keys = keys or FileKeyAuthority(config.signing_key_path, config.content_key_path)
        self.renderer = ForensicCertificateRenderer(config.brand, config.frames_dir)
        self._classic: Optional[ClassicCertificateRenderer] = None

    # ---------------------------------------------------------------- classic

    @property
    def classic(self) -> ClassicCertificateRenderer:
        if self._classic is None:
            if not self.config.classic_designs_path or not self.config.fonts_dir:
                raise ConfigurationError("Classic certificates need 'classic_designs' and 'fonts_dir' paths in the config.")
            self._classic = ClassicCertificateRenderer(self.config.classic_designs_path, self.config.fonts_dir)
        return self._classic

    def create_classic(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Render a Classic (0-layer) certificate. No keys, registry, anchor or vault are involved."""
        renderer = self.classic
        fields = ("design_id", "title", "presentation_line", "recipient", "description", "organization",
                  "date", "signatures", "logo", "seal_text", "seal_center")
        content = {k: request.get(k) for k in fields if request.get(k) not in (None, "", [])}
        if not content.get("date"):
            from datetime import datetime
            utc = datetime.fromisoformat(self.timestamp.now()["utc_iso"])
            content["date"] = f"{utc.strftime('%B')} {utc.day}, {utc.year}"
        for key in ("logo",):
            if content.get(key) and not Path(content[key]).is_file():
                raise ConfigurationError(f"{key} file not found: {content[key]}")
        for signature in content.get("signatures", []):
            if signature.get("image") and not Path(signature["image"]).is_file():
                raise ConfigurationError(f"Signature image not found: {signature['image']}")
        document = {
            "schema_version": CLASSIC_SCHEMA,
            "content": content,
            "design_catalog_version": renderer.catalog_version,
            "renderer_version": RENDERER_VERSION,
            "layer_count": 0,
        }
        content_hash = payload_hash(document)
        stem = request.get("document_id") or f"AXC-{content_hash[:12].upper()}"
        out_dir = self.config.output_dir / "classic" / stem
        artifacts = renderer.render(content, out_dir, stem, seed=content_hash)
        document["artifacts"] = {k: {"file": v.name, "sha256": sha256_file(v)} for k, v in sorted(artifacts.items())}
        (out_dir / "certificate.json").write_text(json.dumps(document, indent=2, sort_keys=True), encoding="utf-8")
        return {
            "mode": "classic",
            "document_id": stem,
            "output_dir": str(out_dir),
            "artifacts": {k: str(v) for k, v in artifacts.items()},
            "content_hash": content_hash,
            "note": "Classic certificates have no forensic layers and make no verification claim.",
        }

    def create_classic_batch(self, template: Dict[str, Any], rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """One master template, one certificate per row (row values override the template)."""
        results = []
        for row in rows:
            merged = {**template, **{k: v for k, v in row.items() if v not in (None, "")}}
            results.append(self.create_classic(merged))
        return results

    # ------------------------------------------------------------------ issue

    def issue(self, request: Dict[str, Any], mode: IssueMode | str = IssueMode.DEMONSTRATION) -> Dict[str, Any]:
        if request.get("layer_count") is not None and int(request["layer_count"]) == 0:
            return self.create_classic(request)
        mode = IssueMode(mode)
        demo = mode is IssueMode.DEMONSTRATION
        cfg = self.config
        profile = cfg.certificate_profile

        cert_class = profile.resolve_class(request.get("certificate_class", ""))
        layer_count = profile.resolve_layer_count(request.get("layer_count"))
        frame_id = get_frame(request.get("frame_id") or profile.default_frame_id)["frame_id"]
        nft_backed = bool(request.get("nft_backed", False))

        if demo:
            keys = DemonstrationKeyAuthority()
            anchor, registry_submit = OfflineAnchorProvider(), False
        else:
            keys = self.keys
            if getattr(keys, "demonstration_only", False):
                raise KeyAuthorityError("Demonstration keys cannot sign an authoritative certificate.")
            for provider in (self.anchor, self.registry):
                if getattr(provider, "demonstration_only", False):
                    raise ConfigurationError(f"Provider '{provider.provider_id}' is demonstration-only.")
            anchor, registry_submit = self.anchor, True

        authorization = self.governance.authorize("issue", request, mode.value)
        signer: Signer = keys.signer()  # raises KeyAuthorityError when keys are missing
        time_evidence = self.timestamp.now()

        certificate_number = request.get("certificate_number") or allocate_certificate_number(
            ("DEMO-" if demo else "") + cfg.brand.certificate_prefix
        )
        if demo and "DEMO" not in certificate_number:
            certificate_number = f"DEMO-{certificate_number}"

        private_evidence = None
        encrypted_package = None
        if request.get("private_evidence_path"):
            source = Path(request["private_evidence_path"])
            plaintext = source.read_bytes()
            cipher = keys.content_cipher()
            encrypted_package = cipher.encrypt(plaintext, associated_data=certificate_number.encode())
            private_evidence = {
                "sha256": hashlib.sha256(plaintext).hexdigest(),
                "bytes": len(plaintext),
                "filename": source.name,
                "encryption": cipher.algorithm,
            }

        verification_url = self.registry.verification_url(certificate_number) if hasattr(
            self.registry, "verification_url"
        ) else None
        if not verification_url:
            raise ConfigurationError("The registry provider must supply verification URLs.")

        record = {
            "schema_version": RECORD_SCHEMA,
            "mode": mode.value,
            "certificate_number": certificate_number,
            "certificate_class": cert_class.code,
            "certificate_class_name": cert_class.name,
            "licensable": cert_class.licensable,
            "palette_key": cert_class.palette,
            "layer_count": layer_count,
            "layer_profile": get_layer_profile(layer_count)["label"],
            "frame_id": frame_id,
            "watermark_variant": request.get("watermark_variant", "signature"),
            "nft_backed": nft_backed,
            "export_images": bool(request.get("export_images", nft_backed)),
            "asset_title": request.get("asset_title", ""),
            "subject": {k: request.get(k) for k in ("owner", "wallet", "chain_id", "ipfs_hash") if request.get(k)},
            "officer": cfg.brand.officer,
            "issuer_id": cfg.issuer_id,
            "time_evidence": time_evidence,
            "verification_url": verification_url,
            "private_evidence": private_evidence,
            "authorization": authorization,
            "brand": {"brand_id": cfg.brand.brand_id, "version": cfg.brand.version},
            "certificate_profile": {"profile_id": profile.profile_id, "version": profile.version},
            "engine_version": ENGINE_VERSION,
            "renderer_version": RENDERER_VERSION,
            "asset_fingerprint": _asset_fingerprint(cfg),
        }
        if request.get("batch"):
            # Chain link covers the record without the link itself.
            record["batch"] = build_link(request["batch"], payload_hash(record))

        signature = signer.sign_payload(record, cfg.issuer_id)
        record_hash = signature["payload_hash"]

        anchor_receipt = anchor.anchor(record_hash, {"certificate_number": certificate_number})
        self._check_anchor(anchor_receipt, record_hash)

        out_dir = cfg.output_dir / certificate_number
        render_data = self._render_data(record, signature, anchor_receipt)
        artifacts = self.renderer.render(render_data, out_dir, seed=record_hash)

        signed_record = {"record": record, "signature": signature}
        (out_dir / "record.json").write_text(json.dumps(signed_record, indent=2, sort_keys=True), encoding="utf-8")
        if encrypted_package:
            (out_dir / "private_evidence.enc.json").write_text(json.dumps(encrypted_package, indent=2), encoding="utf-8")

        manifest_body = {
            "schema_version": MANIFEST_SCHEMA,
            "mode": mode.value,
            "certificate_number": certificate_number,
            "record_hash": record_hash,
            "artifacts": {
                kind: {"file": path.name, "sha256": sha256_file(path), "bytes": path.stat().st_size}
                for kind, path in sorted(artifacts.items())
            },
            "anchor_at_issuance": anchor_receipt,
        }
        manifest_signature = signer.sign_payload(manifest_body, cfg.issuer_id)
        manifest = {"manifest": manifest_body, "signature": manifest_signature}

        if registry_submit:
            registration = self.registry.register(
                {
                    "certificate_number": certificate_number,
                    "record_hash": record_hash,
                    "manifest_hash": manifest_signature["payload_hash"],
                    "verifying_key": signer.public_hex,
                    "issuer_id": cfg.issuer_id,
                    "certificate_class": cert_class.code,
                    "layer_count": layer_count,
                    "time_evidence": time_evidence,
                    "anchor": anchor_receipt,
                }
            )
            self._check_registration(registration, manifest_signature["payload_hash"])
        else:
            registration = {"status": "not_registered", "reason": "Demonstrations are never registered."}

        (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
        (out_dir / "registration.json").write_text(json.dumps(registration, indent=2, sort_keys=True), encoding="utf-8")

        vault_event = None
        if not demo:
            self.vault.store_document(certificate_number, "record.json", signed_record)
            self.vault.store_document(certificate_number, "manifest.json", manifest)
            if encrypted_package:
                self.vault.store_document(certificate_number, "private_evidence.enc.json", encrypted_package)
            vault_event = self.vault.record_event(
                {
                    "event_type": "certificate_issued",
                    "certificate_number": certificate_number,
                    "record_hash": record_hash,
                    "manifest_hash": manifest_signature["payload_hash"],
                    "anchor_status": anchor_receipt["status"],
                    "registry_status": registration["status"],
                    "utc": time_evidence["utc_iso"],
                }
            )

        return {
            "mode": mode.value,
            "certificate_number": certificate_number,
            "output_dir": str(out_dir),
            "artifacts": {k: str(v) for k, v in artifacts.items()},
            "record_hash": record_hash,
            "manifest_hash": manifest_signature["payload_hash"],
            "verifying_key": signer.public_hex,
            "key_fingerprint": signer.fingerprint,
            "anchor": anchor_receipt,
            "registration": registration,
            "vault_event": vault_event,
        }

    # ----------------------------------------------------------------- render

    def _render_data(self, record: Dict[str, Any], signature: Dict[str, Any], anchor: Dict[str, Any]) -> Dict[str, Any]:
        """Everything the renderer draws, derived only from the signed record."""
        values = {
            **record["subject"],
            "certificate_number": record["certificate_number"],
            "certificate_class_name": record["certificate_class_name"],
            "certificate_class": record["certificate_class"],
            "issue_date_utc": record["time_evidence"]["utc_iso"][:19].replace("T", " ") + " UTC",
            "sig_id": signature["sig_id"],
        }
        fields = []
        for spec in self.config.certificate_profile.fields:
            value = values.get(spec.key)
            if value in (None, ""):
                if spec.optional:
                    continue
                value = "N/A"
            value = str(value)
            if spec.max_chars and len(value) > spec.max_chars:
                value = value[: spec.max_chars - 3] + "..."
            label = spec.label.replace("{certificate_number_label}", self.config.brand.certificate_number_label)
            fields.append((label, value))

        if record["mode"] == "demonstration":
            status = "DEMONSTRATION — NOT ISSUED"
        elif anchor["status"] == "confirmed":
            status = "SIGNED — ANCHORED"
        else:
            status = "SIGNED — ANCHOR PENDING"

        return {
            "certificate_number": record["certificate_number"],
            "asset_title": record["asset_title"],
            "frame_id": record["frame_id"],
            "layer_count": record["layer_count"],
            "watermark_variant": record["watermark_variant"],
            "nft_backed": record["nft_backed"],
            "export_images": record["export_images"],
            "palette_key": record["palette_key"],
            "demonstration": record["mode"] == "demonstration",
            "display_fields": fields,
            "officer": record["officer"],
            "issue_date": record["time_evidence"]["utc_iso"][:10],
            "time_evidence": record["time_evidence"],
            "verification_url": record["verification_url"],
            "verification_status": status,
            "record_hash": signature["payload_hash"],
            "record_signature": signature["ed25519_signature"],
        }

    # ---------------------------------------------------------- provider checks

    @staticmethod
    def _check_anchor(receipt: Dict[str, Any], digest: str) -> None:
        status = receipt.get("status")
        if status not in {"confirmed", "submitted", "not_anchored", "failed"}:
            raise ProviderError(f"Anchor provider returned unknown status '{status}'.")
        if status == "confirmed":
            problem = require_fields(receipt, ("chain", "transaction_id", "block", "digest"), "Confirmed anchor")
            if problem:
                raise ProviderError(problem)
            if receipt["digest"] != digest:
                raise ProviderError("Anchor receipt is bound to a different digest.")

    @staticmethod
    def _check_registration(result: Dict[str, Any], manifest_hash: str) -> None:
        status = result.get("status")
        if status not in {"registered", "pending", "not_registered", "failed"}:
            raise ProviderError(f"Registry provider returned unknown status '{status}'.")
        if status == "registered":
            problem = require_fields(result, ("registry_record_id", "readback_digest"), "Registration")
            if problem:
                raise ProviderError(problem)
            if result["readback_digest"] != manifest_hash:
                raise ProviderError("Registry readback does not match the submitted manifest.")

    # ----------------------------------------------------------------- verify

    def verify(self, certificate_dir: str | Path, trusted_keys: Optional[List[str]] = None, rerender: bool = True) -> Dict[str, Any]:
        """Verify a certificate folder: signatures, artifact hashes and deterministic re-render."""
        folder = Path(certificate_dir)
        checks: Dict[str, Any] = {}
        signed_record = json.loads((folder / "record.json").read_text(encoding="utf-8"))
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        record, rsig = signed_record["record"], signed_record["signature"]
        body, msig = manifest["manifest"], manifest["signature"]

        checks["record_hash"] = payload_hash(record) == rsig["payload_hash"] == body["record_hash"]
        checks["record_signature"] = verify_payload(record, rsig["ed25519_signature"], rsig["verifying_key"])
        checks["manifest_signature"] = verify_payload(body, msig["ed25519_signature"], msig["verifying_key"])
        checks["same_signing_key"] = rsig["verifying_key"] == msig["verifying_key"]
        checks["trusted_key"] = None if trusted_keys is None else rsig["verifying_key"] in trusted_keys

        artifact_results = {}
        for kind, info in body["artifacts"].items():
            path = folder / info["file"]
            artifact_results[kind] = path.is_file() and sha256_file(path) == info["sha256"]
        checks["artifacts"] = artifact_results

        if rerender:
            with tempfile.TemporaryDirectory() as tmp:
                data = self._render_data(record, rsig, body["anchor_at_issuance"])
                fresh = self.renderer.render(data, Path(tmp), seed=rsig["payload_hash"])
                checks["deterministic_rerender"] = {
                    kind: sha256_file(path) == body["artifacts"].get(kind, {}).get("sha256")
                    for kind, path in fresh.items()
                }

        flat = [checks["record_hash"], checks["record_signature"], checks["manifest_signature"], checks["same_signing_key"]]
        flat += list(artifact_results.values())
        if checks["trusted_key"] is not None:
            flat.append(checks["trusted_key"])
        if rerender:
            flat += list(checks["deterministic_rerender"].values())
        return {
            "certificate_number": record["certificate_number"],
            "mode": record["mode"],
            "valid": all(flat),
            "checks": checks,
            "anchor_at_issuance": body["anchor_at_issuance"]["status"],
            "note": "Integrity verified locally. Current ownership, revocation and registry status need a registry lookup.",
        }
