"""eSpeak-NG extraction runs Windows' own msiexec through safe_subprocess (#4704 Row 22).

Fakes only: nothing is installed and no process starts.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

import quill.stability.safe_subprocess as safe_subprocess
from quill.core.speech import espeak_install


def test_msiexec_is_run_by_its_full_system_path(monkeypatch, tmp_path: Path) -> None:
    system32 = tmp_path / "Windows" / "System32"
    system32.mkdir(parents=True)
    (system32 / "msiexec.exe").write_bytes(b"")
    monkeypatch.setenv("SystemRoot", str(tmp_path / "Windows"))
    calls: list[list[str]] = []

    def _run(args: Any, **_kw: Any) -> subprocess.CompletedProcess[str]:
        calls.append(list(args))
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(safe_subprocess, "run_subprocess_safely", _run)
    espeak_install._extract_msi(tmp_path / "e.msi", tmp_path / "out")
    assert calls[0][0] == str(system32 / "msiexec.exe")


def test_no_system_msiexec_is_a_clear_refusal(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SystemRoot", str(tmp_path / "nowhere"))
    monkeypatch.delenv("windir", raising=False)
    called: list[object] = []
    monkeypatch.setattr(safe_subprocess, "run_subprocess_safely", lambda *a, **k: called.append(a))
    with pytest.raises(espeak_install.EspeakInstallError, match="System32"):
        espeak_install._extract_msi(tmp_path / "e.msi", tmp_path / "out")
    assert called == []


def test_a_failed_extraction_names_the_exit_code(monkeypatch, tmp_path: Path) -> None:
    system32 = tmp_path / "Windows" / "System32"
    system32.mkdir(parents=True)
    (system32 / "msiexec.exe").write_bytes(b"")
    monkeypatch.setenv("SystemRoot", str(tmp_path / "Windows"))
    monkeypatch.setattr(
        safe_subprocess,
        "run_subprocess_safely",
        lambda args, **_k: subprocess.CompletedProcess(args, 1603, "", "fatal"),
    )
    with pytest.raises(espeak_install.EspeakInstallError, match="1603"):
        espeak_install._extract_msi(tmp_path / "e.msi", tmp_path / "out")
