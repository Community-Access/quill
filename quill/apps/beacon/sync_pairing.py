"""Beacon's vault pairing code: the salt, and the scrypt cost when it matters.

A pairing code is how a second device learns how to derive the same vault key:
the salt, plus the scrypt cost when the vault was not made with the legacy
cost (review #2318). A code without the cost is a pre-#2318 code, the salt
alone, and still imports as the legacy cost. The passphrase never travels.
"""

from __future__ import annotations

from typing import Any

from quill.apps.beacon import sync_crypto as crypto

#: Separates the salt from its scrypt cost. Not a base64 character.
COST_MARK = "#n"


def stored_kdf_n(value: Any) -> int:
    """A stored scrypt cost, or 0 (the legacy cost) when absent or unusable."""
    return value if crypto.usable_cost(value) else 0


def make_code(salt_b64: str, kdf_n: int) -> str:
    """The code to share; the bare salt for a legacy vault, as older builds read."""
    if kdf_n and kdf_n != crypto.LEGACY_SCRYPT_N:
        return f"{salt_b64}{COST_MARK}{kdf_n}"
    return salt_b64


def parse_code(code: str) -> tuple[str, int] | None:
    """``(salt_b64, kdf_n)`` from a pasted code, or None when it is not one."""
    salt_b64, _mark, cost = code.partition(COST_MARK)
    kdf_n = 0
    if cost:
        try:
            kdf_n = int(cost)
        except ValueError:
            return None
        if not crypto.usable_cost(kdf_n):
            return None
    try:
        crypto._unb64(salt_b64)  # validate it decodes
    except Exception:
        return None
    return salt_b64, kdf_n
