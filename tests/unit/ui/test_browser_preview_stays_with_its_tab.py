"""Preview in Browser stays with its document, and cleans up after it (#4717 A12).

The preview session remembered a tab *position* and wrote to a file named for
that position. Close a tab to the left and the position named another
document: its text went into the page the browser was showing when the two
shared a name. And no page was ever deleted, though each holds document text.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.ui import main_frame_preview
from quill.ui.main_frame_preview import PreviewMixin


class _Editor:
    def __init__(self, text: str) -> None:
        self.text = text

    def GetValue(self) -> str:  # noqa: N802 - wx's name
        return self.text

    def GetInsertionPoint(self) -> int:  # noqa: N802 - wx's name
        return 0


def _tab(name: str, text: str) -> Any:
    return SimpleNamespace(
        editor=_Editor(text),
        document=SimpleNamespace(name=name, path=Path(name)),
        preview=None,
    )


class _Timer:
    def __init__(self, fn: Any) -> None:
        self.fn = fn
        self.running = True

    def IsRunning(self) -> bool:  # noqa: N802 - wx's name
        return self.running

    def Stop(self) -> None:  # noqa: N802 - wx's name
        self.running = False

    def fire(self) -> None:
        if self.running:
            self.running = False
            self.fn()


class _Host(PreviewMixin):
    def __init__(self, tabs: list[Any]) -> None:
        self._document_tabs = tabs
        self._active_tab_index = 0
        self._browser_preview_session = None
        self.settings = SimpleNamespace(preview_browser="default")
        self.timers: list[_Timer] = []
        self._wx = SimpleNamespace(CallLater=self._call_later)
        self.said: list[str] = []

    def _call_later(self, _ms: int, fn: Any) -> _Timer:
        timer = _Timer(fn)
        self.timers.append(timer)
        return timer

    def _current_tab_index(self) -> int:
        return self._active_tab_index

    def _set_status(self, text: str) -> None:
        self.said.append(text)

    def _vault_preview_text(self, text: str, _kind: str, _path: Any) -> str:
        return text

    def type_and_pause(self) -> None:
        self._refresh_browser_preview()
        if self.timers:
            self.timers[-1].fire()


@pytest.fixture
def opened(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    urls: list[str] = []
    monkeypatch.setattr(main_frame_preview, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(main_frame_preview, "open_preview_url", lambda url, _b: urls.append(url))
    return urls


def _pages(tmp_path: Path) -> list[Path]:
    return sorted((tmp_path / "browser-preview").glob("*"))


def test_typing_keeps_the_previewed_documents_page_fresh(tmp_path: Path, opened: list[str]) -> None:
    notes = _tab("README.md", "# Notes\n\nfirst")
    host = _Host([notes])
    host.preview_in_browser()
    page = host._browser_preview_session.preview_path
    assert len(opened) == 1 and "first" in page.read_text(encoding="utf-8")

    notes.editor.text = "# Notes\n\nsecond"
    host.type_and_pause()

    assert "second" in page.read_text(encoding="utf-8")
    assert len(opened) == 1  # the typing path never opens the browser


def test_closing_a_tab_to_the_left_never_puts_another_document_in_the_page(
    tmp_path: Path, opened: list[str]
) -> None:
    left = _tab("draft.md", "left tab")
    mine = _tab("README.md", "my readme")
    other = _tab("README.md", "SOMEONE ELSE'S README")
    host = _Host([left, mine, other])
    host._active_tab_index = 1
    host.preview_in_browser()
    page = host._browser_preview_session.preview_path

    # Close the tab on the left: every position shifts down by one, and the
    # tab in front becomes ``other``, now at the position ``mine`` had.
    del host._document_tabs[0]
    host._active_tab_index = 1
    assert host._document_tabs[1] is other
    host.type_and_pause()

    assert "my readme" in page.read_text(encoding="utf-8")
    assert "SOMEONE ELSE" not in page.read_text(encoding="utf-8")

    # Back on the previewed document, typing reaches its page again.
    host._active_tab_index = 0
    mine.editor.text = "my readme, edited"
    host.type_and_pause()
    assert "my readme, edited" in page.read_text(encoding="utf-8")


def test_two_documents_with_one_name_never_share_a_page(tmp_path: Path, opened: list[str]) -> None:
    one = _tab("README.md", "first project")
    two = _tab("README.md", "second project")
    host = _Host([one, two])
    host.preview_in_browser()
    first_page = host._browser_preview_session.preview_path
    host._active_tab_index = 1
    host.preview_in_browser()
    second_page = host._browser_preview_session.preview_path

    assert second_page != first_page
    assert "second project" in second_page.read_text(encoding="utf-8")
    # One preview at a time: the page of the document left behind is removed.
    assert _pages(tmp_path) == [second_page]
    assert opened == [first_page.as_uri(), second_page.as_uri()]


def test_previewing_the_same_document_again_reuses_its_page(
    tmp_path: Path, opened: list[str]
) -> None:
    host = _Host([_tab("README.md", "text")])
    host.preview_in_browser()
    host.preview_in_browser()
    assert opened[0] == opened[1]
    assert host.said == [host.said[0], "Refreshed browser preview"]
    assert len(_pages(tmp_path)) == 1


def test_the_page_is_deleted_once_its_tab_has_closed(tmp_path: Path, opened: list[str]) -> None:
    mine = _tab("README.md", "private text")
    other = _tab("other.md", "other")
    host = _Host([mine, other])
    host.preview_in_browser()
    assert len(_pages(tmp_path)) == 1

    del host._document_tabs[0]
    host._active_tab_index = 0
    host.type_and_pause()  # the next keystroke anywhere notices

    assert _pages(tmp_path) == []
    assert host._browser_preview_session is None


def test_a_tab_that_closes_during_the_typing_pause_is_not_written(
    tmp_path: Path, opened: list[str]
) -> None:
    mine = _tab("README.md", "private text")
    host = _Host([mine, _tab("other.md", "other")])
    host.preview_in_browser()
    host._refresh_browser_preview()  # the pause has started
    del host._document_tabs[0]
    host.timers[-1].fire()
    assert _pages(tmp_path) == []


def test_exit_deletes_every_preview_page_including_leftovers(
    tmp_path: Path, opened: list[str]
) -> None:
    host = _Host([_tab("README.md", "private text")])
    host.preview_in_browser()
    leftover = tmp_path / "browser-preview" / "0-README-md.html"  # an older build's name
    leftover.write_text("old text", encoding="utf-8")

    host._cleanup_browser_preview_files()

    assert _pages(tmp_path) == []
    assert host._browser_preview_session is None
