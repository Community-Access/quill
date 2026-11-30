"""Untrusted addresses reach the shell only if they are http, https or mailto (#3795, #3804)."""

from __future__ import annotations

import pytest

from quill.core.safe_url import is_safe_external_url, open_external_url


@pytest.mark.parametrize(
    "url",
    [
        "file://attacker/share/x.exe",
        r"C:\Windows\System32\cmd.exe",
        r"\\host\share\x.exe",
        "ms-msdt:/id PCWDiagnostic",
        "javascript:alert(1)",
        "http:///nohost",
        "",
        "https://a.example/\nx",
    ],
)
def test_unsafe_urls_are_refused_and_never_reach_the_opener(url: str) -> None:
    calls: list[str] = []
    assert is_safe_external_url(url) is False
    assert open_external_url(url, opener=lambda u: calls.append(u) or True) is False
    assert calls == []


@pytest.mark.parametrize("url", ["http://a.example/x", "HTTPS://a.example", "mailto:a@b.example"])
def test_web_and_mail_addresses_open(url: str) -> None:
    calls: list[str] = []
    assert open_external_url(url, opener=lambda u: calls.append(u) or True) is True
    assert calls == [url]


def test_notes_reader_refuses_a_file_link(monkeypatch: pytest.MonkeyPatch) -> None:
    import webbrowser

    from quill.ui.notes_reader import NotesReader

    opened: list[str] = []
    monkeypatch.setattr(webbrowser, "open", lambda u, *a, **k: opened.append(u) or True)
    said: list[str] = []
    reader = NotesReader.__new__(NotesReader)
    reader._announce = said.append  # type: ignore[method-assign]
    reader._open("file://attacker/share/x.exe", "Evil")
    assert opened == []
    assert "not a web address" in said[-1]
    reader._open("https://a.example/", "Good")
    assert opened == ["https://a.example/"]


def test_open_with_notice_announces_a_refused_address_and_opens_a_good_one(monkeypatch) -> None:
    import webbrowser

    from quill.core.safe_url import open_with_notice

    opened: list[str] = []
    monkeypatch.setattr(webbrowser, "open", lambda u, *a, **k: opened.append(u) or True)
    said: list[str] = []
    assert open_with_notice(r"\\host\share\x.exe", said.append) is False
    assert "not a web address" in said[-1]
    assert open_with_notice("", said.append) is False
    assert len(said) == 1
    assert open_with_notice("https://radio.example/", said.append) is True
    assert opened == ["https://radio.example/"]
