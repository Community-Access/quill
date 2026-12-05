"""Cross-page Find in QUILL Scan."""

from __future__ import annotations

from types import SimpleNamespace

from quill.apps.scan_find import ScanFindMixin


class _List:
    def __init__(self, index: int = 0) -> None:
        self.index = index

    def GetSelection(self) -> int:  # noqa: N802 - wx shape
        return self.index


class _Editor:
    def __init__(self, text: str = "") -> None:
        self.text = text
        self.selection = (0, 0)
        self.focused = False

    def GetSelection(self) -> tuple[int, int]:  # noqa: N802
        return self.selection

    def SetSelection(self, start: int, end: int) -> None:  # noqa: N802
        self.selection = (start, end)

    def ShowPosition(self, _position: int) -> None:  # noqa: N802
        return

    def SetFocus(self) -> None:  # noqa: N802
        self.focused = True


class _Host(ScanFindMixin):
    def __init__(self) -> None:
        self._init_scan_find()
        self.pages = [
            SimpleNamespace(corrected="First page without it."),
            SimpleNamespace(corrected="A magical match lives here.\nAnd again."),
        ]
        self.page_list = _List()
        self.editor = _Editor(self.pages[0].corrected)
        self.messages: list[str] = []

    def select_page(self, index: int) -> None:
        self.page_list.index = index
        self.editor.text = self.pages[index].corrected

    def say(self, text: str) -> None:
        self.messages.append(text)


def test_find_moves_to_the_next_page_and_selects_the_match() -> None:
    host = _Host()
    found = host.find_in_scanned_pages({"needle": "magical"})
    assert found
    assert host.page_list.index == 1
    assert host.pages[1].corrected[slice(*host.editor.selection)] == "magical"
    assert host.editor.focused
    assert host.messages[-1].startswith("Page 2, line 1:")


def test_find_wraps_across_pages_and_count_names_scanned_pages() -> None:
    host = _Host()
    host.page_list.index = 1
    host.editor.selection = (len(host.pages[1].corrected),) * 2
    assert host.find_in_scanned_pages({"needle": "magic"})
    assert host.page_list.index == 1
    assert host.editor.selection == (2, 7)
    assert host.messages[-1].startswith("Wrapped to the start. Page 2")
    assert host.scan_find_count({"needle": "again"}) == "1 match in scanned pages"


def test_reverse_find_reaches_an_earlier_page() -> None:
    host = _Host()
    host.page_list.index = 1
    host.editor.text = host.pages[1].corrected
    host.editor.selection = (0, 0)
    assert host.find_in_scanned_pages({"needle": "First"}, reverse=True)
    assert host.page_list.index == 0
    assert host.editor.selection == (0, 5)
    assert host.messages[-1].startswith("Page 1, line 1:")


def test_find_refuses_without_pages() -> None:
    host = _Host()
    host.pages = []
    assert not host.find_in_scanned_pages({"needle": "paper"})
    assert host.messages == ["Scan or open a page before searching."]
