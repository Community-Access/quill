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


# -- a chain this computer never fetched (qv2.md, "one remaining risk") ------------------


class _Windows:
    """WinVerifyTrust's answers: from the cache, then online (revocation checked)."""

    def __init__(self, cached: int, online: int | None = None) -> None:
        self.answers = {False: cached, True: cached if online is None else online}
        self.asked: list[bool] = []

    def __call__(self, online: bool) -> tuple[int, str]:
        self.asked.append(online)
        code = self.answers[online]
        return code, "Jeffrey Bishop" if code == 0 else ""


def test_a_chain_not_in_the_cache_is_fetched_and_then_passes() -> None:
    for missing in authenticode.CHAIN_NOT_CACHED:
        windows = _Windows(cached=missing, online=0)
        check = authenticode.decide(windows)
        assert windows.asked == [False, True]
        assert check.signed_by("Jeffrey Bishop")


def test_a_good_cached_answer_never_goes_online() -> None:
    windows = _Windows(cached=0)
    assert authenticode.decide(windows).status == VALID
    assert windows.asked == [False]


@pytest.mark.parametrize(
    ("online", "name"),
    [
        (0x800B0109, "a root Windows does not trust"),
        (0x800B010C, "a revoked certificate"),
        (0x80092013, "revocation that could not be checked"),
    ],
)
def test_online_an_untrusted_root_or_a_revoked_certificate_is_still_refused(
    online: int, name: str
) -> None:
    check = authenticode.decide(_Windows(cached=0x800B0109, online=online))
    assert check.status == INVALID, name
    assert f"0x{online:08X}" in check.detail


def test_a_broken_signature_is_refused_without_a_second_question() -> None:
    windows = _Windows(cached=0x80096010)  # TRUST_E_BAD_DIGEST: the file was changed
    assert authenticode.decide(windows).status == INVALID
    assert windows.asked == [False]


def test_a_chain_refusal_says_what_to_do_and_a_broken_one_does_not() -> None:
    from quill.core.updater.signature_policy import CHAIN_ADVICE, not_verified_sentence

    chain = not_verified_sentence(
        "Perspective Meetings", "installed", "Authenticode invalid: WinVerifyTrust 0x800B0109"
    )
    assert chain.endswith(CHAIN_ADVICE)
    assert "internet" in chain and "support@community-access.org" in chain
    broken = not_verified_sentence(
        "Perspective Meetings", "installed", "Authenticode invalid: WinVerifyTrust 0x80096010"
    )
    assert broken == (
        "Perspective Meetings was not installed: the download could not be verified. "
        "Nothing on your computer was changed."
    )
