"""Follow Link opens web and mail addresses only (#3835, row 1).

``webbrowser.open`` on Windows falls back to ``os.startfile`` for anything it
cannot read as a web address, so a document holding
``<a href="C:\\Users\\x\\Downloads\\setup.exe">`` -- or a ``file://`` link to a
shortcut, or a UNC path -- launched that program the moment the listener chose
Follow Link. The shared gate in :mod:`quill.core.safe_url` already guarded the
podcast, radio and library openers; the editor's own Follow Link bypassed it.

The refusal goes through ``_announce`` (the announcement service, so it is
spoken *and* brailled), because nothing else tells the listener why nothing
opened.
"""

from __future__ import annotations

import webbrowser
from types import SimpleNamespace

import pytest

from quill.core.safe_url import is_safe_external_url


class _Editor:
    def __init__(self, text: str) -> None:
        self._text = text

    def GetValue(self) -> str:  # noqa: N802 - wx naming
        return self._text

    def GetInsertionPoint(self) -> int:  # noqa: N802 - wx naming
        return self._text.index("href") + 2


def _host(href: str) -> SimpleNamespace:
    host = SimpleNamespace(
        editor=_Editor(f'<p><a href="{href}">here</a></p>'),
        statuses=[],
        announced=[],
    )
    host._set_status = host.statuses.append
    host._announce = lambda message, **_kw: host.announced.append(message)
    return host


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    calls: list[str] = []
    monkeypatch.setattr(webbrowser, "open", lambda url, *a, **k: calls.append(url) or True)
    return calls


@pytest.mark.parametrize(
    "href",
    [
        r"C:\Users\x\Downloads\setup.exe",
        "file:///C:/Users/x/payload.lnk",
        r"\\server\share\tool.exe",
        "ms-settings:privacy",
        "javascript:alert(1)",
    ],
)
def test_follow_link_refuses_anything_but_a_web_or_mail_address(
    href: str, opened: list[str]
) -> None:
    from quill.ui.main_frame import MainFrame

    host = _host(href)
    MainFrame.follow_link(host)  # type: ignore[arg-type]

    assert opened == []
    assert host.announced, "the refusal must be spoken and brailled"
    assert "not opened" in host.announced[-1]


@pytest.mark.parametrize(
    "href", ["https://example.com/docs", "http://example.org", "mailto:a@example.com"]
)
def test_follow_link_still_opens_web_and_mail_addresses(href: str, opened: list[str]) -> None:
    from quill.ui.main_frame import MainFrame

    host = _host(href)
    MainFrame.follow_link(host)  # type: ignore[arg-type]

    assert opened == [href]
    assert host.announced == []


def test_lite_context_menu_open_link_uses_the_same_gate(monkeypatch: pytest.MonkeyPatch) -> None:
    """QUILL Lite's context-menu opener must not be the hole QUILL just closed."""
    import wx

    from quill.apps.lite_window_context_menu import DocumentContextMenuMixin

    launched: list[str] = []
    monkeypatch.setattr(wx, "LaunchDefaultBrowser", lambda url, *a: launched.append(url) or True)
    host = SimpleNamespace(
        control=SimpleNamespace(SetFocus=lambda: None),
        announced=[],
    )
    host._announce = host.announced.append

    DocumentContextMenuMixin._open_link(host, r"C:\Windows\System32\cmd.exe")  # type: ignore[arg-type]
    assert launched == []
    assert host.announced and "not opened" in host.announced[-1]

    DocumentContextMenuMixin._open_link(host, "https://example.com")  # type: ignore[arg-type]
    assert launched == ["https://example.com"]


def test_the_shared_gate_is_what_both_editors_ask() -> None:
    assert not is_safe_external_url(r"C:\x\setup.exe")
    assert is_safe_external_url("https://example.com")
