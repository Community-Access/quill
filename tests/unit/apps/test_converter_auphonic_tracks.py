"""Process with Auphonic's multitrack editor, driven through its real handlers.

The windows are built in memory and never shown modally; ``show_modal`` is a
stand-in that edits a settings window's controls and answers OK or Cancel.
Auphonic is the shared fake (tests/unit/core/auphonic_fake.py): no network, no
token, no upload.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import wx

from quill.core.publish.auphonic_plan import MULTITRACK, AuphonicChoices
from quill.core.publish.auphonic_run import SAVED, Runner
from quill.core.publish.auphonic_track_edit import TrackEditor
from quill.core.publish.auphonic_tracks import MasterSettings
from quill.ui import converter_auphonic_dialog as dialogs
from quill.ui import converter_auphonic_tracks_dialog as tracks_ui
from tests.unit.core.auphonic_fake import FakeAuphonic, auphonic_fake  # noqa: F401, F811


@pytest.fixture()
def wx_app(wx_session_app):
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)  # SetHelpText stores nothing without one
    return wx_session_app


def _files(folder: Path, *names: str) -> list[Path]:
    out = []
    for name in names:
        path = folder / name
        path.write_bytes(b"x" * 8)
        out.append(path)
    return out


def _pick(dialog: wx.Dialog, key: str, value: object) -> None:
    control = dialog._controls[key]  # type: ignore[attr-defined]
    control.SetSelection(control.keys.index(value))


class _Host:
    """Collects what the window says, and answers the settings windows."""

    def __init__(self) -> None:
        self.said: list[str] = []
        self.refused: list[str] = []
        self.script: Callable[[wx.Dialog], int] | None = None
        self.titles: list[str] = []

    def show_modal(self, dialog: wx.Dialog, title: str) -> int:
        self.titles.append(title)
        return self.script(dialog) if self.script else wx.ID_CANCEL


def _tracks(wx_app, tmp_path: Path, *names: str, **kwargs: Any):
    host = _Host()
    editor = TrackEditor.from_files(_files(tmp_path, *names))
    args: dict[str, Any] = {
        "announce": host.said.append,
        "refuse": host.refused.append,
        "show_modal": host.show_modal,
    }
    args.update(kwargs)
    return tracks_ui.AuphonicTracksDialog(None, editor, **args), host


def test_the_list_shows_every_track_in_order_and_the_summary_reads_it(
    wx_app, tmp_path: Path
) -> None:
    dialog, _host = _tracks(wx_app, tmp_path, "Host.wav", "Guest.wav")
    try:
        assert dialog._list.GetStrings() == [
            "1. Host: preset or default settings",
            "2. Guest: preset or default settings",
        ]
        assert dialog._list.GetWindowStyleFlag() & wx.LB_EXTENDED  # a list, never checkboxes
        assert dialog._summary.GetWindowStyleFlag() & wx.TE_READONLY
        assert "2 tracks will be sent" in dialog._summary.GetValue()
        assert dialog.selection() == [0]
        assert not dialog._up.IsEnabled() and dialog._down.IsEnabled()
    finally:
        dialog.Destroy()


def test_move_down_reorders_announces_and_keeps_the_track_selected(wx_app, tmp_path: Path) -> None:
    dialog, host = _tracks(wx_app, tmp_path, "a.wav", "b.wav", "c.wav")
    try:
        dialog.move_selected(1)
        assert dialog.selection() == [1]
        assert [p.track_id for p in dialog.editor().plans] == ["b", "a", "c"]
        assert dialog._list.GetString(1).startswith("2. a")
        assert host.said == ["a moved to position 2 of 3."]
        dialog.move_selected(-1)
        dialog.move_selected(-1)  # already first
        assert host.said[-1] == "Already at the start."
        assert [p.track_id for p in dialog.editor().plans] == ["a", "b", "c"]
    finally:
        dialog.Destroy()


class _Key:
    def __init__(self, code: int, *, alt: bool = False, ctrl: bool = False) -> None:
        self._code, self._alt, self._ctrl = code, alt, ctrl
        self.skipped = False

    def GetKeyCode(self) -> int:
        return self._code

    def AltDown(self) -> bool:
        return self._alt

    def ControlDown(self) -> bool:
        return self._ctrl

    def HasModifiers(self) -> bool:
        return self._alt or self._ctrl

    def Skip(self) -> None:
        self.skipped = True


def test_alt_arrows_move_and_delete_removes_from_the_list(wx_app, tmp_path: Path) -> None:
    dialog, host = _tracks(wx_app, tmp_path, "a.wav", "b.wav", "c.wav")
    try:
        key = _Key(wx.WXK_DOWN, alt=True)
        dialog._on_key(key)
        assert not key.skipped and [p.track_id for p in dialog.editor().plans][1] == "a"
        dialog._on_key(_Key(wx.WXK_UP, alt=True))
        assert [p.track_id for p in dialog.editor().plans][0] == "a"
        plain = _Key(wx.WXK_DOWN)
        dialog._on_key(plain)
        assert plain.skipped  # an ordinary arrow still moves the highlight
        dialog._on_key(_Key(wx.WXK_DELETE))
        assert len(dialog.editor()) == 2 and "Removed a from the mix. 2 tracks left." in host.said
        assert (tmp_path / "a.wav").exists()
    finally:
        dialog.Destroy()


def test_rename_uses_the_new_name_and_refuses_a_taken_one(wx_app, tmp_path: Path) -> None:
    answers = iter(["Presenter", "b"])
    dialog, host = _tracks(
        wx_app, tmp_path, "a.wav", "b.wav", ask_name=lambda _w, _current: next(answers)
    )
    try:
        dialog.rename_selected()
        assert dialog._list.GetString(0).startswith("1. Presenter")
        assert host.said == ["Renamed to Presenter."]
        dialog.rename_selected()
        assert host.refused == ["Another track is already called b."]
        assert dialog.editor().plans[0].track_id == "Presenter"
    finally:
        dialog.Destroy()


def test_remove_and_add_files_update_the_list_and_say_so(wx_app, tmp_path: Path) -> None:
    extra = _files(tmp_path, "d.wav", "e.txt")
    dialog, host = _tracks(wx_app, tmp_path, "a.wav", "b.wav", "c.wav", pick_files=lambda _w: extra)
    try:
        dialog.remove_selected()
        assert dialog._list.GetCount() == 2 and dialog.selection() == [0]
        dialog.add_files()
        assert [p.track_id for p in dialog.editor().plans] == ["b", "c", "d"]
        assert any("e.txt" in text for text in host.refused)  # skipped, with the reason
        assert host.said[-1] == "Added 1 track."
    finally:
        dialog.Destroy()


def test_track_settings_apply_only_what_was_changed_to_every_selected_track(
    wx_app, tmp_path: Path
) -> None:
    dialog, host = _tracks(wx_app, tmp_path, "a.wav", "b.wav", "c.wav")
    try:
        dialog.editor().apply_changes([0], {"gain": 3})
        dialog.editor().apply_changes([1], {"gain": -6})
        shown: dict[str, object] = {}

        def script(window: wx.Dialog) -> int:
            control = window._controls["gain"]  # type: ignore[attr-defined]
            shown["gain"] = control.keys[control.GetSelection()]  # the FIRST track's value
            _pick(window, "role", "foreground")
            return wx.ID_OK

        host.script = script
        dialog._list.SetSelection(0)
        dialog._list.SetSelection(1)
        dialog.edit_settings()
        assert shown["gain"] == 3
        plans = dialog.editor().plans
        assert [p.settings.role for p in plans] == ["foreground", "foreground", None]
        assert [p.settings.gain for p in plans] == [3, -6, None]  # untouched control kept
        assert host.said[-1] == "Settings applied to 2 tracks."
        assert "foreground role" in dialog._list.GetString(0)
        assert host.titles == ["Track Settings"]
    finally:
        dialog.Destroy()


def test_cancelling_track_settings_keeps_the_previous_values(wx_app, tmp_path: Path) -> None:
    dialog, host = _tracks(wx_app, tmp_path, "a.wav", "b.wav")
    try:

        def script(window: wx.Dialog) -> int:
            _pick(window, "role", "background")
            return wx.ID_CANCEL

        host.script = script
        dialog.edit_settings()
        assert dialog.editor().plans[0].settings.role is None
        assert host.said == []
    finally:
        dialog.Destroy()


def test_leaving_every_control_alone_changes_nothing_and_says_so(wx_app, tmp_path: Path) -> None:
    dialog, host = _tracks(wx_app, tmp_path, "a.wav", "b.wav")
    try:
        host.script = lambda _w: wx.ID_OK
        dialog.edit_settings()
        assert host.said == ["Nothing was changed."]
    finally:
        dialog.Destroy()


def test_a_bad_offset_is_refused_and_a_good_one_is_applied(wx_app, tmp_path: Path) -> None:
    dialog, host = _tracks(wx_app, tmp_path, "a.wav", "b.wav")
    try:

        def typed(text: str) -> Callable[[wx.Dialog], int]:
            def script(window: wx.Dialog) -> int:
                window._controls["offset"].SetValue(text)  # type: ignore[attr-defined]
                return wx.ID_OK

            return script

        host.script = typed("soon")
        dialog.edit_settings()
        assert "number of seconds" in host.refused[-1]
        assert dialog.editor().plans[0].settings.offset_seconds is None
        host.script = typed("12.5")
        dialog.edit_settings()
        assert dialog.editor().plans[0].settings.offset_seconds == 12.5
        assert "starts 12.5 seconds in" in dialog._list.GetString(0)
    finally:
        dialog.Destroy()


def test_final_mix_settings_come_back_and_show_in_the_summary(wx_app, tmp_path: Path) -> None:
    dialog, host = _tracks(wx_app, tmp_path, "a.wav", "b.wav")
    try:

        def script(window: wx.Dialog) -> int:
            window._target.SetSelection(window._target.keys.index(-16))  # type: ignore[attr-defined]
            window._method.SetSelection(window._method.keys.index("dialog"))  # type: ignore[attr-defined]
            window._sync.SetSelection(window._sync.keys.index(True))  # type: ignore[attr-defined]
            return wx.ID_OK

        host.script = script
        dialog.edit_mix()
        master = dialog.editor().master
        assert (master.loudness_target, master.loudness_method) == (-16, "dialog")
        assert master.sync_tracks is True
        assert "loudness -16 LUFS (dialogue loudness)" in dialog._summary.GetValue()
        assert "Auphonic aligns the tracks" in dialog._summary.GetValue()
        assert host.titles == ["Final Mix Settings"]
    finally:
        dialog.Destroy()


def test_ok_stays_open_while_the_mix_cannot_be_sent(wx_app, tmp_path: Path) -> None:
    dialog, host = _tracks(wx_app, tmp_path, "a.wav", "b.wav")
    try:
        dialog.remove_selected()

        class Event:
            skipped = False

            def Skip(self) -> None:
                self.skipped = True

        event = Event()
        dialog._on_ok(event)
        assert not event.skipped and "at least 2 tracks" in host.refused[-1]
        dialog._pick_files = lambda _w: _files(tmp_path, "z.wav")
        dialog.add_files()
        event = Event()
        dialog._on_ok(event)
        assert event.skipped
    finally:
        dialog.Destroy()


# -- from the Process with Auphonic window ------------------------------------------------


def _process_dialog(tmp_path: Path, *names: str, **kwargs: Any) -> tuple[Any, _Host]:
    host = _Host()
    files = _files(tmp_path, *names)
    args: dict[str, Any] = {
        "skipped": 0,
        "initial": AuphonicChoices(mode=MULTITRACK, title="Interview"),
        "token": "tok",
        "check": lambda _t, _deliver: None,
        "announce": host.said.append,
        "refuse": host.refused.append,
        "show_modal": host.show_modal,
    }
    args.update(kwargs)
    return dialogs.AuphonicDialog(None, files, **args), host


def test_the_editor_button_is_for_multitrack_only(wx_app, tmp_path: Path) -> None:
    dialog, _host = _process_dialog(tmp_path, "a.wav", "b.wav")
    try:
        assert dialog._tracks_btn.IsEnabled()
        dialog._mode.SetSelection(0)
        dialog._sync()
        assert not dialog._tracks_btn.IsEnabled()
    finally:
        dialog.Destroy()


def test_what_the_editor_keeps_comes_back_in_the_choices(wx_app, tmp_path: Path) -> None:
    dialog, host = _process_dialog(tmp_path, "a.wav", "b.wav", "c.wav")
    try:

        def script(window: wx.Dialog) -> int:
            if isinstance(window, tracks_ui.AuphonicTracksDialog):
                window.move_selected(1)
                window.editor().apply_changes([0], {"role": "foreground"})
                return wx.ID_OK
            return wx.ID_CANCEL

        host.script = script
        dialog.edit_tracks()
        choices = dialog.choices()
        assert choices.tracks is not None and choices.tracks.ids == ["b", "a", "c"]
        assert [p.name for p in choices.track_files] == ["b.wav", "a.wav", "c.wav"]
        assert dialog._list.GetStrings() == ["b.wav", "a.wav", "c.wav"]
        assert choices.tracks.tracks[0].settings.role == "foreground"
        # Opened again, it starts from what was kept, not from the queue.
        seen: list[list[str]] = []
        host.script = lambda w: seen.append(w.editor().labels()) or wx.ID_CANCEL
        dialog.edit_tracks()
        assert seen and seen[0][0].startswith("1. b: foreground role")
    finally:
        dialog.Destroy()


def test_cancelling_the_editor_keeps_the_choices_as_they_were(wx_app, tmp_path: Path) -> None:
    dialog, host = _process_dialog(tmp_path, "a.wav", "b.wav")
    try:
        host.script = lambda w: (w.move_selected(1), wx.ID_CANCEL)[1]
        dialog.edit_tracks()
        assert dialog.choices().tracks is None and dialog.choices().track_files == ()
    finally:
        dialog.Destroy()


def test_review_refuses_track_settings_combined_with_quick_cleanup(wx_app, tmp_path: Path) -> None:
    from quill.core.publish.auphonic_plan import problem

    dialog, host = _process_dialog(tmp_path, "a.wav", "b.wav")
    files = list(dialog._files)
    try:
        host.script = lambda w: (
            w.editor().apply_changes([0], {"gain": 3}),
            wx.ID_OK,
        )[1]
        dialog.edit_tracks()
        dialog._processing.SetSelection(1)
        reason = problem(dialog.choices(), files)
        assert "cannot be combined" in reason
    finally:
        dialog.Destroy()


def test_the_confirmation_defaults_to_cancel(wx_app) -> None:
    dialog = dialogs.AuphonicConfirmDialog(None, "Text")
    try:
        assert dialog.GetDefaultItem() is dialog.FindWindow(wx.ID_CANCEL)
        assert dialog.FindWindow(wx.ID_OK).GetLabel() == "Upload and Process"
    finally:
        dialog.Destroy()


# -- the whole path: edit, confirm, send, against the fake ------------------------------


def test_edited_tracks_flow_through_the_converter_to_the_fake(
    wx_app,
    tmp_path: Path,
    auphonic_fake: FakeAuphonic,  # noqa: F811
) -> None:
    files = _files(tmp_path, "Host.wav", "Guest.wav")
    choices = AuphonicChoices(mode=MULTITRACK, title="Panel")
    host = _Host()

    def script(window: wx.Dialog) -> int:
        if isinstance(window, tracks_ui.AuphonicTracksDialog):
            window.move_selected(1)
            window.editor().apply_changes([0, 1], {"gain": -3, "role": "foreground"})
            window.editor().master = MasterSettings(loudness_target=-16)
            return wx.ID_OK
        return wx.ID_CANCEL

    host.script = script
    choices = tracks_ui.edit_tracks(
        None, files, choices, host.show_modal, host.refused.append, host.said.append
    )
    assert choices.tracks is not None
    from quill.core.publish.auphonic_plan import confirmation_text, tracks_choose_settings

    text = confirmation_text(
        choices,
        list(choices.track_files),
        [],
        tmp_path / "out",
        track_plan=choices.tracks if tracks_choose_settings(choices.tracks) else None,
    )
    assert text.index("Guest") < text.index("Host")
    assert auphonic_fake.requests == []  # editing and confirming contacted nobody
    runner = Runner("tok", tmp_path / "pending.json", sleep=lambda _s: None, poll_seconds=1.0)
    result = runner.send(choices, files, tmp_path / "out")
    assert [o.state for o in result.outcomes] == [SAVED]
    (production,) = auphonic_fake.productions.values()
    assert [e["id"] for e in production.body["multi_input_files"]] == ["Guest", "Host"]
    assert production.body["algorithms"] == {"loudnesstarget": -16}
