"""Signing and verifying the QuillVille catalogue, and keeping the last good one.

The catalogue carries an Ed25519 signature made with the same key as the update
feed (``quillville-hub.md`` section 4.1). The public half ships in
``quill/core/feed-pub.key`` and is read through
:func:`quill.core.updates._feed_public_key_b64`, the one reader every feed
check uses; the private half is ``QUILL_FEED_SIGNING_KEY``, held by the
publisher only.

**What is signed** is the canonical JSON of the whole catalogue *without* its
``signature_ed25519`` field: keys sorted, no spaces, ASCII only
(:func:`canonical_bytes`). The publisher and this verifier call the same
function, so the two cannot drift.

**Refused, never waved through:** no signature, a signature that does not
verify, PyNaCl missing, no bundled key, malformed JSON. A catalogue that cannot
be checked is treated as forged (section 4.3 step 2).

**The cache** is the last *verified* catalogue, as published (signature and
all), in the data folder, written with :func:`quill.core.storage.write_json_atomic`.
It is verified again when it is loaded: a file anyone can edit is not trusted
because it was trusted once.

wx-free and strict-typed.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.quillville.catalog import CatalogueError, RemoteCatalogue, parse_remote_catalogue

__all__ = [
    "CACHE_FILE",
    "SIGNATURE_FIELD",
    "CatalogueSignatureError",
    "cache_path",
    "canonical_bytes",
    "load_cached_catalogue",
    "save_cached_catalogue",
    "sign_catalogue",
    "verify_catalogue",
    "verify_catalogue_text",
]

SIGNATURE_FIELD = "signature_ed25519"
CACHE_FILE = "quillville-catalog-cache.json"

#: Returns the base64 public key, "" when none is bundled. Injectable for tests.
PublicKeySource = Callable[[], str]


class CatalogueSignatureError(CodedError):
    """The catalogue is unsigned, or its signature does not verify."""

    code = "QUILL-QUILLVILLE-CATALOG-SIGNATURE"


def _default_public_key() -> str:
    from quill.core.updates import _feed_public_key_b64

    return _feed_public_key_b64()


def canonical_bytes(payload: Mapping[str, Any]) -> bytes:
    """The exact bytes that are signed: the catalogue without its signature."""
    body = {key: value for key, value in payload.items() if key != SIGNATURE_FIELD}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode(
        "ascii"
    )


def sign_catalogue(payload: Mapping[str, Any], signing_key_b64: str) -> str:
    """The base64 Ed25519 signature of *payload* (publisher side).

    *signing_key_b64* is the base64 32-byte seed, ``QUILL_FEED_SIGNING_KEY``.
    """
    from nacl import signing as nacl_signing

    key = nacl_signing.SigningKey(base64.b64decode(signing_key_b64.strip()))
    return base64.b64encode(key.sign(canonical_bytes(payload)).signature).decode("ascii")


def verify_catalogue(
    payload: Mapping[str, Any], *, public_key: PublicKeySource | None = None
) -> bool:
    """True only when *payload* carries a signature that verifies against the key."""
    signature = payload.get(SIGNATURE_FIELD)
    if not isinstance(signature, str) or not signature.strip():
        return False
    try:
        from nacl import signing as nacl_signing
    except Exception:  # noqa: BLE001 - PyNaCl missing: cannot verify, never accept
        return False
    try:
        key_b64 = (public_key or _default_public_key)()
        if not key_b64:
            return False
        verify_key = nacl_signing.VerifyKey(base64.b64decode(key_b64))
        verify_key.verify(canonical_bytes(payload), base64.b64decode(signature.strip()))
        return True
    except Exception:  # noqa: BLE001 - bad signature, base64 or key: invalid, never accept
        return False


def verify_catalogue_text(
    text: str | bytes, *, public_key: PublicKeySource | None = None
) -> tuple[RemoteCatalogue, dict[str, Any]]:
    """Parse, verify and validate a published catalogue.

    Returns the validated catalogue and the raw payload (for the cache).
    Raises :class:`CatalogueSignatureError` when it is unsigned or forged and
    :class:`CatalogueError` when it is malformed or of an unknown schema --
    the order matters: nothing in an unverified file is looked at beyond
    parsing it.
    """
    try:
        raw = json.loads(text)
    except (ValueError, UnicodeDecodeError) as exc:
        raise CatalogueError(f"the app list is not valid JSON: {exc}") from exc
    if not isinstance(raw, dict):
        raise CatalogueError("the app list is not a JSON object.")
    if not verify_catalogue(raw, public_key=public_key):
        raise CatalogueSignatureError("the app list is not signed by the QUILL family's key.")
    return parse_remote_catalogue(raw), raw


def cache_path(data_dir: Path) -> Path:
    """Where the last verified catalogue is kept."""
    return data_dir / CACHE_FILE


def save_cached_catalogue(data_dir: Path, payload: Mapping[str, Any]) -> bool:
    """Keep *payload* (already verified) as the last good catalogue. Never raises."""
    from quill.core.storage import write_json_atomic

    try:
        write_json_atomic(cache_path(data_dir), dict(payload))
    except (OSError, TypeError, ValueError):
        return False
    return True


def load_cached_catalogue(
    data_dir: Path, *, public_key: PublicKeySource | None = None
) -> RemoteCatalogue | None:
    """The cached catalogue, verified again, or None (missing, edited or stale schema)."""
    try:
        text = cache_path(data_dir).read_text(encoding="utf-8")
    except OSError:
        return None
    try:
        remote, _raw = verify_catalogue_text(text, public_key=public_key)
    except (CatalogueError, CatalogueSignatureError):
        return None
    return remote
