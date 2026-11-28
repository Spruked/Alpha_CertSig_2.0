"""Provider interfaces. Each product plugs in its own implementations.

Rules every provider follows:
- Never report a confirmation it did not obtain. An unavailable service
  returns a pending/not-done status with a reason, never a fabricated receipt.
- Return plain JSON-serializable dicts so results go straight into records.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Protocol, runtime_checkable


@runtime_checkable
class TimestampProvider(Protocol):
    provider_id: str

    def now(self) -> Dict[str, Any]:
        """Return a time-evidence envelope.

        Required keys: source, clock_id, utc_iso, time_ns, display_label,
        display_value, display_ns_label, provenance, uncertainty_ns (may be None).
        """


@runtime_checkable
class AnchorProvider(Protocol):
    provider_id: str
    demonstration_only: bool

    def anchor(self, digest_hex: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Anchor a digest. status: confirmed | submitted | not_anchored | failed.

        A 'confirmed' result must include chain, transaction_id, block and the
        digest it bound. Axiom rejects confirmations missing those fields.
        """


@runtime_checkable
class RegistryProvider(Protocol):
    provider_id: str
    demonstration_only: bool

    def verification_url(self, certificate_number: str) -> str:
        ...

    def register(self, envelope: Dict[str, Any]) -> Dict[str, Any]:
        """status: registered | pending | not_registered | failed.

        'registered' must include registry_record_id and readback_digest
        matching the submitted manifest digest.
        """


@runtime_checkable
class VaultProvider(Protocol):
    provider_id: str

    def record_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Append an audit event; return {event_id, event_hash, previous_hash}."""

    def store_document(self, certificate_number: str, name: str, payload: Dict[str, Any]) -> str:
        """Store a JSON document for a certificate; return its location."""


@runtime_checkable
class GovernanceProvider(Protocol):
    provider_id: str

    def authorize(self, action: str, request: Dict[str, Any], mode: str) -> Dict[str, Any]:
        """Return an authorization record or raise AuthorizationError."""


@runtime_checkable
class KeyAuthority(Protocol):
    provider_id: str
    demonstration_only: bool

    def signer(self):
        """Return an axiom.crypto.Signer."""

    def content_cipher(self):
        """Return an axiom.crypto.ChaChaVault, or raise KeyAuthorityError."""


def require_fields(result: Dict[str, Any], fields: tuple, what: str) -> Optional[str]:
    missing = [f for f in fields if not result.get(f)]
    return f"{what} result is missing {', '.join(missing)}" if missing else None
