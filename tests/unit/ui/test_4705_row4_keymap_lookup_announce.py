"""#4705 row 4: the Keymap Manager says its shortcut lookup result.

The result line is an unfocused ``StaticText``; before this the answer to
"what is Ctrl+Alt+M bound to?" was on screen only. The real dialog is built
and its real search field and Record Keys button are driven; the modal loop
and the timer are stood in for.
"""

from __future__ import annotations

from typing import Any

import pytest
import wx

from quill.ui.keymap_editor import KeymapEditorMixin

ENTRIES = [("Bold", "format.bold"), ("Mark Line", "edit.mark_line"), ("Copy", "edit.copy")]
BINDINGS = {"format.bold": "Ctrl+B", "edit.mark_line": "Ctrl+Alt+M", "edit.copy": "Ctrl+C"}


class _Timer:
    def __init__(self, delay: int, fn: Any) -> None:
        self.delay, self.fn, self.stopped = delay, fn, False

    def Stop(self) -> None:  # noqa: N802
        self.stopped = True

    def fire(self) -> None:
        assert not self.stopped, "a stopped timer never fires"
        self.fn()


class _Wx:
    """Real wx, with the two schedulers a test must own."""

    def __init__(self) -> None:
        self.timers: list[_Timer] = []

    def __getattr__(self, name: str) -> Any:
        return getattr(wx, name)

    def CallLater(self, delay: int, fn: Any) -> _Timer:  # noqa: N802
        self.timers.append(_Timer(delay, fn))
        return self.timers[-1]

    def CallAfter(self, _fn: Any, *_args: Any) -> None:  # noqa: N802
        return None  # the opening focus move; not what is under test


class _Host(KeymapEditorMixin):
    def __init__(self, frame: wx.Frame, drive: Any) -> None:
        self._wx = _Wx()
        self.frame = frame
        self._drive = drive
        self.said: list[tuple[str, bool]] = []
        self.captured: str | None = None
        self.focus_moves: list[str] = []

    def _keymap_editor_entries(self) -> list[tuple[str, str]]:
        return list(ENTRIES)

    def _quill_key_prefix(self) -> str:
        return "Ctrl+Shift+Grave"

    def _binding_for(self, command_id: str) -> str | None:
        return BINDINGS.get(command_id)

    def _announce(self, message: str, *, force: bool = False, sound: str = "") -> None:
        self.said.append((message, force))

    def _set_status(self, message: str) -> None:
        raise AssertionError(f"unexpected status: {message}")

    def _capture_keybinding(self, _parent: object) -> str | None:
        return self.captured

    def _show_modal_dialog(self, dialog: wx.Dialog, _label: str) -> int:
        controls = {type(c).__name__ + ":" + c.GetLabel(): c for c in dialog.GetChildren()}
        search = next(c for c in dialog.GetChildren() if isinstance(c, wx.TextCtrl))
        listbox = next(c for c in dialog.GetChildren() if isinstance(c, wx.ListBox))
        for name, control in (("search", search), ("list", listbox)):
            control.SetFocus = lambda name=name: self.focus_moves.append(name)
        self._drive(self, search, controls["Button:&Record Keys..."], listbox)
        return wx.ID_OK


def _press(button: wx.Button) -> None:
    event = wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId())
    event.SetEventObject(button)
    button.GetEventHandler().ProcessEvent(event)


@pytest.fixture
def frame(wx_session_app):
    frame = wx.Frame(None)
    yield frame
    frame.Destroy()


def _run(frame: wx.Frame, drive: Any, captured: str | None = None) -> _Host:
    host = _Host(frame, drive)
    host.captured = captured
    host.open_keymap_editor()
    return host


def test_opening_the_window_says_nothing_of_its_own(frame) -> None:
    host = _run(frame, lambda *_: None)
    assert host.said == [] and host._wx.timers == []


def test_a_typed_shortcut_is_answered_once_after_the_pause_and_focus_stays(frame) -> None:
    def drive(host: _Host, search: wx.TextCtrl, _record: wx.Button, listbox: wx.ListBox) -> None:
        for text in ("c", "ct", "ctrl+alt+m"):
            search.SetValue(text)
        assert host.said == [], "nothing is said while the keys are still going in"
        *superseded, last = host._wx.timers
        assert all(timer.stopped for timer in superseded)
        assert last.delay == KeymapEditorMixin._LOOKUP_ANNOUNCE_DELAY_MS
        last.fire()
        assert listbox.GetStrings() == ["Mark Line — Ctrl+Alt+M"]

    host = _run(frame, drive)
    assert host.said == [("Ctrl+Alt+M is assigned to: Mark Line.", True)]
    assert host.focus_moves == []


def test_a_free_shortcut_and_a_name_search_are_each_answered(frame) -> None:
    def drive(host: _Host, search: wx.TextCtrl, *_: Any) -> None:
        search.SetValue("ctrl+alt+j")
        host._wx.timers[-1].fire()
        search.SetValue("co")
        host._wx.timers[-1].fire()

    host = _run(frame, drive)
    assert [message for message, _force in host.said] == [
        "Ctrl+Alt+J is unassigned and available.",
        "1 command(s) match 'co'.",
    ]


def test_record_keys_answers_at_once_and_never_twice(frame) -> None:
    def drive(host: _Host, _search: wx.TextCtrl, record: wx.Button, _list: wx.ListBox) -> None:
        _press(record)
        assert host.said == [("Ctrl+B is assigned to: Bold.", True)]
        assert all(timer.stopped for timer in host._wx.timers), "no second, delayed copy"
        _press(record)  # the same key again is still a question asked outright

    host = _run(frame, drive, captured="Ctrl+B")
    assert [message for message, _force in host.said] == ["Ctrl+B is assigned to: Bold."] * 2
    assert host.focus_moves == []


def test_a_cancelled_recording_says_nothing(frame) -> None:
    host = _run(frame, lambda _h, _s, record, _l: _press(record), captured=None)
    assert host.said == []


def test_a_sentence_still_pending_dies_with_the_window(frame) -> None:
    host = _run(frame, lambda _h, search, *_: search.SetValue("bold"))
    [timer] = host._wx.timers
    assert timer.stopped and host.said == []
