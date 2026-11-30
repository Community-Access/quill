"""Announcements follow the real outcome in QUILL Lite (fix family #3852)."""

from __future__ import annotations

from quill.core.sound_events import SoundEvent


def _keymap_dialog(result):
    class _Dialog:
        def show(self):
            return result

    return _Dialog()


def test_keyboard_manager_does_not_say_saved_when_the_write_failed(lite_window, lite_dialogs):
    win = lite_window("hello")
    win.app.save_keymap = lambda: False
    lite_dialogs.answer("KeymapEditorDialog", _keymap_dialog({"cmd_copy": "Ctrl+Insert"}))
    win.cmd_keyboard_manager()
    assert len(win.announcements) == 1
    assert "could not be saved" in win.announcements[0]
    assert "Keys saved" not in win.announcements[0]


def test_delete_with_nothing_under_the_caret_says_so_and_plays_no_cue(lite_window):
    win = lite_window("all of it", cursor=9)
    win.cmd_delete()
    assert win.announcements[-1] == "Nothing to delete"
    assert SoundEvent.TEXT_DELETED not in win.cues
    assert "Deleted" not in win.announcements


def test_delete_still_cues_when_it_removes_a_character(lite_window):
    win = lite_window("abc", cursor=0)
    win.cmd_delete()
    assert win.control.GetValue() == "bc"
    assert SoundEvent.TEXT_DELETED in win.cues


def test_list_headings_in_rich_text_latches_the_structure_announcer(lite_window, lite_dialogs):
    from quill.apps.lite_window_headings import RICH

    win = lite_window("Title\nbody\nSecond\nmore", mode=RICH, cursor=0)
    win.editor.heading_rows = [(0, 1, "Title"), (11, 2, "Second")]
    latched: list[bool] = []
    win.sync_structure_announcer = lambda: latched.append(True)
    lite_dialogs.answer("choose_heading", 11)
    win.cmd_list_headings()
    assert latched == [True]


class _FocusEvent:
    def Skip(self) -> None:  # noqa: N802 - wx API shape
        pass


def _status_window(reading: str):
    from quill.apps.lite_window_status import CELLS, DocumentStatusMixin

    class _Window(DocumentStatusMixin):
        def __init__(self) -> None:
            self.said: list[str] = []
            self._status_entry_pending = True
            self._active_cell_index = 0

        def _announce(self, text: str) -> None:
            self.said.append(text)

        def _cell_reading(self, key: str) -> str:
            return reading

    return _Window(), CELLS


def test_status_bar_landing_names_only_the_region_for_an_ordinary_cell() -> None:
    win, cells = _status_window("Line 1, column 1 of 3")
    win._on_status_focus(_FocusEvent(), cells[0].key)
    assert win.said == ["Status bar"]


def test_status_bar_landing_reads_the_clipped_message_cell_in_full() -> None:
    from quill.apps.lite_window_status import _MESSAGE

    win, _cells = _status_window("The whole error message")
    win._on_status_focus(_FocusEvent(), _MESSAGE)
    assert win.said == ["Status bar, The whole error message"]
