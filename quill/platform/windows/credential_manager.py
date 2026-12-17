from __future__ import annotations

import ctypes
import logging
import sys
from ctypes import wintypes
from dataclasses import dataclass, field

from quill.platform.credential_validation import validate_credential_identifier

_IS_WINDOWS = sys.platform == "win32"
_CRED_TYPE_GENERIC = 1
_CRED_PERSIST_LOCAL_MACHINE = 2
#: CRED_MAX_CREDENTIAL_BLOB_SIZE: the most one generic credential can hold.
_CRED_MAX_CREDENTIAL_BLOB_SIZE = 5 * 512

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class StoredCredential:
    target_name: str
    user_name: str
    #: Kept out of ``repr`` so a logged or crash-bundled credential never
    #: carries the secret.
    secret: str = field(repr=False)


if _IS_WINDOWS:
    _LPBYTE = ctypes.POINTER(ctypes.c_ubyte)

    class _FILETIME(ctypes.Structure):
        _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]

    class _CREDENTIALW(ctypes.Structure):
        _fields_ = [
            ("Flags", wintypes.DWORD),
            ("Type", wintypes.DWORD),
            ("TargetName", wintypes.LPWSTR),
            ("Comment", wintypes.LPWSTR),
            ("LastWritten", _FILETIME),
            ("CredentialBlobSize", wintypes.DWORD),
            ("CredentialBlob", _LPBYTE),
            ("Persist", wintypes.DWORD),
            ("AttributeCount", wintypes.DWORD),
            ("Attributes", ctypes.c_void_p),
            ("TargetAlias", wintypes.LPWSTR),
            ("UserName", wintypes.LPWSTR),
        ]

    _PCREDENTIALW = ctypes.POINTER(_CREDENTIALW)
    # use_last_error=True so ctypes.get_last_error() returns the error captured
    # immediately after the call rather than a possibly-stale GetLastError value.
    _advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    _cred_free = _advapi32.CredFree
    _cred_free.argtypes = [ctypes.c_void_p]
    _cred_free.restype = None

    _cred_write = _advapi32.CredWriteW
    _cred_write.argtypes = [_PCREDENTIALW, wintypes.DWORD]
    _cred_write.restype = wintypes.BOOL

    _cred_read = _advapi32.CredReadW
    _cred_read.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.POINTER(_PCREDENTIALW),
    ]
    _cred_read.restype = wintypes.BOOL

    _cred_delete = _advapi32.CredDeleteW
    _cred_delete.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
    _cred_delete.restype = wintypes.BOOL


def credential_manager_available() -> bool:
    return _IS_WINDOWS


def load_generic_credential(target_name: str) -> StoredCredential | None:
    """Read a generic credential from the Windows Credential Manager.

    Two distinct "no usable secret" outcomes are deliberately kept apart
    (CQ-22):

    - **Absent credential** — no entry exists for ``target_name``. Returns
      ``None`` so the caller can fall back to prompting or another store.
    - **Empty secret** — an entry exists but its credential blob is empty
      (size 0). Returns a ``StoredCredential`` whose ``secret`` is ``""`` so the
      caller can tell "stored, but blank" apart from "never stored". Both cases
      are logged at debug level for diagnostics.
    """

    _require_windows()
    validate_credential_identifier(target_name, field="target_name")
    credential_ptr = _PCREDENTIALW()
    ok = _cred_read(target_name, _CRED_TYPE_GENERIC, 0, ctypes.byref(credential_ptr))
    if not ok:
        logger.debug("No credential found for the requested target (absent)")
        return None
    try:
        credential = credential_ptr.contents
        blob_size = int(credential.CredentialBlobSize)
        if blob_size <= 0:
            logger.debug("Credential for the requested target has an empty secret blob")
            return StoredCredential(
                target_name=target_name,
                user_name=str(credential.UserName or ""),
                secret="",
            )
        blob = ctypes.string_at(credential.CredentialBlob, blob_size)
        return StoredCredential(
            target_name=str(credential.TargetName or target_name),
            user_name=str(credential.UserName or ""),
            secret=_decode_credential_blob(blob),
        )
    finally:
        _cred_free(credential_ptr)


def _decode_credential_blob(blob: bytes) -> str:
    r"""Decode a credential blob without ever letting the raw secret escape.

    QUILL writes UTF-8, but credentials seeded by Windows tools (``cmdkey``,
    the Credential Manager control panel) hold UTF-16LE. An ASCII UTF-16LE
    blob such as ``b"a\x00b\x00"`` is *also* valid UTF-8 -- it decodes to
    ``"a\x00b\x00"`` -- so "UTF-8 succeeded" is not enough (#2745). The
    rule is:

    1. A strict UTF-8 decode that contains no NUL is returned as is. A real
       secret never holds U+0000, so a valid UTF-8 secret is never second-
       guessed.
    2. Otherwise, an even-length blob that strictly decodes as UTF-16LE with
       no NUL left (after dropping a trailing terminator and a BOM) is
       UTF-16LE.
    3. Otherwise the UTF-8 result stands, or failing that a lossy UTF-8
       decode.

    Every step uses non-raising or caught decodes, so the secret never rides
    a ``UnicodeDecodeError`` (whose ``.object`` holds the raw bytes) into a
    log or crash bundle; nothing here logs the value.
    """
    try:
        as_utf8: str | None = blob.decode("utf-8")
    except UnicodeDecodeError:
        as_utf8 = None
    if as_utf8 is not None and "\x00" not in as_utf8:
        return as_utf8
    if len(blob) % 2 == 0:
        try:
            as_utf16 = blob.decode("utf-16-le")
        except UnicodeDecodeError:
            as_utf16 = None
        if as_utf16 is not None:
            as_utf16 = as_utf16.removeprefix("\ufeff").rstrip("\x00")
            if "\x00" not in as_utf16:
                logger.debug("Credential blob decoded as UTF-16LE")
                return as_utf16
    if as_utf8 is not None:
        return as_utf8
    return blob.decode("utf-8", errors="replace")


def save_generic_credential(
    target_name: str,
    secret: str,
    *,
    user_name: str = "quill-user",
) -> None:
    _require_windows()
    validate_credential_identifier(target_name, field="target_name")
    encoded = secret.encode("utf-8")
    if len(encoded) > _CRED_MAX_CREDENTIAL_BLOB_SIZE:
        # CredWriteW would refuse it anyway; say why, so the caller can (#2353).
        raise OSError(
            f"secret is {len(encoded)} bytes; Credential Manager stores at most "
            f"{_CRED_MAX_CREDENTIAL_BLOB_SIZE}"
        )
    blob = ctypes.create_string_buffer(encoded)
    credential = _CREDENTIALW()
    credential.Flags = 0
    credential.Type = _CRED_TYPE_GENERIC
    credential.TargetName = target_name
    credential.Comment = "QUILL secure secret"
    credential.CredentialBlobSize = len(encoded)
    credential.CredentialBlob = ctypes.cast(blob, _LPBYTE)
    credential.Persist = _CRED_PERSIST_LOCAL_MACHINE
    credential.AttributeCount = 0
    credential.Attributes = None
    credential.TargetAlias = None
    credential.UserName = user_name
    ok = _cred_write(ctypes.byref(credential), 0)
    if not ok:
        raise OSError(ctypes.get_last_error(), "CredWriteW failed")


def delete_generic_credential(target_name: str) -> bool:
    _require_windows()
    validate_credential_identifier(target_name, field="target_name")
    ok = _cred_delete(target_name, _CRED_TYPE_GENERIC, 0)
    return bool(ok)


def _require_windows() -> None:
    if not _IS_WINDOWS:
        raise RuntimeError("Windows Credential Manager is unavailable on this platform.")
