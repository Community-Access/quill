"""Windows' own answer about a downloaded installer's signature (qv.md section 3).

No test needs a signed file: the signer comparison is pure, and the Windows
call is asked only questions whose answer needs no signature (a missing file,
a text file).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from quill.platform.windows import authenticode
from quill.platform.windows.authenticode import (
    INVALID,
    UNAVAILABLE,
    UNSIGNED,
    VALID,
    SignatureCheck,
    check_signature,
)


def test_only_a_valid_signature_by_the_publisher_counts() -> None:
    assert SignatureCheck(VALID, signer="Jeffrey Bishop").signed_by("Jeffrey Bishop")
    assert SignatureCheck(VALID, signer=" jeffrey bishop ").signed_by("Jeffrey Bishop")
    assert not SignatureCheck(VALID, signer="Somebody Else").signed_by("Jeffrey Bishop")
    assert not SignatureCheck(VALID, signer="").signed_by("")
    for status in (UNSIGNED, INVALID, UNAVAILABLE):
        assert not SignatureCheck(status, signer="Jeffrey Bishop").signed_by("Jeffrey Bishop")


def test_off_windows_the_question_cannot_be_asked(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(authenticode.sys, "platform", "linux")
    assert check_signature(Path("anything.exe")).status == UNAVAILABLE


def test_a_check_that_breaks_is_not_a_pass(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(_path: Path) -> SignatureCheck:
        raise OSError("wintrust.dll could not be loaded")

    monkeypatch.setattr(authenticode.sys, "platform", "win32")
    monkeypatch.setattr(authenticode, "_check_windows", broken)
    found = check_signature(Path("anything.exe"))
    assert found.status == UNAVAILABLE and "wintrust" in found.detail


@pytest.mark.skipif(sys.platform != "win32", reason="WinVerifyTrust is Windows only")
def test_windows_says_a_missing_or_plain_file_is_not_signed(tmp_path: Path) -> None:
    assert check_signature(tmp_path / "missing.exe").status == UNAVAILABLE
    plain = tmp_path / "plain.txt"
    plain.write_text("not a program", encoding="utf-8")
    assert check_signature(plain).status == UNSIGNED
    fake = tmp_path / "fake.exe"
    fake.write_bytes(b"MZ" + b"\0" * 510)
    assert check_signature(fake).status in (UNSIGNED, INVALID)
