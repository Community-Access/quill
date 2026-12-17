"""Unified API-key store: env var > portable DPAPI file > Credential Manager.

Portable mode is active when ``QUILL_PORTABLE=1`` is set.  In portable mode
all credentials are stored in a DPAPI-encrypted file (``keys.enc`` in the
QUILL data directory) so the entire QUILL installation can live in a single
folder without touching the Windows Credential Manager.

Priority (highest to lowest):
  1. Env-var override  ``QUILL_<CANONICAL>_KEY``
  2. Portable file store (``keys.enc``)  — when ``QUILL_PORTABLE=1``
  3. Windows Credential Manager           — standard installs

Env-var name mapping examples::

    quill-openrouter-api-key  ->  QUILL_OPENROUTER_KEY
    quill-openai-api-key      ->  QUILL_OPENAI_KEY
    quill-ollama-api-key      ->  QUILL_OLLAMA_KEY
    QUILL:assistant:api-key   ->  QUILL_ASSISTANT_KEY

The portable store uses DPAPI so it is protected by the Windows user-account
key.  It is **not** portable across different Windows machines or accounts.
"""

from __future__ import annotations

import logging
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from quill.core.error_codes import CodedError

logger = logging.getLogger(__name__)

_IS_WINDOWS = sys.platform == "win32"
_IS_MACOS = sys.platform == "darwin"
_PORTABLE_STORE_ENTROPY = b"quill-portable-keys-v1"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _cred_to_env_var(cred_name: str) -> str:
    """Map a credential name to its env-var override.

    >>> _cred_to_env_var("quill-openrouter-api-key")
    'QUILL_OPENROUTER_KEY'
    >>> _cred_to_env_var("QUILL:assistant:api-key")
    'QUILL_ASSISTANT_KEY'
    """
    normalized = cred_name.upper().replace(":", "_").replace("-", "_")
    if normalized.startswith("QUILL_"):
        normalized = normalized[6:]
    if normalized.endswith("_API_KEY"):
        normalized = normalized[:-8] + "_KEY"
    return f"QUILL_{normalized}"


def is_portable_mode() -> bool:
    """Return True when secrets belong in the portable ``keys.enc`` store.

    ``QUILL_PORTABLE=1`` (set by the native launcher) still counts, and so does
    a run whose data demonstrably lives in a portable bundle. The environment
    variable alone missed every launch that went straight into the bundle's
    ``pythonw.exe`` -- a hand-made shortcut, a Run-key entry -- and those put
    YouTube, Spotify and GitHub tokens in the host's Credential Manager.
    """
    if os.environ.get("QUILL_PORTABLE") == "1":
        return True
    try:
        from quill.core.paths import portable_bundle_root

        return portable_bundle_root() is not None
    except Exception:  # noqa: BLE001 - an unreadable profile is not portable evidence
        return False


def _keys_enc_path() -> Path:
    try:
        from quill.core.paths import app_data_dir

        return app_data_dir() / "keys.enc"
    except Exception:
        return Path.home() / ".quill" / "keys.enc"


class CredentialStoreError(CodedError, OSError):
    """A secret could not be stored, so the caller must not report it saved.

    An ``OSError`` too, so a caller that already catches ``OSError`` from a
    store write keeps working. ``reason`` is the plain sentence to put after
    "Your key was not saved:" -- it never contains the secret (#2427, #2353).
    """

    code = "QUILL-PLATFORM-CREDSTORE-SAVE-FAILED"
    user_hint = "Nothing else you had stored was changed."

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


#: Windows Credential Manager's limit on one generic credential's blob
#: (CRED_MAX_CREDENTIAL_BLOB_SIZE, 5 * 512 bytes). A longer one is refused.
CREDENTIAL_BLOB_LIMIT = 5 * 512


class _StoreUnreadable(Exception):
    """keys.enc exists but could not be used; *damaged* when its bytes are bad."""

    def __init__(self, message: str, *, damaged: bool) -> None:
        super().__init__(message)
        self.damaged = damaged


def _read_store_strict() -> dict[str, str]:
    """The stored credentials; ``{}`` only when keys.enc does not exist.

    A file that is there but cannot be read (locked by a sync client or a
    virus scan) or cannot be understood raises :class:`_StoreUnreadable`, so a
    save never writes a one-entry store over keys it could not see (#2427).
    """
    path = _keys_enc_path()
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return {}
    except OSError as exc:
        raise _StoreUnreadable(
            f"the key file could not be read right now ({exc.strerror or exc})", damaged=False
        ) from exc
    import json as _json

    try:
        data = _json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise _StoreUnreadable("the key file is damaged", damaged=True) from exc
    creds = data.get("credentials", {}) if isinstance(data, dict) else None
    if not isinstance(creds, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in creds.items()
    ):
        raise _StoreUnreadable("the key file is damaged", damaged=True)
    return creds


def _read_store() -> dict[str, str]:
    """Lenient read for loading: an unusable store reads as empty (and is logged)."""
    try:
        return _read_store_strict()
    except _StoreUnreadable as exc:
        logger.warning("portable key store unusable (%s): %s", exc, _keys_enc_path())
        return {}


def _set_damaged_store_aside(path: Path) -> Path | None:
    """Rename a damaged keys.enc to ``keys.enc.damaged-<time>``; the bytes are kept."""
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    for number in range(100):
        suffix = f"-{number}" if number else ""
        target = path.with_name(f"{path.name}.damaged-{stamp}{suffix}")
        if target.exists():
            continue
        try:
            path.replace(target)
        except OSError:
            return None
        return target
    return None


def _store_for_update() -> dict[str, str]:
    """The store to change and write back, or :class:`CredentialStoreError`.

    Unreadable: nothing is touched, try again later. Damaged: the file is moved
    aside under a new name -- never deleted or overwritten -- and this save is
    refused, so the user hears that the old keys were not carried over; the
    next save starts a fresh store.
    """
    try:
        return _read_store_strict()
    except _StoreUnreadable as exc:
        path = _keys_enc_path()
        if not exc.damaged:
            raise CredentialStoreError(
                f"{exc}, so nothing was changed. Close any program that may be using "
                f"{path.name} (such as a sync client) and try again."
            ) from exc
        kept = _set_damaged_store_aside(path)
        if kept is None:
            raise CredentialStoreError(
                f"{exc} and could not be set aside, so nothing was changed. It is {path}."
            ) from exc
        logger.warning("portable key store damaged; moved aside to %s", kept)
        raise CredentialStoreError(
            f"{exc}. QUILL kept it as {kept.name} in the same folder; the keys it held "
            "could not be read. Save the key again to start a new key file."
        ) from exc


def _write_store(credentials: dict[str, str]) -> None:
    """Write keys.enc atomically; :class:`CredentialStoreError` when that fails."""
    try:
        from quill.core.storage import write_json_atomic

        write_json_atomic(_keys_enc_path(), {"version": 1, "credentials": credentials})
    except OSError as exc:
        logger.error("portable key store write failed: %s", exc.strerror or type(exc).__name__)
        raise CredentialStoreError(
            f"the key file could not be written ({exc.strerror or exc})"
        ) from exc


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def _macos_keychain_load(cred_name: str) -> str:
    """Read a secret from the macOS login Keychain (best-effort)."""
    try:
        from quill.platform.macos.keychain import get_secret

        return (get_secret(cred_name) or "").strip()
    except Exception:  # noqa: BLE001 - keychain unavailable
        return ""


def _macos_keychain_save(cred_name: str, secret: str) -> None:
    """Write (or clear, when *secret* is empty) a Keychain entry (best-effort)."""
    try:
        from quill.platform.macos.keychain import delete_secret as _kc_delete
        from quill.platform.macos.keychain import set_secret as _kc_set

        if secret:
            _kc_set(cred_name, secret)
        else:
            _kc_delete(cred_name)
    except Exception:  # noqa: BLE001 - keychain unavailable
        pass


def _macos_keychain_delete(cred_name: str) -> bool:
    """Remove a Keychain entry, returning whether it existed (best-effort)."""
    try:
        from quill.platform.macos.keychain import delete_secret as _kc_delete
        from quill.platform.macos.keychain import get_secret as _kc_get

        existed = _kc_get(cred_name) is not None
        _kc_delete(cred_name)
        return existed
    except Exception:  # noqa: BLE001 - keychain unavailable
        return False


def _portable_macos_warn() -> None:
    """Log once-per-call that portable credential storage is Windows-only.

    Portable mode has no DPAPI-equivalent single-folder store off Windows. On
    macOS the login Keychain is the best available store, so credentials are
    routed there instead of being silently dropped (#35) -- but the user is
    told, because Keychain storage is system-level and not portable.
    """
    logger.warning(
        "Portable credential storage is Windows-only; on macOS keys are kept "
        "in the login Keychain, not the portable folder."
    )


def load_secret(cred_name: str) -> str:
    """Return the secret for *cred_name*, or ``""`` when not found."""
    env_val = os.environ.get(_cred_to_env_var(cred_name), "").strip()
    if env_val:
        return env_val

    if is_portable_mode():
        if _IS_WINDOWS:
            stored = _read_store().get(cred_name, "")
            if not stored:
                return ""
            try:
                from quill.platform.windows.dpapi import unprotect_secret

                return unprotect_secret(stored, entropy=_PORTABLE_STORE_ENTROPY).strip()
            except Exception:
                logger.warning("failed to decrypt portable key '%s'", cred_name)
            return ""
        # No DPAPI-equivalent single-folder store off Windows. On macOS fall
        # back to the login Keychain with a warning so a key is not silently
        # lost (#35); other platforms have no secure store.
        if _IS_MACOS:
            _portable_macos_warn()
            return _macos_keychain_load(cred_name)
        return ""

    if not _IS_WINDOWS:
        # macOS: the login Keychain is the real store (#160). Other platforms
        # have no secure store, so a key simply isn't persisted there.
        if _IS_MACOS:
            return _macos_keychain_load(cred_name)
        return ""
    try:
        from quill.platform.windows.credential_manager import (
            credential_manager_available,
            load_generic_credential,
        )

        if credential_manager_available():
            result = load_generic_credential(cred_name)
            return result.secret.strip() if result else ""
    except Exception:
        pass
    return ""


def save_secret(cred_name: str, secret: str) -> bool:
    """Persist *secret* under *cred_name*.  Deletes the entry when *secret* is empty.

    Returns True when the store now holds what was asked, False when nothing
    was written because an environment variable overrides this name, or this
    platform has no secure store. Raises :class:`CredentialStoreError` when a
    save was attempted and failed -- the caller must say so, never "saved"
    (#2427, #2353).
    """
    secret = secret.strip()
    env_name = _cred_to_env_var(cred_name)
    if os.environ.get(env_name, "").strip():
        logger.info("not saving %s: the %s environment variable overrides it", cred_name, env_name)
        return False  # never overwrite an env-var override

    if is_portable_mode():
        if _IS_WINDOWS:
            store = _store_for_update()
            if secret:
                try:
                    from quill.platform.windows.dpapi import protect_secret

                    store[cred_name] = protect_secret(secret, entropy=_PORTABLE_STORE_ENTROPY)
                except Exception as exc:  # noqa: BLE001 - reported, never the secret
                    raise CredentialStoreError(
                        "Windows could not encrypt it for this account"
                    ) from exc
            else:
                store.pop(cred_name, None)
            _write_store(store)
            return True
        # Portable mode off Windows: route macOS to the Keychain with a warning
        # rather than silently dropping the save (#35).
        if _IS_MACOS:
            _portable_macos_warn()
            _macos_keychain_save(cred_name, secret)
            return True
        return False

    if not _IS_WINDOWS:
        # macOS: persist to the login Keychain (#160). Empty secret clears it.
        if _IS_MACOS:
            _macos_keychain_save(cred_name, secret)
            return True
        return False
    try:
        from quill.platform.windows.credential_manager import (
            credential_manager_available,
            delete_generic_credential,
            save_generic_credential,
        )
    except Exception as exc:  # noqa: BLE001 - reported to the caller
        raise CredentialStoreError("Windows Credential Manager could not be reached") from exc

    if not secret:
        try:
            if credential_manager_available():
                delete_generic_credential(cred_name)
        except Exception:  # noqa: BLE001 - nothing to remove is not a failure
            pass
        return True
    if not credential_manager_available():
        raise CredentialStoreError("Windows Credential Manager is not available")
    size = len(secret.encode("utf-8"))
    if size > CREDENTIAL_BLOB_LIMIT:
        logger.error("secret %s is %d bytes, over the Credential Manager limit", cred_name, size)
        raise CredentialStoreError(
            f"it is too long for Windows Credential Manager ({size} bytes; "
            f"the limit is {CREDENTIAL_BLOB_LIMIT})"
        )
    try:
        save_generic_credential(cred_name, secret)
    except Exception as exc:  # noqa: BLE001 - reported, never the secret
        logger.error("Credential Manager refused %s: %s", cred_name, type(exc).__name__)
        raise CredentialStoreError("Windows Credential Manager refused to store it") from exc
    return True


def delete_secret(cred_name: str) -> bool:
    """Remove *cred_name* from the active store.  Returns True when found."""
    if is_portable_mode():
        if _IS_WINDOWS:
            try:
                store = _read_store_strict()
                if cred_name not in store:
                    return False
                del store[cred_name]
                _write_store(store)
            except (_StoreUnreadable, CredentialStoreError) as exc:
                # Never rewrite a store that could not be read; a delete is not
                # worth the other keys.
                logger.warning("could not remove %s from the portable store: %s", cred_name, exc)
                return False
            return True
        # Portable mode off Windows: route macOS to the Keychain with a warning
        # rather than silently reporting nothing-to-delete (#35).
        if _IS_MACOS:
            _portable_macos_warn()
            return _macos_keychain_delete(cred_name)
        return False

    if not _IS_WINDOWS:
        # macOS: remove from the login Keychain, reporting whether it existed.
        if _IS_MACOS:
            return _macos_keychain_delete(cred_name)
        return False
    try:
        from quill.platform.windows.credential_manager import (
            credential_manager_available,
            delete_generic_credential,
        )

        if credential_manager_available():
            return bool(delete_generic_credential(cred_name))
    except Exception:
        pass
    return False
