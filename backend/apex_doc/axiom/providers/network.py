"""Anchor and registry providers shipped with Axiom.

Only offline providers ship today. They make offline operation possible and
report honestly that nothing was anchored or registered, so the record can
be anchored and registered later. Real blockchain and CertSig providers plug
in through the same interfaces (see providers/base.py). The v1 anchoring
code is preserved under legacy/ until its live behaviour is established.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict
from urllib.parse import quote

from ..errors import ConfigurationError


class OfflineAnchorProvider:
    provider_id = "offline-anchor"
    demonstration_only = False

    def anchor(self, digest_hex: str, context: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "provider": self.provider_id,
            "status": "not_anchored",
            "digest": digest_hex,
            "reason": "No blockchain anchor provider is configured. The record can be anchored later.",
        }


class OfflineRegistryProvider:
    provider_id = "offline-registry"
    demonstration_only = False

    def __init__(self, verify_base_url: str):
        if not verify_base_url:
            raise ConfigurationError("The registry provider needs 'verify_base_url'.")
        self.verify_base_url = verify_base_url.rstrip("/")

    def verification_url(self, certificate_number: str) -> str:
        return f"{self.verify_base_url}/{quote(str(certificate_number), safe='')}"

    def register(self, envelope: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "provider": self.provider_id,
            "status": "not_registered",
            "reason": "No registry connection is configured. Submit the registration envelope when online.",
        }


def build_anchor_provider(settings: Dict[str, Any], base_dir: Path):
    kind = (settings or {}).get("type", "offline")
    if kind == "offline":
        return OfflineAnchorProvider()
    raise ConfigurationError(
        f"Anchor provider '{kind}' is not installed. Plug in an implementation of AnchorProvider."
    )


def build_registry_provider(settings: Dict[str, Any], base_dir: Path):
    kind = (settings or {}).get("type", "offline")
    if kind == "offline":
        return OfflineRegistryProvider((settings or {}).get("verify_base_url", ""))
    raise ConfigurationError(
        f"Registry provider '{kind}' is not installed. Plug in an implementation of RegistryProvider."
    )
