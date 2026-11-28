"""Batch chain linking, preserved from Axiom v1 (apex_protocol/batch_conductor.py).

Each certificate in a batch links to the previous one:
    chain_link = SHA-256(previous_hash + record_hash + ordinal)
The first link uses "GENESIS-" + the first 16 hex characters of the batch
anchor hash, exactly as in v1. Verifying the chain needs only the records.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List, Optional


def batch_anchor_hash(batch_id: str, total_documents: int, organization_id: str, metadata: Dict[str, Any]) -> str:
    anchor_data = {
        "batch_id": batch_id,
        "total_documents": total_documents,
        "organization_id": organization_id,
        "metadata": metadata,
    }
    return hashlib.sha256(json.dumps(anchor_data, sort_keys=True).encode()).hexdigest()


def genesis_hash(anchor_hash: str) -> str:
    return "GENESIS-" + anchor_hash[:16]


def chain_link(previous_hash: str, record_hash: str, ordinal: int) -> str:
    return hashlib.sha256(f"{previous_hash}{record_hash}{ordinal}".encode()).hexdigest()


def build_link(batch: Dict[str, Any], record_hash: str) -> Dict[str, Any]:
    """Compute the chain entry for one certificate.

    batch keys: batch_id, ordinal, total, anchor_hash, previous_record_hash (None for ordinal 1).
    """
    ordinal = int(batch["ordinal"])
    total = int(batch["total"])
    if ordinal < 1 or ordinal > total:
        raise ValueError(f"Ordinal {ordinal} out of range for a batch of {total}.")
    if ordinal == 1:
        previous = genesis_hash(batch["anchor_hash"])
    else:
        previous = batch.get("previous_record_hash")
        if not previous:
            raise ValueError("previous_record_hash is required after the first certificate in a batch.")
    return {
        "batch_id": batch["batch_id"],
        "ordinal": ordinal,
        "total": total,
        "anchor_hash": batch["anchor_hash"],
        "previous_hash": previous,
        "chain_link": chain_link(previous, record_hash, ordinal),
    }


def verify_chain(entries: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Verify ordered chain entries: [{record_hash, link: build_link(...)}]."""
    breaches = []
    expected_previous: Optional[str] = None
    for index, entry in enumerate(entries):
        link = entry["link"]
        if index == 0:
            expected_previous = genesis_hash(link["anchor_hash"])
        if link["previous_hash"] != expected_previous:
            breaches.append({"ordinal": link["ordinal"], "issue": "previous hash does not match"})
        if chain_link(link["previous_hash"], entry["record_hash"], link["ordinal"]) != link["chain_link"]:
            breaches.append({"ordinal": link["ordinal"], "issue": "chain link does not recompute"})
        expected_previous = entry["record_hash"]
    return {"valid": not breaches, "breaches": breaches, "checked": len(entries)}
