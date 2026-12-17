"""Several apps at once in Capture's Application audio list."""

from __future__ import annotations

import os
import sys

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="needs native wx display"
)


def app(pid, name):
    from quill.core.demo_recording import SoundSource

    return SoundSource(
        "application",
        name,
        f"app-{pid}",
        True,
        process_id=pid,
        process_name=f"{name.lower()}.exe",
        process_created=1.0,
    )


@pytest.fixture
def capture(wx_session_app, wx_call_after, quill_data_dir, monkeypatch, closed_machine_doors):
    from quill.apps.capture import CaptureFrame

    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    window = CaptureFrame(safe_mode=True)
    window.mode.SetSelection(0)  # audio only
    window._app_rows_refreshed([app(10, "Music"), app(20, "Browser"), app(30, "Game")], {20})
    window._enable_controls()
    yield window
    window.frame.Close()


def rows(capture):
    return [
        tuple(capture.app_audio.GetItemText(r, c) for c in range(5))
        for r in range(capture.app_audio.GetItemCount())
    ]


def test_space_includes_several_apps_and_all_are_recorded(capture):
    capture.app_audio.Select(0)
    capture._toggle_app()
    capture.app_audio.Select(2)
    capture._toggle_app()
    assert rows(capture)[0][1] == "Recorded, 1 of 2" and rows(capture)[2][1] == "Recorded, 2 of 2"
    request = capture._request()
    assert [s.label for s in request.application_audio] == ["Music", "Game"]
    assert "Application audio: Music, Game." in capture.details.GetValue()


def test_playing_now_and_included_filters(capture):
    capture.app_filter.SetSelection(1)
    capture._fill_app_audio()
    assert rows(capture) == [("Browser", "Not recorded", "100%", "", "Playing")]
    capture.app_filter.SetSelection(2)
    capture._fill_app_audio()
    assert rows(capture)[0][0].startswith("No app is included yet")
    capture._toggle_app()  # the placeholder row is not an app
    assert capture._request().application_audio == ()


def test_leaving_an_app_out_under_included_keeps_its_row(capture):
    capture.app_audio.Select(1)
    capture._toggle_app()
    capture.app_filter.SetSelection(2)
    capture._fill_app_audio()
    capture._toggle_app()  # leave Browser out again
    assert rows(capture) == [("Browser", "Not recorded", "100%", "", "Playing")]  # still there
    assert capture._request().application_audio == ()


def test_a_refresh_keeps_the_focused_app_and_its_choice(capture):
    capture.app_audio.Select(1)
    capture._toggle_app()
    capture._app_rows_refreshed([app(30, "Game"), app(20, "Browser")], set())
    assert rows(capture) == [
        ("Browser", "Recorded, 1 of 1", "100%", "", "Quiet"),
        ("Game", "Not recorded", "100%", "", "Quiet"),
    ]
    assert capture.app_audio.GetFirstSelected() == 0


def test_each_app_has_its_own_level_kept_across_a_refresh(capture):
    capture.app_audio.Select(0)
    capture._toggle_app()
    capture.app_audio.Select(2)
    capture._toggle_app()
    capture.mix_sources.SetSelection(0)  # Music, on Mix and Rehearse
    capture._load_mix_controls()
    capture.mix_level.SetValue(30)
    capture._mix_level_changed(30)
    assert rows(capture)[0][2] == "30%"
    capture.mix_sources.SetSelection(1)
    capture._load_mix_controls()
    assert capture.mix_level.GetValue() == 100  # the box follows the selected source
    capture.app_audio.Select(2)
    capture._toggle_app()  # Game left out again
    capture._app_rows_refreshed([app(10, "Music"), app(20, "Browser")], set())
    assert rows(capture)[0][2] == "30%"
    (music,) = capture._request().application_audio
    assert music.level_db == -10.5
    assert "Application audio: Music at 30 percent." in capture.details.GetValue()


def test_page_up_and_down_step_by_ten(capture):
    import wx

    spin = capture.mix_level
    capture.app_audio.Select(0)
    seen = []
    capture._mix_level_changed = seen.append  # the handler bound at build time is a closure
    for code in (wx.WXK_PAGEUP, wx.WXK_PAGEUP, wx.WXK_PAGEDOWN):
        event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        event.SetKeyCode(code)
        spin.GetEventHandler().ProcessEvent(event)
    assert spin.GetValue() == 110


def test_the_microphone_level_reaches_the_recording(capture):
    capture.mode.SetSelection(0)
    capture.mic.SetValue(True)
    capture.mic_level.SetValue(150)
    request = capture._request()
    assert request.microphone_level_db == 3.5
    from pathlib import Path

    from quill.core.quick_capture import QuickCaptureRequest, build_plan

    plan = build_plan(
        QuickCaptureRequest(
            "audio",
            Path("C:/rec"),
            microphone=True,
            microphone_endpoint="{mic}",
            microphone_level_db=request.microphone_level_db,
        ),
        recorder_pid=1,
    )
    assert plan.source("microphone").level_db == 3.5


class _Take:
    def __init__(self, request):
        self.request, self.paused, self.calls = request, False, []
        self.picture_hidden = False

    def mute_source(self, source_id, mute):
        self.calls.append((source_id, mute))
        return True

    def mute_apps(self, mute):
        self.calls.append(("all", mute))
        return 2


def test_during_a_take_space_mutes_an_included_app(capture, monkeypatch):
    said = []
    monkeypatch.setattr(capture, "_announce", lambda text, **_k: said.append(text))
    capture.app_audio.Select(0)
    capture._toggle_app()  # include Music before the take
    capture._session = take = _Take(capture._request())
    try:
        capture._enable_controls()
        assert capture.app_audio.IsEnabled()  # reachable to mute while recording
        capture.app_audio.Select(0)
        capture._toggle_app()
        assert take.calls == [("app-10", True)] and rows(capture)[0][1] == "Muted"
        capture.app_audio.Select(1)
        capture._toggle_app()  # Browser is not in this take
        assert said[-1] == "Only apps in this recording can be muted."
    finally:
        capture._session = None
    capture._enable_controls()
    assert rows(capture)[0][1] == "Recorded, 1 of 1"  # mutes end with the take


def test_mute_all_app_audio(capture, monkeypatch):
    said = []
    monkeypatch.setattr(capture, "_announce", lambda text, **_k: said.append(text))
    capture._mute_all_apps()
    assert said[-1] == "Mute every app works while recording."
    capture.app_audio.Select(0)
    capture._toggle_app()
    capture._session = take = _Take(capture._request())
    try:
        capture._mute_all_apps()
        assert take.calls == [("all", True)]
        assert said[-1] == "Every app muted. The microphone is still recording."
        assert rows(capture)[0][1] == "Muted"
        capture._mute_all_apps()
        assert said[-1] == "Every app is recording again."
    finally:
        capture._session = None


def test_mute_all_app_audio_is_in_the_menu_and_can_be_a_global_shortcut(capture):
    from quill.core.capture_preferences import CAPTURE_HOTKEY_NAMES

    labels = [
        item.GetItemLabel()
        for menu, _title in capture.frame.GetMenuBar().GetMenus()
        for item in menu.GetMenuItems()
    ]
    assert "Mute ever&y app\tAlt+Shift+M" in labels
    assert "capture.mute_apps" in CAPTURE_HOTKEY_NAMES


def test_included_apps_get_the_next_tracks_shown_only_with_separate_tracks(capture):
    capture.app_audio.Select(0)
    capture._toggle_app()
    capture.app_audio.Select(2)
    capture._toggle_app()
    assert [r[3] for r in rows(capture)] == ["", "", ""]  # one mixed track: no column text
    assert capture.mix_track.GetStringSelection() == "Mixed track"
    capture._capture_tracks = "separate"
    capture._tracks_changed()
    assert [r[3] for r in rows(capture)] == ["Track 2", "", "Track 3"]  # microphone is 1
    request = capture._request()
    assert request.tracks == "separate" and request.microphone_track == 1
    assert [s.track for s in request.application_audio] == [2, 3]


def test_the_track_box_puts_two_apps_on_one_track_and_a_refresh_keeps_it(capture):
    capture._capture_tracks = "both"
    capture.app_audio.Select(0)
    capture._toggle_app()
    capture.app_audio.Select(2)
    capture._toggle_app()
    capture._show_app_level()  # Mix and Rehearse selects Game too
    assert capture._mix_selected_id() == "app-30"
    assert capture.mix_track.GetStringSelection() == "Track 3, own track"
    capture._set_source_track("app-30", 2)  # Game joins Music on track 2
    assert rows(capture)[2][3] == "Track 2"
    capture._app_rows_refreshed([app(10, "Music"), app(20, "Browser"), app(30, "Game")], set())
    assert [s.track for s in capture._request().application_audio] == [2, 2]


def test_recording_details_say_which_source_is_on_which_track(capture):
    capture._capture_tracks = "both"
    capture.app_audio.Select(0)
    capture._toggle_app()
    capture._show_selection()
    assert "Sound: a mixed track and separate tracks. Track 2, Music." in (
        capture.details.GetValue()
    )


def test_recording_request_carries_only_included_mutes_and_stereo_choices(capture):
    from quill.core.demo_pan import PanSettings
    from quill.core.quick_capture import build_plan

    capture.app_audio.Select(0)
    capture._toggle_app()
    capture._set_start_muted(0, True)
    assert rows(capture)[0][1] == "Recorded, 1 of 1, muted at start"
    capture._capture_pan = PanSettings(sources={"app-10": -40})
    request = capture._request()
    assert request.muted_source_ids == {"app-10"}
    (music,) = build_plan(request, recorder_pid=9876543).enabled_sources()
    assert music.pan == -40
    capture.mode.SetSelection(1)
    assert not capture._request().muted_source_ids
    capture.mode.SetSelection(0)
    capture._toggle_app()
    assert not capture._request().muted_source_ids


def test_recorded_apps_are_put_in_order_and_say_where_they_landed(capture, monkeypatch):
    """The owner (2026-12-14): position the recorded apps, and hear how each
    relates to the others. The row keeps "2 of 3"; a move says the neighbours."""
    said = []
    monkeypatch.setattr(capture, "_announce", lambda text, **_k: said.append(text))
    for position in (0, 1, 2):
        capture.app_audio.Select(position)
        capture._toggle_app()
    # Space says the row's new state: a reader does not reread a changed cell.
    assert said[-3:] == ["Recorded, 1 of 1", "Recorded, 2 of 2", "Recorded, 3 of 3"]
    capture.app_audio.Select(2)
    capture.app_audio.SetItemData(0, 77)  # a rebuilt list would lose this
    capture._move_app("up")
    # The reader reads the moved row as it is selected; only neighbours are said.
    assert said[-1] == "after Music, before Browser"
    assert [s.label for s in capture._request().application_audio] == ["Music", "Game", "Browser"]
    assert capture.app_audio.GetFirstSelected() == 1  # the moved row stays selected
    assert capture.app_audio.GetSelectedItemCount() == 1
    assert capture.app_audio.GetItemData(0) == 77  # rewritten in place, not rebuilt
    assert rows(capture)[1][:2] == ("Game", "Recorded, 2 of 3")
    capture._move_app("top")
    assert said[-1] == "before Music"
    capture._move_app("top")  # already first: nothing moved, so it is all said
    assert said[-1] == "Game, 1 of 3, before Music"
    capture._say_order()
    assert said[-1] == "Recording order: 1 Game, 2 Music, 3 Browser."


def test_an_app_that_is_not_recorded_has_no_place_to_move(capture, monkeypatch):
    said = []
    monkeypatch.setattr(capture, "_announce", lambda text, **_k: said.append(text))
    capture.app_audio.Select(0)
    capture._move_app("down")
    assert "record this app first" in said[-1]


def test_filter_apps_by_name_and_by_recorded(capture):
    capture.app_audio.Select(1)
    capture._toggle_app()
    capture.app_find.SetValue("ga")
    assert [r[0] for r in rows(capture)] == ["Game"]
    capture.app_find.SetValue("recorded")
    assert [r[0] for r in rows(capture)] == ["Browser"]
    capture.app_find.SetValue("")
    assert len(rows(capture)) == 3


def test_a_running_screen_reader_is_a_row_in_sources(capture, monkeypatch):
    from quill.core.demo_recording import SoundSource

    jaws = SoundSource(
        "screen_reader",
        "JAWS",
        "reader-40",
        True,
        process_id=40,
        process_name="jfw.exe",
        process_created=1.0,
    )
    capture._app_rows_refreshed([app(10, "Music"), jaws], set())
    assert rows(capture)[-1][:2] == ("JAWS, screen reader", "Not recorded")
    capture.app_audio.Select(len(rows(capture)) - 1)
    capture._toggle_app()
    request = capture._request()
    assert request.reader_audio is not None and request.reader_audio.label == "JAWS"
    assert all(s.kind == "application" for s in request.application_audio)


def test_a_hidden_rehearsal_button_hands_focus_to_rehearse_the_mix(capture):
    """Accessibility review, 2026-12-14: focus on Stop rehearsal, when it is
    hidden, goes to Rehearse the mix on the same tab, not the top of the tab."""
    by = {key: control for key, _t, _a, control in capture._mix_rehearsal._commands}
    assert capture._fallback_focus(by["stop_rehearsal"]) is by["rehearse_mix"]
    assert capture._fallback_focus(by["undo_mix"]) is by["rehearse_mix"]
    assert capture._fallback_focus(capture.discard_btn) in (
        capture.play_btn,
        capture.open_folder_btn,
    )


def test_guided_setup_skips_the_microphone_step_for_screen_only(capture, monkeypatch):
    from quill.ui.capture_guided_setup import GuidedSetupDialog

    said = []
    monkeypatch.setattr(capture, "_announce", lambda text, **_k: said.append(text))
    dialog = GuidedSetupDialog(capture.frame, capture)
    try:
        dialog._show(1)
        dialog.apps.SetSelection(0)
        dialog._toggle_app()
        # The row is rewritten in place, and Capture says its new state.
        assert dialog.apps.GetString(0).endswith(", recorded")
        assert said[-1] == "Recorded, 1 of 1"
        dialog.mode.SetSelection(2)  # Screen only
        dialog._mode_changed(None)
        dialog._go(+1)
        assert dialog.book.GetSelection() == 3  # past the microphone step
        dialog._go(-1)
        assert dialog.book.GetSelection() == 1
        dialog.mode.SetSelection(1)  # Sound only: no screen to choose
        dialog._mode_changed(None)
        assert not dialog.screen.IsEnabled()
    finally:
        dialog.Destroy()
