"""Sticky Notes Copy and Delete say what happened and keep a sensible place (#4705 row 27).

Copy was silent whether or not the clipboard took the text. Delete refreshed
the list back to its first row and said nothing, so after deleting the fortieth
note the listener was at the top with no word about the note or the count.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.sticky_notes import StickyNote
from quill.ui import sticky_notes
from quill.ui.sticky_notes import StickyNotesVaultDialog

SELECTED = 1
FOCUSED = 2


class _List:
    def __init__(self, count: int, selected: int) -> None:
        self.count = count
        self.selected = selected

    def GetFirstSelected(self) -> int:  # noqa: N802
        return self.selected if 0 <= self.selected < self.count else -1

    def SetItemState(self, index: int, state: int, mask: int) -> None:  # noqa: N802
        if state & SELECTED:
            self.selected = index
        elif self.selected == index:
            self.selected = -1

    def EnsureVisible(self, _index: int) -> None:  # noqa: N802
        pass

    def DeleteAllItems(self) -> None:  # noqa: N802
        self.selected = -1

    def InsertItem(self, index: int, _label: str) -> int:  # noqa: N802
        return index

    def SetItem(self, *_a: object) -> None:  # noqa: N802
        pass


class _Clipboard:
    def __init__(self, *, opens: bool = True, takes: bool = True) -> None:
        self.opens = opens
        self.takes = takes
        self.data: list[str] = []
        self.closed = 0

    def Open(self) -> bool:  # noqa: N802
        return self.opens

    def SetData(self, data: str) -> bool:  # noqa: N802
        if self.takes:
            self.data.append(data)
        return self.takes

    def Close(self) -> None:  # noqa: N802
        self.closed += 1


def _note(index: int) -> StickyNote:
    stamp = "2026-12-24T00:00:00"
    return StickyNote(
        id=f"n{index}",
        title=f"Note {index}",
        body=f"Note {index}\nbody",
        created_at=stamp,
        updated_at=stamp,
    )


@pytest.fixture
def vault(monkeypatch: pytest.MonkeyPatch):
    notes = [_note(i) for i in range(4)]
    said: list[str] = []
    answers = {"confirm": 2, "delete_ok": True}

    def delete(note_id: str) -> bool:
        if not answers["delete_ok"]:
            return False
        notes[:] = [note for note in notes if note.id != note_id]
        return True

    monkeypatch.setattr(sticky_notes, "load_sticky_notes", lambda: list(notes))
    monkeypatch.setattr(sticky_notes, "delete_sticky_note", delete)
    monkeypatch.setattr(sticky_notes, "show_message_box", lambda *_a, **_k: answers["confirm"])
    monkeypatch.setattr(
        "quill.platform.sr_announce.announce", lambda message, **_k: said.append(message)
    )

    dialog = StickyNotesVaultDialog.__new__(StickyNotesVaultDialog)
    clipboard = _Clipboard()
    dialog._wx = SimpleNamespace(
        TheClipboard=clipboard,
        TextDataObject=lambda text: text,
        ICON_WARNING=0,
        YES_NO=0,
        NO_DEFAULT=0,
        YES=2,
        LIST_STATE_SELECTED=SELECTED,
        LIST_STATE_FOCUSED=FOCUSED,
    )
    dialog.dialog = None
    dialog.preview = SimpleNamespace(SetValue=lambda _text: None)
    dialog._notes = list(notes)
    dialog.list = _List(len(notes), selected=2)
    return SimpleNamespace(
        dialog=dialog, notes=notes, said=said, answers=answers, clipboard=clipboard
    )


def test_copy_says_which_note_was_copied(vault) -> None:
    vault.dialog._copy_selected()

    assert vault.clipboard.data == ["Note 2\nbody"]
    assert vault.said == ['Copied sticky note "Note 2".']
    assert vault.clipboard.closed == 1


def test_copy_says_when_the_clipboard_is_busy(vault) -> None:
    vault.clipboard.opens = False

    vault.dialog._copy_selected()

    assert vault.clipboard.data == []
    assert vault.said == ["Could not copy: the clipboard is in use. Try again."]


def test_copy_says_when_the_clipboard_refuses_the_text(vault) -> None:
    vault.clipboard.takes = False

    vault.dialog._copy_selected()

    assert vault.said == ["Could not copy the sticky note to the clipboard."]
    assert vault.clipboard.closed == 1


def test_delete_stays_at_the_same_row_and_says_what_went(vault) -> None:
    vault.dialog._delete_selected()

    assert [note.id for note in vault.notes] == ["n0", "n1", "n3"]
    assert vault.dialog.list.GetFirstSelected() == 2, "the next note down, not the top"
    assert vault.dialog._selected_note().id == "n3"
    assert vault.said == ['Deleted sticky note "Note 2". 3 left.']


def test_deleting_the_last_row_selects_the_new_last_row(vault) -> None:
    vault.dialog.list.selected = 3

    vault.dialog._delete_selected()

    assert vault.dialog.list.GetFirstSelected() == 2
    assert vault.dialog._selected_note().id == "n2"


def test_answering_no_deletes_nothing_and_says_so(vault) -> None:
    vault.answers["confirm"] = 8  # anything but Yes

    vault.dialog._delete_selected()

    assert len(vault.notes) == 4
    assert vault.dialog.list.GetFirstSelected() == 2
    assert vault.said == ["Nothing was deleted."]


def test_a_delete_that_fails_is_reported_and_keeps_the_selection(vault) -> None:
    vault.answers["delete_ok"] = False

    vault.dialog._delete_selected()

    assert len(vault.notes) == 4
    assert vault.dialog.list.GetFirstSelected() == 2
    assert vault.said == ['Could not delete sticky note "Note 2". It is still here.']
