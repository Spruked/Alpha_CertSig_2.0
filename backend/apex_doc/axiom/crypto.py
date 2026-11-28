"""Cryptographic services: Ed25519 signing and ChaCha20-Poly1305 encryption.

The signing scheme is preserved from forge v2.0 (crypto_anchor.py) so earlier
certificates stay verifiable: canonical JSON -> SHA-256 hex -> Ed25519 over
the hex string. There is no mock signing path. If the cryptography library
or a key is missing, issuance stops.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from .errors import KeyAuthorityError

try:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey,
        Ed25519PublicKey,
    )
    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
except ImportError as error:  # pragma: no cover - environment guard
    raise KeyAuthorityError(
        "The 'cryptography' package is required. Axiom never falls back to mock signatures."
    ) from error


def canonical_json(payload: Dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def payload_hash(payload: Dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def public_key_hex(key: Ed25519PublicKey) -> str:
    return key.public_bytes(
        encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw
    ).hex()


def key_fingerprint(public_hex: str) -> str:
    return hashlib.sha256(bytes.fromhex(public_hex)).hexdigest()[:16].upper()


class Signer:
    """Ed25519 signer around one private key."""

    def __init__(self, private_key: Ed25519PrivateKey):
        self._key = private_key
        self.public_hex = public_key_hex(private_key.public_key())
        self.fingerprint = key_fingerprint(self.public_hex)

    def sign_payload(self, payload: Dict[str, Any], issuer: str) -> Dict[str, Any]:
        digest = payload_hash(payload)
        signature = self._key.sign(digest.encode("ascii")).hex()
        return {
            "payload_hash": digest,
            "ed25519_signature": signature,
            "verifying_key": self.public_hex,
            "key_fingerprint": self.fingerprint,
            "sig_id": hashlib.sha256(f"{digest}:{signature[:32]}".encode()).hexdigest()[:16].upper(),
            "issuer": issuer,
            "signature_algorithm": "Ed25519",
            "hash_algorithm": "SHA-256",
        }


def verify_payload(payload: Dict[str, Any], signature_hex: str, verifying_key_hex: str) -> bool:
    try:
        key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(verifying_key_hex))
        key.verify(bytes.fromhex(signature_hex), payload_hash(payload).encode("ascii"))
        return True
    except (InvalidSignature, ValueError):
        return False


def load_signing_key(path: Path) -> Ed25519PrivateKey:
    """Load an Ed25519 private key from PEM (or a raw 32-byte forge v2.0 key file)."""
    if not path or not Path(path).is_file():
        raise KeyAuthorityError(f"Signing key not found: {path}")
    data = Path(path).read_bytes()
    if len(data) == 32:
        return Ed25519PrivateKey.from_private_bytes(data)
    try:
        key = serialization.load_pem_private_key(data, password=None)
    except Exception as error:
        raise KeyAuthorityError(f"Signing key at {path} could not be loaded: {error}") from error
    if not isinstance(key, Ed25519PrivateKey):
        raise KeyAuthorityError(f"Signing key at {path} is not an Ed25519 key.")
    return key


def write_new_signing_key(path: Path) -> str:
    """Create a new Ed25519 key in PEM form. Refuses to overwrite."""
    path = Path(path)
    if path.exists():
        raise KeyAuthorityError(f"Refusing to overwrite existing key: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    key = Ed25519PrivateKey.generate()
    pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(pem)
    return key_fingerprint(public_key_hex(key.public_key()))


def write_new_content_key(path: Path) -> None:
    path = Path(path)
    if path.exists():
        raise KeyAuthorityError(f"Refusing to overwrite existing key: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(ChaCha20Poly1305.generate_key())


class ChaChaVault:
    """ChaCha20-Poly1305 authenticated encryption (from forge v2.0 crypto_vault.py)."""

    algorithm = "ChaCha20-Poly1305"

    def __init__(self, key: bytes):
        if len(key) != 32:
            raise KeyAuthorityError("ChaCha20-Poly1305 keys must be 32 bytes.")
        self._cipher = ChaCha20Poly1305(key)

    @classmethod
    def from_file(cls, path: Optional[Path]) -> "ChaChaVault":
        if not path or not Path(path).is_file():
            raise KeyAuthorityError(f"Content encryption key not found: {path}")
        return cls(Path(path).read_bytes())

    def encrypt(self, plaintext: bytes, associated_data: bytes) -> Dict[str, str]:
        nonce = os.urandom(12)  # unique per encryption; never reused with a key
        ciphertext = self._cipher.encrypt(nonce, plaintext, associated_data)
        return {
            "algorithm": self.algorithm,
            "nonce": nonce.hex(),
            "ciphertext": ciphertext.hex(),
            "associated_data": associated_data.hex(),
        }

    def decrypt(self, package: Dict[str, str]) -> bytes:
        return self._cipher.decrypt(
            bytes.fromhex(package["nonce"]),
            bytes.fromhex(package["ciphertext"]),
            bytes.fromhex(package["associated_data"]),
        )
