"""Capture's Sources being recorded list, microphone level, tracks and effects.

The owner, under JAWS, 2026-12-14: the spin buttons were not labelled, the
sources being recorded could not be listed and adjusted one by one, the
microphone level could not be found, and the microphone could not be
positioned; then effects for each source. Each test drives the real window
and reads what the recorder would be given (``_request``).
"""

from __future__ import annotations

import json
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


def reader():
    from quill.core.demo_recording import SoundSource

    return SoundSource(
        "screen_reader",
        "JAWS",
        "reader-jaws",
        True,
        process_id=77,
        process_name="jfw.exe",
        process_created=1.0,
    )


@pytest.fixture
def capture(wx_session_app, wx_call_after, quill_data_dir, monkeypatch, closed_machine_doors):
    from quill.apps.capture import CaptureFrame

    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    window = CaptureFrame(safe_mode=True)
    window.mode.SetSelection(0)  # audio only
    window._app_rows_refreshed([app(10, "Zoom"), reader()], {10})
    window._enable_controls()
    yield window
    window.frame.Close()


def include(capture, *positions):
    for position in positions:
        capture.app_audio.Select(position)
        capture._toggle_app()


def with_microphone(capture):
    capture.mic.SetValue(True)
    capture._mic_toggled()


def texts(capture):
    return [capture.mix_sources.GetString(i) for i in range(capture.mix_sources.GetCount())]


def select(capture, source_id):
    capture.mix_sources.SetSelection(capture._mix_ids.index(source_id))
    capture._load_mix_controls()


# -- labels ------------------------------------------------------------------------


@pytest.mark.skipif(sys.platform != "win32", reason="reads the Windows z-order")
def test_every_spin_box_is_named_by_the_caption_just_before_its_edit(capture):
    """wx.SpinCtrl's window is its arrows; the edit that takes focus is the
    sibling before it, and Windows names that edit from the static text just
    before *it*. Built caption-last, every box spoke the previous caption."""
    import ctypes

    import wx

    user32 = ctypes.windll.user32
    buffer = ctypes.create_unicode_buffer(256)

    def text_and_class(hwnd):
        user32.GetClassNameW(hwnd, buffer, 256)
        kind = buffer.value
        user32.GetWindowTextW(hwnd, buffer, 256)
        return kind, buffer.value

    def spins(window):
        for child in window.GetChildren():
            if isinstance(child, wx.SpinCtrl):
                yield child
            yield from spins(child)

    found = list(spins(capture.frame))
    assert len(found) >= 4  # microphone level, level, stereo position, rehearsal volume
    for spin in found:
        edit = user32.GetWindow(spin.GetHandle(), 3)  # GW_HWNDPREV
        assert text_and_class(edit)[0] == "Edit"
        kind, caption = text_and_class(user32.GetWindow(edit, 3))
        assert kind == "Static"
        assert caption.replace("&", "") == capture._captions[spin].GetLabel().replace("&", "")
        assert any(unit in caption for unit in ("percent", "right")), caption


def test_the_controls_are_named_for_the_selected_source_with_units(capture):
    from quill.ui.spoken_name import spoken_name

    include(capture, 1)  # JAWS
    select(capture, "reader-jaws")
    assert capture._captions[capture.mix_level].GetLabel() == "&Level for JAWS, percent"
    assert spoken_name(capture.mix_level) == "Level for JAWS, percent"
    assert spoken_name(capture.mix_pan) == "Stereo position for JAWS, -100 left to 100 right"
    assert spoken_name(capture.mix_track) == "Track for JAWS"
    assert capture.mix_effects_btn.GetLabel() == "&Effects for JAWS…"
    for control in (capture.mix_sources, capture.mix_level, capture.mix_pan, capture.mix_track):
        assert control.GetHelpText()
    assert capture.mix_effects_btn.GetHelpText() and capture.mic_level.GetHelpText()


# -- the list ------------------------------------------------------------------------


def test_the_list_holds_what_will_be_recorded_and_says_it_all(capture):
    assert texts(capture)[0].startswith("Nothing is chosen to record yet")
    with_microphone(capture)
    include(capture, 1, 0)  # JAWS, then Zoom
    assert texts(capture) == [
        "Microphone, level 100 percent, center, Mixed track, Bass cut, limiter",
        "Zoom, level 100 percent, center, Mixed track",
        "JAWS, screen reader, level 100 percent, center, Mixed track",
    ]


def test_arrowing_changes_nothing_and_enter_goes_to_level(capture):
    import wx

    include(capture, 0, 1)
    before = capture._request()
    select(capture, "reader-jaws")
    select(capture, "app-10")
    assert capture._request() == before
    capture.pages.SetSelection(1)
    capture.mix_sources.SetFocus()
    event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    event.SetKeyCode(wx.WXK_RETURN)
    capture._mix_key(event)
    assert wx.Window.FindFocus() is capture.mix_level


def test_level_position_and_track_reach_the_recording_and_the_row(capture):
    include(capture, 0, 1)
    select(capture, "reader-jaws")
    capture.mix_level.SetValue(80)
    capture._mix_level_changed(80)
    capture.mix_pan.SetValue(-30)
    capture._mix_pan_changed()
    request = capture._request()
    assert request.reader_audio.level_db == pytest.approx(-1.9)
    assert request.pan.sources["reader-jaws"] == -30
    from quill.core.quick_capture import build_plan

    plan = build_plan(request, recorder_pid=os.getpid())
    jaws = next(s for s in plan.sources if s.source_id == "reader-jaws")
    assert (jaws.pan, round(jaws.level_db, 1)) == (-30, -1.9)
    assert "JAWS, screen reader, level 80 percent, 30 percent left" in texts(capture)[1]
    assert capture._request().application_audio[0].level_db == 0.0  # Zoom untouched


def test_the_microphone_has_a_level_a_position_and_a_track(capture):
    with_microphone(capture)
    assert capture.mic_level.IsShown()  # on What to Record, beside the microphone
    capture.mic_level.SetValue(150)
    capture._mic_level_changed()
    assert texts(capture)[0].startswith("Microphone, level 150 percent")
    select(capture, "microphone")
    assert capture.mix_level.GetValue() == 150  # the same value, on Mix and Rehearse
    capture.mix_level.SetValue(60)
    capture._mix_level_changed(60)
    assert capture.mic_level.GetValue() == 60
    capture._set_source_pan("microphone", 25)
    request = capture._request()
    assert request.microphone_level_db == pytest.approx(-4.4)
    assert request.pan.sources["microphone"] == 25
    assert "25 percent right" in texts(capture)[0]


def test_choosing_a_track_turns_on_track_files_and_shares_tracks(capture):
    include(capture, 0, 1)
    select(capture, "app-10")
    items = capture.mix_track.GetItems()
    assert items[0] == "Mixed track" and capture.mix_track.GetSelection() == 0
    capture._set_source_track("app-10", 5)
    assert capture._capture_tracks == "both"
    saved = json.loads(capture._capture_recording_file.read_text(encoding="utf-8"))
    assert saved["tracks"] == "both"
    capture._set_source_track("reader-jaws", 5)
    request = capture._request()
    assert request.tracks == "both"
    assert request.application_audio[0].track == 5 and request.reader_audio.track == 5
    select(capture, "app-10")
    assert capture.mix_track.GetStringSelection() == "Track 5, shared with JAWS"
    assert "Track 5" in texts(capture)[0]


def test_remove_from_recording_leaves_the_source_out(capture):
    with_microphone(capture)
    include(capture, 0)
    capture._remove_from_recording("app-10")
    assert capture._request().application_audio == ()
    capture._remove_from_recording("microphone")
    assert not capture._request().microphone
    assert texts(capture)[0].startswith("Nothing is chosen")


# -- effects -------------------------------------------------------------------------


def test_effects_reach_the_engine_per_source_and_are_remembered(capture, monkeypatch):
    from dataclasses import replace

    from quill.apps.capture import CaptureFrame
    from quill.core.capture_source_effects import SourceEffects

    include(capture, 0, 1)
    voice = replace(SourceEffects().with_compression("voice"), eq="voice", loudness="podcast")
    capture._set_source_effects("app-10", voice)
    request = capture._request()
    (zoom,) = request.application_audio
    assert zoom.processing.compressor and zoom.processing.ratio == 3.0
    assert any(f.startswith("equalizer=") for f in zoom.filters)
    assert any(f.startswith("loudnorm=I=-16") for f in zoom.filters)
    assert request.reader_audio.processing is None and request.reader_audio.filters == ()
    assert texts(capture)[0].endswith("Voice compression, Voice clarity EQ, loudness -16 LUFS")
    saved = json.loads(capture._effects_path.read_text(encoding="utf-8"))
    assert saved["sources"]["app:zoom.exe"]["eq"] == "voice"

    # A new window, the same app: the effects come back by name.
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    again = CaptureFrame(safe_mode=True)
    try:
        again.mode.SetSelection(0)
        again._app_rows_refreshed([app(11, "Zoom")], set())
        include(again, 0)
        assert again._request().application_audio[0].processing.compressor
    finally:
        again.frame.Close()


def test_microphone_effects_are_its_microphone_sound(capture):
    from dataclasses import replace

    from quill.core.capture_source_effects import SourceEffects

    with_microphone(capture)
    strong = replace(SourceEffects().with_compression("strong"), deesser=True, bass_cut=True)
    capture._set_source_effects("microphone", strong)
    request = capture._request()
    assert request.microphone_processing.compressor
    assert request.microphone_processing.ratio == 6.0
    assert request.microphone_filters and request.microphone_filters[0].startswith("deesser")
    saved = json.loads(capture._mic_sound_path.read_text(encoding="utf-8"))
    assert saved["ratio"] == 6.0 and saved["high_pass"] is True


def test_the_effects_window_offers_presets_and_numbers(capture, monkeypatch):
    import wx

    from quill.apps import capture_mix_list

    include(capture, 1)
    select(capture, "reader-jaws")
    seen = {}

    def show(dialog, title):
        seen["title"] = title
        dialog.compression.SetSelection(2)  # Voice
        dialog._compression_chosen()
        assert dialog.threshold.IsEnabled() and dialog.threshold.GetValue() == -18.0
        dialog.ratio.SetValue(4.0)
        dialog._show_compression(typed=True)
        assert dialog.compression.GetStringSelection() == "Custom"
        dialog.eq.SetSelection(2)  # Podcast voice
        dialog.gate.SetValue(True)
        return wx.ID_OK

    monkeypatch.setattr(capture, "_show_modal_dialog", show)
    assert capture_mix_list  # the dialog is reached from the list's own module
    capture._edit_mix_effects()
    assert seen["title"] == "Effects for JAWS"
    effects = capture._effects_for("reader-jaws", "JAWS", reader())
    assert (effects.ratio, effects.eq, effects.gate, effects.compression) == (
        4.0,
        "podcast",
        True,
        "custom",
    )


def test_cancelling_the_effects_window_changes_nothing(capture, monkeypatch):
    import wx

    include(capture, 0)
    select(capture, "app-10")
    monkeypatch.setattr(capture, "_show_modal_dialog", lambda dialog, title: wx.ID_CANCEL)
    before = capture._request()
    capture._edit_mix_effects()
    assert capture._request() == before


# -- from the accessibility review -------------------------------------------------


def test_arrowing_the_track_box_changes_nothing_until_it_settles(capture, monkeypatch):
    import wx

    include(capture, 0)
    select(capture, "app-10")
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: capture.mix_track))
    capture.mix_track.SetSelection(3)  # Track 3, arrowed to
    capture._mix_track_event(wx.CommandEvent())
    assert capture._capture_tracks == "mix"  # nothing yet
    capture._mix_track_settled()  # the box closed, or focus left it
    assert capture._capture_tracks == "both"
    assert capture._request().application_audio[0].track == 3
    select(capture, "app-10")
    assert capture.mix_track.GetString(0) == "Mixed track only, no track files"
    capture._set_source_track("app-10", 0)  # the way back is always there
    assert capture._capture_tracks == "mix"


def test_a_level_keeps_the_number_typed(capture):
    include(capture, 0)
    select(capture, "app-10")
    for percent in (185, 190, 187, 125):
        capture.mix_level.SetValue(percent)
        capture._mix_level_changed(percent)
        assert capture.mix_level.GetValue() == percent


def test_other_level_on_what_to_record_lands_on_that_source(capture):
    include(capture, 0, 1)
    select(capture, "app-10")
    capture._reveal_mix(1, "level")  # JAWS's row, Other level…
    assert capture._mix_selected_id() == "reader-jaws"
    assert capture._captions[capture.mix_level].GetLabel() == "&Level for JAWS, percent"


def test_removing_a_source_selects_its_neighbour_and_the_empty_line_says_why(capture):
    with_microphone(capture)
    include(capture, 0, 1)
    select(capture, "app-10")
    capture._remove_from_recording("app-10")
    assert capture._mix_selected_id() == "reader-jaws"
    capture.system_audio.SetValue(True)
    capture._show_selection()
    assert texts(capture)[0].startswith("All system audio is recorded as one source")


def test_an_ampersand_in_a_name_is_not_an_access_key(capture):
    from quill.ui.spoken_name import spoken_name

    capture._app_rows_refreshed([app(10, "Zoom"), reader(), app(40, "Q&A")], set())
    include(capture, 2)
    select(capture, "app-40")
    assert capture._captions[capture.mix_level].GetLabel() == "&Level for Q&&A, percent"
    assert spoken_name(capture.mix_level) == "Level for Q&A, percent"


def test_custom_compression_comes_back_after_arrowing_the_presets(capture):
    from dataclasses import replace

    from quill.apps.capture_effects import EffectsDialog
    from quill.core.capture_source_effects import SourceEffects

    mine = replace(SourceEffects().with_compression("voice"), ratio=7.0)
    dialog = EffectsDialog(capture.frame, "Zoom", mine)
    try:
        assert dialog.compression.GetStringSelection() == "Custom"
        assert dialog.compression.GetCount() == 5
        for index in (1, 3, 4):  # Gentle, Strong, then Custom again
            dialog.compression.SetSelection(index)
            dialog._compression_chosen()
        assert dialog.compression.GetCount() == 5  # never rebuilt under the reader
        assert dialog.value().ratio == 7.0 and dialog.value().compression == "custom"
    finally:
        dialog.Destroy()
