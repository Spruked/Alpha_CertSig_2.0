"""Governance and key authority providers.

RequireAuthorizationGovernance is the default stand-in for GOAT/APEX: an
authoritative issuance must carry an explicit authorization record. A
GOAT/APEX adapter replaces it by implementing GovernanceProvider.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ..crypto import ChaChaVault, Signer, load_signing_key
from ..errors import AuthorizationError, ConfigurationError, KeyAuthorityError


class RequireAuthorizationGovernance:
    provider_id = "require-authorization"

    def authorize(self, action: str, request: Dict[str, Any], mode: str) -> Dict[str, Any]:
        if mode == "demonstration":
            return {"provider": self.provider_id, "action": action, "authority": "demonstration", "approved": True}
        auth = request.get("authorization") or {}
        missing = [k for k in ("approved_by", "approved_at", "scope") if not auth.get(k)]
        if missing:
            raise AuthorizationError(
                f"Authoritative {action} requires an authorization record with {', '.join(missing)}."
            )
        if auth["scope"] != action:
            raise AuthorizationError(f"Authorization scope '{auth['scope']}' does not cover '{action}'.")
        return {
            "provider": self.provider_id,
            "action": action,
            "authority": "explicit-authorization",
            "approved": True,
            "approved_by": auth["approved_by"],
            "approved_at": auth["approved_at"],
            "scope": auth["scope"],
        }


class FileKeyAuthority:
    """Keys held in files the operator controls. Missing keys stop issuance."""

    provider_id = "file-keys"
    demonstration_only = False

    def __init__(self, signing_key_path: Optional[Path], content_key_path: Optional[Path]):
        self.signing_key_path = signing_key_path
        self.content_key_path = content_key_path
        self._signer: Optional[Signer] = None

    def signer(self) -> Signer:
        if self._signer is None:
            self._signer = Signer(load_signing_key(self.signing_key_path))
        return self._signer

    def content_cipher(self) -> ChaChaVault:
        return ChaChaVault.from_file(self.content_key_path)


class DemonstrationKeyAuthority:
    """Throwaway in-memory keys. Certificates signed with them are demonstrations only."""

    provider_id = "demonstration-keys"
    demonstration_only = True

    def __init__(self):
        self._signer = Signer(Ed25519PrivateKey.generate())
        from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305

        self._cipher = ChaChaVault(ChaCha20Poly1305.generate_key())

    def signer(self) -> Signer:
        return self._signer

    def content_cipher(self) -> ChaChaVault:
        return self._cipher


def build_governance_provider(settings: Dict[str, Any], base_dir: Path):
    kind = (settings or {}).get("type", "require_authorization")
    if kind == "require_authorization":
        return RequireAuthorizationGovernance()
    raise ConfigurationError(
        f"Governance provider '{kind}' is not installed. Plug in a GovernanceProvider (GOAT/APEX adapter)."
    )
