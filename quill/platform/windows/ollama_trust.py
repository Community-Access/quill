"""Check the downloaded installer with Windows while denying replacement."""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from quill.stability.safe_subprocess import run_subprocess_safely

# Authenticode on the official installer, verified in Actions run 50519118771.
# Match the legal identity across certificate renewals, not the binary digest.
_PUBLISHER = "Ollama Inc."
_REGISTRATION = "2713355"
_CHECK = r"""
$ErrorActionPreference = 'Stop'
$s = Microsoft.PowerShell.Security\Get-AuthenticodeSignature -LiteralPath $env:QUILL_INSTALLER_PATH
if (!$s.SignerCertificate) { exit 1 }
@{
    status = [string]$s.Status
    type = [string]$s.SignatureType
    name = $s.SignerCertificate.GetNameInfo('SimpleName', $false)
    subject = $s.SignerCertificate.Subject
} | ConvertTo-Json -Compress
"""
_REFUSED = "Windows could not verify the Ollama installer, so download it again and retry."


def _verified(path: Path, system: Path) -> bool:
    executable = system / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    result = run_subprocess_safely(
        [str(executable), "-NoProfile", "-NonInteractive", "-Command", _CHECK],
        env={**os.environ, "QUILL_INSTALLER_PATH": str(path)},
        timeout_seconds=60,
    )
    if result.returncode:
        return False
    report = json.loads(result.stdout)
    if not isinstance(report, dict):
        return False
    fields = {part.strip() for part in str(report.get("subject", "")).split(",")}
    return (
        report.get("status") == "Valid"
        and report.get("type") == "Authenticode"
        and report.get("name") == _PUBLISHER
        and {f"O={_PUBLISHER}", "C=CA", f"SERIALNUMBER={_REGISTRATION}"} <= fields
    )


@contextmanager
def verified_installer(installer: Path) -> Iterator[Path]:
    """Keep an open, read-only share through CreateProcess, including on failure."""
    try:
        if sys.platform != "win32":
            raise OSError(_REFUSED)

        import win32api
        import win32con
        import win32file

        path = installer.resolve(strict=True)
        system = Path(win32api.GetSystemDirectory())
        handle = win32file.CreateFile(
            str(path),
            win32con.GENERIC_READ,
            win32con.FILE_SHARE_READ,
            None,
            win32con.OPEN_EXISTING,
            win32con.FILE_ATTRIBUTE_NORMAL,
            None,
        )
    except Exception as error:
        raise OSError(_REFUSED) from error
    try:
        try:
            valid = _verified(path, system)
        except Exception as error:
            raise OSError(_REFUSED) from error
        if not valid:
            raise OSError(_REFUSED)
        yield path
    finally:
        handle.Close()
