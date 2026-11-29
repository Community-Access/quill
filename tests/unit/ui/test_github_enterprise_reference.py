"""An Enterprise Server link gets a plain sentence, never a silent native open (GX01)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.github.references import parse_github_reference
from quill.ui.main_frame_github_items import GitHubItemsMixin

_URLS = [
    "https://github.example.com/owner/repo/issues/42",
    "https://ghe.corp.test/owner/repo",
    "https://github.example.com/owner/repo/blob/main/README.md",
]


class _Dialog:
    last: _Dialog | None = None

    def __init__(self, parent: object, message: str, title: str, style: int) -> None:
        self.message = message
        self.title = title
        self.destroyed = False
        _Dialog.last = self

    def Destroy(self) -> None:
        self.destroyed = True


def _frame(answer: int, opened: list[str], monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    wx = SimpleNamespace(
        MessageDialog=_Dialog,
        YES_NO=1,
        NO_DEFAULT=2,
        ICON_INFORMATION=4,
        ID_YES=5103,
    )
    spoken: list[str] = []
    frame = SimpleNamespace(
        _wx=wx,
        frame=None,
        spoken=spoken,
        _show_modal_dialog=lambda dialog, title: answer,
        _announce=spoken.append,
        _set_status=spoken.append,
    )
    import webbrowser

    monkeypatch.setattr(webbrowser, "open", lambda url, new=0: opened.append(url) or True)
    return frame


@pytest.mark.parametrize("url", _URLS)
def test_an_enterprise_host_is_parsed_but_never_native(url: str) -> None:
    reference = parse_github_reference(url)

    assert reference.host != "github.com"
    assert reference.supports_native_view is False


@pytest.mark.parametrize("url", _URLS)
def test_the_enterprise_sentence_says_why_and_that_no_token_is_sent(
    url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    opened: list[str] = []
    frame = _frame(5103, opened, monkeypatch)
    reference = parse_github_reference(url)

    GitHubItemsMixin._open_github_reference_in_browser(frame, reference)

    message = _Dialog.last.message  # type: ignore[union-attr]
    assert "does not have a native view" in message
    assert "will not attach your GitHub token" in message
    assert _Dialog.last.destroyed  # type: ignore[union-attr]
    assert opened == [reference.url]


def test_declining_the_sentence_opens_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []
    frame = _frame(5104, opened, monkeypatch)

    GitHubItemsMixin._open_github_reference_in_browser(frame, parse_github_reference(_URLS[0]))

    assert opened == []
