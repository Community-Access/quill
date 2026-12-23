"""Ask Windows whether a downloaded file is Authenticode-signed, and by whom.

QuillVille checks an installer's SHA-256 against the digest GitHub published,
then -- before it runs it -- asks Windows itself whether the signature is valid
and who signed it (``qv.md`` section 3: "the signature is valid after
download"). :func:`check_signature` is that question, through
``WinVerifyTrust`` (``WINTRUST_ACTION_GENERIC_VERIFY_V2``) and the signer
certificate's simple display name (``CertGetNameStringW``), over ctypes: no
shell, no PowerShell, no subprocess.

Revocation is not checked online (``WTD_REVOKE_NONE`` and
``WTD_CACHE_ONLY_URL_RETRIEVAL``): the check must not go on the network, and
the digest already ties the file to the published release.

Never raises: anything that stops the question being asked -- not Windows,
``wintrust.dll`` missing, a file that cannot be read -- is
:data:`UNAVAILABLE`, which a caller treats as "could not be verified".
"""

from __future__ import annotations

import ctypes
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

__all__ = ["INVALID", "UNAVAILABLE", "UNSIGNED", "VALID", "SignatureCheck", "check_signature"]

Status = Literal["valid", "unsigned", "invalid", "unavailable"]

VALID: Status = "valid"
UNSIGNED: Status = "unsigned"
INVALID: Status = "invalid"
UNAVAILABLE: Status = "unavailable"

# WinVerifyTrust results that mean "there is no signature to judge".
_TRUST_E_NOSIGNATURE = 0x800B0100
_TRUST_E_SUBJECT_FORM_UNKNOWN = 0x800B0003
_TRUST_E_PROVIDER_UNKNOWN = 0x800B0001
_NO_SIGNATURE = {_TRUST_E_NOSIGNATURE, _TRUST_E_SUBJECT_FORM_UNKNOWN, _TRUST_E_PROVIDER_UNKNOWN}

_WTD_UI_NONE = 2
_WTD_REVOKE_NONE = 0
_WTD_CHOICE_FILE = 1
_WTD_STATEACTION_VERIFY = 1
_WTD_STATEACTION_CLOSE = 2
_WTD_CACHE_ONLY_URL_RETRIEVAL = 0x1000
_CERT_NAME_SIMPLE_DISPLAY_TYPE = 4


@dataclass(frozen=True, slots=True)
class SignatureCheck:
    """What Windows said about one file."""

    status: Status
    #: The signer certificate's simple display name (its CN); "" when unknown.
    signer: str = ""
    #: The technical reason, for the log.
    detail: str = ""

    def signed_by(self, publisher: str) -> bool:
        """A valid signature whose signer is *publisher* (case-insensitive)."""
        return (
            self.status == VALID
            and bool(publisher.strip())
            and self.signer.strip().casefold() == publisher.strip().casefold()
        )


def check_signature(path: Path) -> SignatureCheck:
    """Whether *path* carries a valid Authenticode signature, and its signer."""
    if sys.platform != "win32":
        return SignatureCheck(UNAVAILABLE, detail="Authenticode is checked on Windows only")
    try:
        return _check_windows(Path(path))
    except Exception as exc:  # noqa: BLE001 - a check that could not run is not a pass
        return SignatureCheck(UNAVAILABLE, detail=repr(exc))


def _check_windows(path: Path) -> SignatureCheck:  # pragma: no cover - Windows only
    from ctypes import wintypes

    if not path.is_file():
        return SignatureCheck(UNAVAILABLE, detail=f"no file at {path}")

    class GUID(ctypes.Structure):
        _fields_ = [
            ("Data1", wintypes.DWORD),
            ("Data2", wintypes.WORD),
            ("Data3", wintypes.WORD),
            ("Data4", ctypes.c_ubyte * 8),
        ]

    class WINTRUST_FILE_INFO(ctypes.Structure):
        _fields_ = [
            ("cbStruct", wintypes.DWORD),
            ("pcwszFilePath", wintypes.LPCWSTR),
            ("hFile", wintypes.HANDLE),
            ("pgKnownSubject", ctypes.POINTER(GUID)),
        ]

    class WINTRUST_DATA(ctypes.Structure):
        _fields_ = [
            ("cbStruct", wintypes.DWORD),
            ("pPolicyCallbackData", ctypes.c_void_p),
            ("pSIPClientData", ctypes.c_void_p),
            ("dwUIChoice", wintypes.DWORD),
            ("fdwRevocationChecks", wintypes.DWORD),
            ("dwUnionChoice", wintypes.DWORD),
            ("pFile", ctypes.POINTER(WINTRUST_FILE_INFO)),
            ("dwStateAction", wintypes.DWORD),
            ("hWVTStateData", wintypes.HANDLE),
            ("pwszURLReference", wintypes.LPWSTR),
            ("dwProvFlags", wintypes.DWORD),
            ("dwUIContext", wintypes.DWORD),
            ("pSignatureSettings", ctypes.c_void_p),
        ]

    class FILETIME(ctypes.Structure):
        _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]

    class CRYPT_PROVIDER_CERT(ctypes.Structure):
        # Only the leading fields are read; the struct is never allocated here.
        _fields_ = [("cbStruct", wintypes.DWORD), ("pCert", ctypes.c_void_p)]

    class CRYPT_PROVIDER_SGNR(ctypes.Structure):
        _fields_ = [
            ("cbStruct", wintypes.DWORD),
            ("sftVerifyAsOf", FILETIME),
            ("csCertChain", wintypes.DWORD),
            ("pasCertChain", ctypes.POINTER(CRYPT_PROVIDER_CERT)),
        ]

    wintrust = ctypes.WinDLL("wintrust")
    crypt32 = ctypes.WinDLL("crypt32")
    wintrust.WinVerifyTrust.argtypes = [wintypes.HWND, ctypes.POINTER(GUID), ctypes.c_void_p]
    wintrust.WinVerifyTrust.restype = ctypes.c_long
    wintrust.WTHelperProvDataFromStateData.argtypes = [wintypes.HANDLE]
    wintrust.WTHelperProvDataFromStateData.restype = ctypes.c_void_p
    wintrust.WTHelperGetProvSignerFromChain.argtypes = [
        ctypes.c_void_p,
        wintypes.DWORD,
        wintypes.BOOL,
        wintypes.DWORD,
    ]
    wintrust.WTHelperGetProvSignerFromChain.restype = ctypes.POINTER(CRYPT_PROVIDER_SGNR)
    crypt32.CertGetNameStringW.argtypes = [
        ctypes.c_void_p,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.c_void_p,
        wintypes.LPWSTR,
        wintypes.DWORD,
    ]
    crypt32.CertGetNameStringW.restype = wintypes.DWORD

    # WINTRUST_ACTION_GENERIC_VERIFY_V2 {00AAC56B-CD44-11d0-8CC2-00C04FC295EE}
    action = GUID(
        0x00AAC56B,
        0xCD44,
        0x11D0,
        (ctypes.c_ubyte * 8)(0x8C, 0xC2, 0x00, 0xC0, 0x4F, 0xC2, 0x95, 0xEE),
    )
    file_info = WINTRUST_FILE_INFO(ctypes.sizeof(WINTRUST_FILE_INFO), str(path), None, None)
    data = WINTRUST_DATA()
    data.cbStruct = ctypes.sizeof(WINTRUST_DATA)
    data.dwUIChoice = _WTD_UI_NONE
    data.fdwRevocationChecks = _WTD_REVOKE_NONE
    data.dwUnionChoice = _WTD_CHOICE_FILE
    data.pFile = ctypes.pointer(file_info)
    data.dwStateAction = _WTD_STATEACTION_VERIFY
    data.dwProvFlags = _WTD_CACHE_ONLY_URL_RETRIEVAL
    result = wintrust.WinVerifyTrust(None, ctypes.byref(action), ctypes.byref(data))
    try:
        code = result & 0xFFFFFFFF
        if code in _NO_SIGNATURE:
            return SignatureCheck(UNSIGNED, detail=f"WinVerifyTrust 0x{code:08X}")
        if code != 0:
            return SignatureCheck(INVALID, detail=f"WinVerifyTrust 0x{code:08X}")
        signer = ""
        provider = wintrust.WTHelperProvDataFromStateData(data.hWVTStateData)
        if provider:
            sgnr = wintrust.WTHelperGetProvSignerFromChain(provider, 0, False, 0)
            if sgnr and sgnr.contents.csCertChain and sgnr.contents.pasCertChain:
                cert = sgnr.contents.pasCertChain[0].pCert
                if cert:
                    buffer = ctypes.create_unicode_buffer(512)
                    crypt32.CertGetNameStringW(
                        cert, _CERT_NAME_SIMPLE_DISPLAY_TYPE, 0, None, buffer, len(buffer)
                    )
                    signer = buffer.value
        return SignatureCheck(VALID, signer=signer)
    finally:
        data.dwStateAction = _WTD_STATEACTION_CLOSE
        wintrust.WinVerifyTrust(None, ctypes.byref(action), ctypes.byref(data))
