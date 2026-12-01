"""Identifiers. Claims and runs get time-ordered IDs (`c-…`, `r-…`); evidence gets an ID derived from its content
(`e-` plus the first 16 hex digits of its SHA-256), so the same bytes always have the same ID."""
from __future__ import annotations

import secrets
import time

ALPHABET = "0123456789abcdefghjkmnpqrstvwxyz"          # Crockford base32, lower case: no i, l, o, u


def _base32(number: int, width: int) -> str:
    chars = []
    for _ in range(width):
        number, digit = divmod(number, 32)
        chars.append(ALPHABET[digit])
    return "".join(reversed(chars))


def new(prefix: str) -> str:
    """`prefix-` then 9 characters of milliseconds and 8 random characters: sortable by creation time."""
    return f"{prefix}-{_base32(time.time_ns() // 1_000_000, 9)}{_base32(secrets.randbits(40), 8)}"


def evidence(sha256_hex: str) -> str:
    return "e-" + sha256_hex[:16]
