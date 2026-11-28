"""Certificate number allocation (from forge v2.0 certificate_forge.py).

Format: PREFIX-XXXX-XXXX-XX-XXXXX-C. The check character is computed from
the 15-character body so a registry can reject mistyped numbers. The prefix
is brand configuration ("TM" for True Mark).
"""

from __future__ import annotations

import re
import uuid

ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def check_character(body: str) -> str:
    return ALPHABET[sum(ALPHABET.index(ch) for ch in body) % len(ALPHABET)]


def allocate_certificate_number(prefix: str) -> str:
    body = uuid.uuid4().hex[:15].upper()
    return f"{prefix}-{body[:4]}-{body[4:8]}-{body[8:10]}-{body[10:15]}-{check_character(body)}"


_PATTERN = re.compile(r"^([A-Z0-9]{1,8})-([0-9A-F]{4})-([0-9A-F]{4})-([0-9A-F]{2})-([0-9A-F]{5})-([0-9A-Z])$")


def is_valid_certificate_number(value: str) -> bool:
    match = _PATTERN.match(value or "")
    if not match:
        return False
    body = "".join(match.group(i) for i in range(2, 6))
    return check_character(body) == match.group(6)
