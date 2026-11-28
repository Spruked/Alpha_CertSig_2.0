"""File vault: hash-chained, append-only audit log plus per-certificate documents.

The audit chain fails closed. A malformed or broken entry stops all writes
instead of being treated as "no previous hash" (the defect the master
framework flagged in the earlier shared audit code).
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Dict, List

from ..errors import VaultIntegrityError
from ..versions import VAULT_EVENT_SCHEMA

GENESIS = "0" * 64


def _event_hash(body: Dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class FileVaultProvider:
    provider_id = "file-vault"

    def __init__(self, root: Path):
        self.root = Path(root)
        self.audit_path = self.root / "audit" / "events.jsonl"
        self.records_dir = self.root / "records"
        self.audit_path.parent.mkdir(parents=True, exist_ok=True)
        self.records_dir.mkdir(parents=True, exist_ok=True)

    def read_chain(self) -> List[Dict[str, Any]]:
        if not self.audit_path.exists():
            return []
        events = []
        previous = GENESIS
        with open(self.audit_path, "r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    raise VaultIntegrityError(f"Blank line {line_number} in vault audit log.")
                try:
                    event = json.loads(line)
                except json.JSONDecodeError as error:
                    raise VaultIntegrityError(f"Malformed vault audit entry at line {line_number}.") from error
                stored_hash = event.get("event_hash")
                body = {k: v for k, v in event.items() if k != "event_hash"}
                if event.get("previous_hash") != previous:
                    raise VaultIntegrityError(f"Vault chain break at line {line_number}.")
                if _event_hash(body) != stored_hash:
                    raise VaultIntegrityError(f"Vault entry {line_number} does not match its hash.")
                previous = stored_hash
                events.append(event)
        return events

    def record_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        with open(self.audit_path, "a+", encoding="utf-8") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            try:
                chain = self.read_chain()
                previous = chain[-1]["event_hash"] if chain else GENESIS
                body = {
                    "schema_version": VAULT_EVENT_SCHEMA,
                    "sequence": len(chain) + 1,
                    "previous_hash": previous,
                    **event,
                }
                body["event_hash"] = _event_hash(body)
                handle.write(json.dumps(body, sort_keys=True) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)
        return {"event_id": body["sequence"], "event_hash": body["event_hash"], "previous_hash": previous}

    def store_document(self, certificate_number: str, name: str, payload: Dict[str, Any]) -> str:
        folder = self.records_dir / certificate_number
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / name
        temporary = target.with_suffix(target.suffix + ".tmp")
        temporary.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        os.replace(temporary, target)
        return str(target)
