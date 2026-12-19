"""End-to-end encryption for QuillSync (PRD 45.3).

The canonical crypto home for the QuillSync framework. A vault key is derived
from the user's passphrase and never leaves the device. Per-object data-
encryption keys (DEKs) are wrapped by the vault key, so any transport or server
stores only wrapped keys and ciphertext.

Uses ``cryptography`` AES-GCM for AEAD and scrypt for the passphrase KDF.
PRD 45.3 names Argon2id as the preferred KDF; scrypt is the available, audited
fallback used here. Both are tunable cost parameters. Nothing here touches the
network or any application model -- this module is record-agnostic.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
from dataclasses import dataclass

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# scrypt cost for a NEW vault: OWASP's minimum for scrypt (N=2**17, r=8, p=1).
# The only secret is a user-chosen phrase protecting data that sits in a
# third-party cloud folder, so offline guessing cost is the whole defence
# (review #2318). Existing vaults keep deriving with the cost stored beside
# their salt; tests may lower ``_SCRYPT_N`` for speed.
DEFAULT_SCRYPT_N = 2**17
_SCRYPT_N = DEFAULT_SCRYPT_N
#: The cost every key was derived with before #2318. A vault record that does
#: not store its own cost (Beacon's config, its pairing codes, any envelope
#: missing ``n``) was made with this, and must keep deriving with it.
LEGACY_SCRYPT_N = 2**15
_SCRYPT_R = 8
_SCRYPT_P = 1
_KEY_LEN = 32  # 256-bit AES key
_NONCE_LEN = 12


@dataclass
class VaultKey:
    """A derived vault key with the salt used to derive it."""

    key: bytes
    salt: bytes
    #: The scrypt cost this key was derived with; stored beside the salt so a
    #: later build that raises the default still derives the same key.
    n: int = _SCRYPT_N
    r: int = _SCRYPT_R
    p: int = _SCRYPT_P

    def to_envelope(self) -> dict:
        """Serialize the derivation parameters (NOT the key) for storage.

        Only the salt and KDF params are stored; the key itself is reproducible
        from the passphrase + salt and is never persisted.
        """
        return {
            "kdf": "scrypt",
            "salt": _b64(self.salt),
            "n": self.n,
            "r": self.r,
            "p": self.p,
        }


#: scrypt's working memory is 128 * n * r bytes; a stored cost past this is refused.
SCRYPT_MAXMEM = 256 * 1024 * 1024


def usable_cost(n: object, r: object = _SCRYPT_R, p: object = _SCRYPT_P) -> bool:
    """True for an scrypt cost this build will run; a stored cost is untrusted."""
    if not (isinstance(n, int) and isinstance(r, int) and isinstance(p, int)):
        return False
    if any(isinstance(v, bool) for v in (n, r, p)):
        return False
    return (
        n >= 2
        and n & (n - 1) == 0
        and n <= 2**20
        and 1 <= r <= 32
        and 1 <= p <= 16
        and 128 * n * r < SCRYPT_MAXMEM
    )


def derive_vault_key(
    passphrase: str,
    *,
    salt: bytes | None = None,
    n: int | None = None,
    r: int | None = None,
    p: int | None = None,
) -> VaultKey:
    """Derive a 256-bit vault key from a passphrase via scrypt.

    *n*, *r* and *p* default to this build's cost; pass the ones stored with
    an existing vault to derive the key it was made with (#2316).
    """
    salt = salt if salt is not None else os.urandom(16)
    n = _SCRYPT_N if n is None else n
    r = _SCRYPT_R if r is None else r
    p = _SCRYPT_P if p is None else p
    key = hashlib.scrypt(
        passphrase.encode("utf-8"),
        salt=salt,
        n=n,
        r=r,
        p=p,
        dklen=_KEY_LEN,
        maxmem=SCRYPT_MAXMEM,
    )
    return VaultKey(key=key, salt=salt, n=n, r=r, p=p)


def new_dek() -> bytes:
    """A fresh per-object data-encryption key."""
    return AESGCM.generate_key(bit_length=256)


def wrap_dek(vault: VaultKey, dek: bytes) -> bytes:
    """Wrap a DEK with the vault key (AES-GCM). Returns nonce + ciphertext."""
    nonce = os.urandom(_NONCE_LEN)
    ct = AESGCM(vault.key).encrypt(nonce, dek, associated_data=b"quillsync:dek")
    return nonce + ct


def unwrap_dek(vault: VaultKey, wrapped: bytes) -> bytes:
    """Unwrap a DEK. Raises on tamper or wrong passphrase."""
    nonce, ct = wrapped[:_NONCE_LEN], wrapped[_NONCE_LEN:]
    return AESGCM(vault.key).decrypt(nonce, ct, associated_data=b"quillsync:dek")


def encrypt_object(dek: bytes, plaintext: bytes, aad: bytes = b"") -> bytes:
    """Encrypt an object's plaintext with its DEK. Returns nonce + ciphertext."""
    nonce = os.urandom(_NONCE_LEN)
    ct = AESGCM(dek).encrypt(nonce, plaintext, aad)
    return nonce + ct


def decrypt_object(dek: bytes, blob: bytes, aad: bytes = b"") -> bytes:
    nonce, ct = blob[:_NONCE_LEN], blob[_NONCE_LEN:]
    return AESGCM(dek).decrypt(nonce, ct, aad)


def object_hash(blob: bytes) -> str:
    """Content-addressed id for an encrypted blob (dedup + manifest)."""
    return hashlib.sha256(blob).hexdigest()


def _b64(b: bytes) -> str:
    return base64.b64encode(b).decode("ascii")


def _unb64(s: str) -> bytes:
    return base64.b64decode(s.encode("ascii"))


def encrypt_json(dek: bytes, obj: dict, aad: bytes = b"") -> bytes:
    return encrypt_object(dek, json.dumps(obj, ensure_ascii=False).encode("utf-8"), aad)


def decrypt_json(dek: bytes, blob: bytes, aad: bytes = b"") -> dict:
    # json.loads is Any; the payload is always an object here (encrypt_json is
    # the only writer), and core is strict-typed, so say so rather than
    # letting Any leak out of the sync boundary.
    decoded: dict = json.loads(decrypt_object(dek, blob, aad).decode("utf-8"))
    return decoded


# -- authenticated format (review #4392) --------------------------------------

#: The manifest-entry format whose object blob is bound to its entity. Format 1
#: (no ``fmt`` field) encrypted every object with empty associated data, so a
#: blob decrypted the same whichever entity's entry named it.
OBJECT_FORMAT = 2


def object_aad(entity_type: str, entity_id: str, fmt: int) -> bytes:
    """The associated data an object of manifest format *fmt* is sealed with.

    Format 1 is empty, exactly as old files were written, so they still open;
    format 2 names the entity, so a blob cannot stand in for another's.
    """
    if fmt < OBJECT_FORMAT:
        return b""
    return b"\x00".join((
        b"quillsync:object:v2",
        entity_type.encode("utf-8"),
        entity_id.encode("utf-8"),
    ))


def _manifest_mac_key(vault: VaultKey) -> bytes:
    # A separate key for the MAC, derived from the vault key: the vault key
    # itself only ever wraps DEKs.
    return hmac.new(vault.key, b"quillsync:manifest-mac:v1", hashlib.sha256).digest()


def manifest_mac(vault: VaultKey, payload: bytes) -> str:
    """``v1:`` + base64 HMAC-SHA256 of a commit's canonical bytes."""
    tag = hmac.new(_manifest_mac_key(vault), payload, hashlib.sha256).digest()
    return "v1:" + _b64(tag)


def verify_manifest_mac(vault: VaultKey, payload: bytes, mac: str) -> bool:
    """True when *mac* is this vault's MAC of *payload* (constant-time)."""
    if not mac.startswith("v1:"):
        return False
    return hmac.compare_digest(manifest_mac(vault, payload), mac)
