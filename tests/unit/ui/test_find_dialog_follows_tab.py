"""The modeless Find/Replace dialog acts on the tab in front, not the one it opened from."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui import find_dialog
from quill.ui.find_dialog import QuillFindDialog


class _Editor:
    def __init__(self, text: str) -> None:
        self.text = text
        self.alive = True
        self.focused = False

    def _check(self) -> None:
        if not self.alive:
            raise RuntimeError("wrapped C/C++ object has been deleted")

    def GetValue(self) -> str:
        self._check()
        return self.text

    def GetInsertionPoint(self) -> int:
        self._check()
        return 0

    def GetStringSelection(self) -> str:
        self._check()
        return ""

    def SetSelection(self, start: int, end: int) -> None:
        self._check()

    def ShowPosition(self, pos: int) -> None:
        self._check()

    def Replace(self, start: int, end: int, value: str) -> None:
        self._check()
        self.text = self.text[:start] + value + self.text[end:]

    def SetFocus(self) -> None:
        self._check()
        self.focused = True


class _FakeDialog:
    def __init__(self, parent, host, *, wx, replace, initial_query) -> None:
        self.host = host
        self._last_match = object()
        self._peek_match = object()
        self.dialog = SimpleNamespace(Raise=lambda: None)

    def show(self) -> None:
        pass

    def close(self) -> None:
        pass


@pytest.fixture
def opened(monkeypatch):
    monkeypatch.setattr(find_dialog, "QuillFindDialog", _FakeDialog)
    tab_a, tab_b = _Editor("alpha"), _Editor("bravo")
    controller = SimpleNamespace(
        editor=tab_a,
        frame=None,
        _wx=None,
        _announce=lambda _m: None,
        _quill_find_dialog=None,
    )
    find_dialog.open_for_main_frame(controller, replace=True)
    return controller, tab_a, tab_b


def test_replace_acts_on_the_tab_now_in_front(opened) -> None:
    controller, tab_a, tab_b = opened
    controller.editor = tab_b  # the user switched tabs; the dialog stayed open
    host = controller._quill_find_dialog.host

    assert host.get_text() == "bravo"
    host.replace_range(0, 5, "X")

    assert tab_b.text == "X"
    assert tab_a.text == "alpha"


def test_switching_tabs_drops_match_positions_from_the_other_document(opened) -> None:
    controller, _tab_a, tab_b = opened
    dialog = controller._quill_find_dialog
    controller.editor = tab_b
    dialog.host.get_text()
    assert dialog._last_match is None and dialog._peek_match is None


def test_closing_after_the_opening_tab_was_destroyed_still_closes(opened) -> None:
    controller, tab_a, tab_b = opened
    dialog = controller._quill_find_dialog
    tab_a.alive = False  # the tab it was opened from is gone
    controller.editor = tab_b

    dialog.close()

    assert controller._quill_find_dialog is None
    assert tab_b.focused


def test_large_replace_all_only_touches_matches_in_a_rich_tab(opened):
    from quill.core.find_model import FindQuery

    controller, _, rich = opened
    controller.editor = rich
    controller._current_editor_mode = lambda: "rich"
    rich.text = "Heading " + "one bold " * 101 + "Footer"
    edits = []
    replace = rich.Replace

    def record(start, end, value):
        edits.append(rich.text[start:end])
        replace(start, end, value)

    rich.Replace = record
    dialog = SimpleNamespace(
        _host=controller._quill_find_dialog.host,
        _build_query=lambda: FindQuery("one"),
        _translated_replacement=lambda: "three",
        _remember_for_global_repeat=lambda query: None,
    )
    QuillFindDialog.replace_everywhere(dialog)
    assert rich.text == "Heading " + "three bold " * 101 + "Footer"
    assert edits == ["one"] * 101
