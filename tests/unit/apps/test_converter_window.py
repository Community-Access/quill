"""Quill Converter's window, driven: queue, choices, effects, report, keys.

The window registers a tray icon and the global show/hide hotkey, which is why
the module is ``machine_global`` (tests/conftest.py groups those on one worker).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

#: Serialized onto one worker under ``-n --dist loadgroup``: this file builds a
#: real Quill Converter window, which registers the system-wide show/hide hotkey
#: (RegisterHotKey is per-desktop, not per-process) and a tray icon.
#: See ``pytest_collection_modifyitems`` in ``tests/conftest.py``.
pytestmark = pytest.mark.machine_global


@pytest.fixture()
def converter(wx_app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from quill.apps import converter as app
    from quill.core import converter_settings

    monkeypatch.setattr(
        converter_settings, "settings_path", lambda _d=None: tmp_path / "converter.json"
    )
    monkeypatch.setattr(app, "_find_ffmpeg", lambda: None)  # formats list: WAV only
    frame = app.QuillConverterFrame()
    frame._formats  # noqa: B018 - constructed
    said: list[str] = []
    boxes: list[str] = []
    monkeypatch.setattr(frame, "_announce", lambda text, **_k: said.append(text))
    monkeypatch.setattr(frame, "_show_message_box", lambda text, *_a, **_k: boxes.append(text))
    frame.said, frame.boxes = said, boxes
    yield frame
    frame._ipc_timer.Stop()
    frame._remove_tray_icon()
    frame.frame.Destroy()
    wx_app.Yield()


def _files(tmp_path: Path, *names: str) -> list[Path]:
    paths = []
    for name in names:
        path = tmp_path / name
        path.write_bytes(b"x")
        paths.append(path)
    return paths


def test_menu_order_and_auphonic_routes(converter):
    bar = converter.frame.GetMenuBar()
    names = [bar.GetMenuLabelText(index) for index in range(bar.GetMenuCount())]
    assert names == ["File", "Edit", "View", "Queue", "Convert", "Auphonic", "AI", "Window", "Help"]

    def rows(name):
        menu = bar.GetMenu(names.index(name))
        return {
            item.GetItemLabelText(): item.GetItemLabel().partition("\t")[2]
            for item in menu.GetMenuItems()
            if not item.IsSeparator()
        }

    assert rows("Edit")["Paste Files"] == "Ctrl+V"
    assert "Paste Files" not in rows("File")
    for label, shortcut in {
        "Process with Auphonic...": "Ctrl+Shift+A",
        "Auphonic Work Waiting...": "Ctrl+Alt+A",
        "Auphonic Production History...": "Ctrl+Alt+H",
        "Auphonic Account...": "Ctrl+Alt+Shift+A",
    }.items():
        assert rows("Auphonic")[label] == shortcut
        assert label not in rows("Convert")


def test_ai_picture_approval_review_and_selection(converter, tmp_path, monkeypatch):
    from types import SimpleNamespace

    import wx

    from quill.apps.converter_picture_video import _create_picture
    from quill.core.ai import picture_maker, vision
    from quill.ui import wordpress_picture_ai

    picture = tmp_path / "cover.png"
    settings = SimpleNamespace(provider="openai", host="", model="")
    connection = picture_maker.PictureConnection("OpenAI", "openai", "secret", settings)
    monkeypatch.setattr(converter, "_ai_switched_on", lambda: True)
    monkeypatch.setattr(converter, "_ai_ready", lambda: True)
    monkeypatch.setattr(wordpress_picture_ai, "own_key_provider", lambda _host: "openai")
    monkeypatch.setattr(picture_maker, "picture_connection", lambda **_kw: connection)
    approvals = []
    monkeypatch.setattr(
        converter,
        "_show_message_box",
        lambda text, *_a, **_kw: approvals.append(text) or wx.YES,
    )
    reviewed = []

    def describe(settings, key, path, *, prompt):
        reviewed.append((settings, key, path, prompt))
        return ("It says hello" if prompt == "What text appears?" else "A blue cover", None)

    monkeypatch.setattr(vision, "describe_image", describe)

    def make(_connection, turns, _size, _folder, *, describe):
        text, _error = describe(picture, "review the requested blue cover")
        return SimpleNamespace(path=picture, description=text)

    monkeypatch.setattr(picture_maker, "make_picture", make)
    tokens = []

    def submit(_name, work, *, on_success, on_failure, ui_lifetime):
        tokens.append(ui_lifetime)
        on_success("test", work())

    monkeypatch.setattr(converter._task_manager, "submit", submit)

    def show(dialog, _title):
        dialog.words.SetValue("A blue cover")
        dialog._on_make(None)
        assert dialog.description.GetValue() == "A blue cover"
        dialog.words.SetValue("What text appears?")
        dialog._on_question(None)
        assert "It says hello" in dialog.description.GetValue()
        monkeypatch.setattr(dialog, "EndModal", lambda _result: None)
        dialog._on_video(None)
        return wx.ID_CANCEL

    monkeypatch.setattr(converter, "_show_modal_dialog", show)
    assert _create_picture(converter, converter.frame) == str(picture)
    assert reviewed == [
        (settings, "secret", picture, "review the requested blue cover"),
        (settings, "secret", picture, "What text appears?"),
    ]
    assert len(approvals) == 2 and all("audio" in text.lower() for text in approvals)
    assert "gpt-image-1" in approvals[0] and "OpenAI" in approvals[1]
    assert all(not token.is_alive for token in tokens)


def test_ai_picture_declined_and_safe_mode_send_nothing(converter, monkeypatch):
    from types import SimpleNamespace

    import wx

    from quill.apps.converter_picture_video import _create_picture
    from quill.core.ai import picture_maker
    from quill.ui import wordpress_picture_ai

    monkeypatch.setattr(converter, "_ai_switched_on", lambda: False)
    assert _create_picture(converter, converter.frame) is None
    monkeypatch.setattr(converter, "_ai_switched_on", lambda: True)
    monkeypatch.setattr(converter, "_ai_ready", lambda: True)
    monkeypatch.setattr(wordpress_picture_ai, "own_key_provider", lambda _host: "openai")
    monkeypatch.setattr(
        picture_maker,
        "picture_connection",
        lambda **_kw: picture_maker.PictureConnection(
            "OpenAI",
            "openai",
            "secret",
            SimpleNamespace(provider="openai", host="", model=""),
        ),
    )
    monkeypatch.setattr(converter, "_show_message_box", lambda *_a, **_kw: wx.NO)
    submitted = []
    monkeypatch.setattr(
        converter._task_manager, "submit", lambda *_a, **_kw: submitted.append(True)
    )

    def show(dialog, _title):
        dialog.words.SetValue("A cover")
        dialog._on_make(None)
        assert not dialog.video.IsEnabled()
        return wx.ID_CANCEL

    monkeypatch.setattr(converter, "_show_modal_dialog", show)
    assert _create_picture(converter, converter.frame) is None
    assert not submitted and "Nothing was sent." in converter.said


def test_add_paths_queues_media_and_says_what_was_left_out(converter, tmp_path: Path) -> None:
    song, clip, note, blob = _files(tmp_path, "song.mp3", "clip.mkv", "notes.txt", "data.xyz")
    converter.add_paths([song, clip, note, blob])
    assert [entry for entry, _root in converter._entries] == [song, clip]
    assert converter._list.GetCount() == 2
    said = converter.said[-1]
    assert "Added 2" in said and "1 not a media file" in said
    # A document Scribe takes is named, with where to convert it.
    assert "notes.txt is a document" in said and "Convert Documents with Scribe" in said
    converter.add_paths([song])  # a duplicate is queued once
    assert len(converter._entries) == 2


def test_move_remove_and_clear(converter, tmp_path: Path) -> None:
    a, b, c = _files(tmp_path, "a.mp3", "b.mp3", "c.mp3")
    converter.add_paths([a, b, c], announce=False)
    converter._list.SetSelection(2)
    converter.move_entry(-1)
    assert [e.name for e, _r in converter._entries] == ["a.mp3", "c.mp3", "b.mp3"]
    assert converter.said[-1] == "Moved to position 2 of 3."
    converter._on_remove(None)
    assert [e.name for e, _r in converter._entries] == ["a.mp3", "b.mp3"]
    converter.clear_queue()
    assert converter._entries == [] and converter.said[-1] == "Queue cleared."


def test_add_reorder_remove_and_clear_are_durable(converter, tmp_path: Path) -> None:
    from quill.core.converter_queue import ConverterQueueStore

    a, b = _files(tmp_path, "a.mp3", "b.mp3")
    folder = tmp_path / "album"
    folder.mkdir()
    converter.add_paths([a, folder, b], announce=False)
    converter._list.SetSelection(2)
    converter.move_entry(-2)
    converter._list.SetSelection(2)
    converter._on_remove(None)

    restored = ConverterQueueStore(tmp_path).load()
    assert [(entry.source, entry.root) for entry in restored] == [
        (b, None),
        (folder, folder),
    ]

    converter.clear_queue()
    assert ConverterQueueStore(tmp_path).load() == []


def test_launch_restores_missing_rows_without_starting_work(
    wx_app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.apps import converter as app
    from quill.core import converter_settings
    from quill.core.converter_queue import ConverterQueueEntry, ConverterQueueStore

    monkeypatch.setattr(
        converter_settings, "settings_path", lambda _d=None: tmp_path / "converter.json"
    )
    monkeypatch.setattr(app, "_find_ffmpeg", lambda: None)
    song = tmp_path / "gone.mp3"
    folder = tmp_path / "unplugged"
    song.write_bytes(b"audio")
    folder.mkdir()
    assert ConverterQueueStore(tmp_path).save(
        lambda: [ConverterQueueEntry(song), ConverterQueueEntry(folder, folder)]
    )
    song.unlink()
    folder.rmdir()

    frame = app.QuillConverterFrame(safe_mode=True)
    try:
        assert not frame._busy
        assert frame._list.GetCount() == 2
        assert frame._list.GetString(0) == "gone.mp3 (missing)"
        assert frame._list.GetString(1) == "unplugged (folder, missing)"
        from quill.apps.converter_row_help import describe_selected_row

        frame._list.SetSelection(0)
        assert describe_selected_row(frame).startswith("This queued file is missing.")
        frame._on_remove(None)
        assert len(ConverterQueueStore(tmp_path).load()) == 1
    finally:
        frame._ipc_timer.Stop()
        frame._remove_tray_icon()
        frame.frame.Destroy()
        wx_app.Yield()


def test_convert_with_an_empty_queue_explains(converter) -> None:
    converter.convert_or_stop()
    assert converter.boxes == ["Add some files or a folder first."]


def test_convert_without_ffmpeg_points_at_the_repair(
    converter, tmp_path: Path, monkeypatch
) -> None:
    import quill.core.speech.ffmpeg as ff

    monkeypatch.setattr(ff, "find_ffmpeg", lambda: None)
    converter.add_paths(_files(tmp_path, "a.mp3"), announce=False)
    converter.convert_or_stop()
    assert "Get FFmpeg" in converter.boxes[-1]


def test_effects_and_keep_part_reach_the_spec(converter) -> None:
    from quill.core.audio.dsp import DspOptions

    converter._effect.SetSelection(converter._effect_ids.index("podcast"))
    spec = converter.current_spec()
    assert any(f.startswith("loudnorm=I=-16") for f in spec.filters)
    converter._settings.custom_effects = DspOptions(bass_boost=True)
    converter._settings.start_s, converter._settings.end_s = 3.0, 9.0
    converter._effect.SetSelection(converter._effect_ids.index("custom"))
    spec = converter.current_spec()
    assert "bass=g=6:f=100" in spec.filters and (spec.start_s, spec.end_s) == (3.0, 9.0)
    assert "custom effects (bass boost)" in converter.describe_choices()
    assert "keeping 3 seconds to 9" in converter.describe_choices()


def test_choices_are_remembered(converter, tmp_path: Path) -> None:
    from quill.core import converter_settings

    converter._effect.SetSelection(converter._effect_ids.index("night"))
    converter._dest.SetValue(str(tmp_path / "out"))
    converter._remember()
    saved = converter_settings.ConverterSettings.from_json(
        __import__("json").loads((tmp_path / "converter.json").read_text(encoding="utf-8"))
    )
    assert saved.effect == "night" and saved.dest_dir == str(tmp_path / "out")


def test_report_lists_failures_with_reasons(converter, tmp_path: Path) -> None:
    from quill.core.audio.convert import BatchResult, ConversionJob, ConversionSpec, JobResult

    job = ConversionJob(tmp_path / "a.mp3", tmp_path / "out" / "a.wav", ConversionSpec(fmt="wav"))
    result = BatchResult(results=[JobResult(job=job, ok=False, error="The output drive is full.")])
    converter.add_paths(_files(tmp_path, "a.mp3"), announce=False)
    converter._busy = True
    converter._finish_batch(result, 1, tmp_path / "out", "", 2.0)
    assert not converter._busy
    assert "Press Ctrl+R for the report." in converter.said[-1]
    assert (
        "FAILED" in converter._last_report and "The output drive is full." in converter._last_report
    )


def test_report_keeps_the_note_on_a_converted_file(converter, tmp_path: Path) -> None:
    from quill.core.audio.convert import BatchResult, ConversionJob, ConversionSpec, JobResult

    job = ConversionJob(tmp_path / "a.wav", tmp_path / "out" / "a.ogg", ConversionSpec(fmt="ogg"))
    note = "3 chapters are in a.cue beside it."
    result = BatchResult(results=[JobResult(job=job, ok=True, error=note)])
    converter.add_paths(_files(tmp_path, "a.wav"), announce=False)
    converter._finish_batch(result, 1, tmp_path / "out", "", 1.0)
    assert f"Converted: {tmp_path / 'a.wav'} -> a.ogg\n  Note: {note}" in converter._last_report


def test_a_download_converts_into_downloads_not_the_temp_folder(
    converter, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import tempfile

    temp = tmp_path / "temp"
    (temp / "dl").mkdir(parents=True)
    monkeypatch.setattr(tempfile, "gettempdir", lambda: str(temp))
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path / "home"))
    converter._dest.SetValue("")
    converter._entries = [(temp / "dl" / "talk.m4a", None)]
    assert converter._destination() == tmp_path / "home" / "Downloads" / "Converted"
    converter._entries = [(tmp_path / "music" / "song.wav", None)]
    assert converter._destination() == tmp_path / "music" / "Converted"


def test_the_progress_bar_follows_the_work_and_empties_after(converter) -> None:
    converter._note_progress("Converting a.wav: 42 percent", 420, 1000)
    assert converter._progress.GetValue() == 420
    converter._end_work()
    assert converter._progress.GetValue() == 0


def test_every_menu_item_names_a_key_and_no_key_is_claimed_twice(converter) -> None:
    from quill.apps.converter_menu import shortcut_list

    text = shortcut_list(converter.frame.GetMenuBar())
    keys = [
        line.rsplit(": ", 1)[1]
        for line in text.splitlines()
        if line.startswith("  ") and ": " in line
    ]
    assert len(keys) == len(set(keys)), keys
    for wanted in (
        "Ctrl+Enter",
        "Ctrl+P",
        "Ctrl+Shift+P",
        "Ctrl+J",
        "Alt+Enter",
        "Ctrl+Alt+F2",
        "Ctrl+F1",
    ):
        assert wanted in keys, wanted


def test_main_window_access_keys_are_unique_and_leave_the_menu_bar_alone(converter) -> None:
    """Alt+F must open the File menu, not jump to a control (reported 2026-09-27:
    "the converter doesn't let me see the menu bar")."""
    letters = []
    for child in converter._main_panel.GetChildren():
        label = child.GetLabel() if hasattr(child, "GetLabel") else ""
        if "&" in label:
            letters.append(label[label.index("&") + 1].lower())
    assert len(letters) == len(set(letters)), letters
    bar = converter.frame.GetMenuBar()
    menu_letters = set()
    for index in range(bar.GetMenuCount()):
        title = bar.GetMenuLabel(index)
        assert "&" in title, title
        menu_letters.add(title[title.index("&") + 1].lower())
    assert len(menu_letters) == bar.GetMenuCount()
    assert not menu_letters & set(letters), sorted(menu_letters & set(letters))


def test_custom_effects_dialog_round_trips(converter) -> None:
    from quill.core.audio.dsp import DspOptions
    from quill.ui.converter_dialogs import ConverterEffectsDialog

    dialog = ConverterEffectsDialog(
        converter.frame, DspOptions(deesser=True, loudness="audiobook"), start_s=2.0, end_s=1.0
    )
    try:
        dsp, start, end = dialog.result()
        assert dsp.deesser and dsp.loudness == "audiobook" and not dsp.bass_boost
        assert (start, end) == (2.0, 0.0)  # an end before the start means "to the end"
        dialog._boxes["bass_boost"].SetValue(True)
        assert dialog.result()[0].bass_boost
    finally:
        dialog.Destroy()


def test_custom_effects_dialog_accepts_custom_loudness_values(converter) -> None:
    from types import SimpleNamespace

    from quill.core.audio.dsp import DspOptions, loudness_choices
    from quill.ui.converter_dialogs import ConverterEffectsDialog

    dialog = ConverterEffectsDialog(converter.frame, DspOptions(), start_s=0.0, end_s=0.0)
    try:
        values = [value for value, _label in loudness_choices()]
        dialog._loudness.SetSelection(values.index("custom"))
        dialog._on_loudness_changed(SimpleNamespace(Skip=lambda: None))
        assert dialog._loudness_target.IsEnabled()
        dialog._loudness_target.SetValue(-18.7)
        dialog._peak_ceiling.SetValue(-2.3)
        dialog._on_peak_ceiling_changed(SimpleNamespace(Skip=lambda: None))
        dsp = dialog.result()[0]
        assert dsp.loudness == "custom"
        assert dsp.loudness_target_lufs == -18.7
        assert dsp.loudness_peak_db == -2.3
    finally:
        dialog.Destroy()


def test_view_advanced_options_shows_the_settings_in_the_main_window(converter) -> None:
    from quill.core.audio.convert import Channels

    assert not converter._main_sizer.IsShown(converter._advanced_box)
    converter.set_advanced_visible(True)
    assert converter._main_sizer.IsShown(converter._advanced_box)
    assert converter._settings.show_advanced is True
    ctrl, table = converter._advanced_choices["adv_channels"]
    ctrl.SetSelection([value for value, _t in table].index(Channels.MONO))
    rate_ctrl, rate_table = converter._advanced_choices["adv_rate"]
    rate_ctrl.SetSelection([value for value, _t in rate_table].index("16000"))
    spec = converter.current_spec()
    assert spec.channels is Channels.MONO and spec.sample_rate == 16000
    converter.set_advanced_visible(False)
    assert not converter._main_sizer.IsShown(converter._advanced_box)


def test_advanced_choices_offer_high_quality_and_explain_depth(converter) -> None:
    from quill.core.audio.convert import ConversionSpec
    from quill.ui.audio_studio.convert_request import apply_advanced, parse_depth_choice

    converter.set_advanced_visible(True)
    bitrate, bitrate_table = converter._advanced_choices["adv_bitrate"]
    rate, rate_table = converter._advanced_choices["adv_rate"]
    depth, depth_table = converter._advanced_choices["adv_depth"]
    bitrate.SetSelection([value for value, _ in bitrate_table].index("160"))
    rate.SetSelection([value for value, _ in rate_table].index("96000"))
    depth.SetSelection([value for value, _ in depth_table].index("32"))
    spec = converter.current_spec()
    assert (spec.bitrate_kbps, spec.sample_rate, spec.bit_depth) == (160, 96000, 32)
    assert "may reduce the source depth" in depth.GetHelpText()
    assert "AIFF and AU" in depth.GetHelpText()
    assert "nearest supported rate" in rate.GetHelpText()
    depth.SetSelection([value for value, _ in depth_table].index("32f"))
    spec = converter.current_spec()
    assert (spec.bit_depth, spec.pcm_encoding) == (32, "32f")
    assert "processing headroom" in depth.GetHelpText()
    depth.SetSelection([value for value, _ in depth_table].index("source"))
    assert converter.current_spec().pcm_encoding == "source"
    assert "otherwise the file fails" in depth.GetHelpText()
    bits, encoding = parse_depth_choice("source")
    matched = apply_advanced(
        ConversionSpec(fmt="wav", bit_depth=24), bit_depth=bits, pcm_encoding=encoding
    )
    assert matched.bit_depth is None and matched.pcm_encoding == "source"


def test_local_preset_dialogs_round_trip_and_keep_output_folder(
    converter, tmp_path: Path, monkeypatch
) -> None:
    import wx

    from quill.apps import converter_presets
    from quill.core.converter_presets import PresetStore

    converter._dest.SetValue(str(tmp_path / "output"))
    depth, table = converter._advanced_choices["adv_depth"]
    depth.SetSelection([value for value, _ in table].index("32f"))

    def show(dialog, title):
        if title == "Save conversion preset":
            dialog.SetValue("Editing master")
        else:
            dialog.SetSelection(0)
        return wx.ID_OK

    monkeypatch.setattr(converter, "_show_modal_dialog", show)
    converter_presets.save(converter)
    assert converter.said[-1] == "Conversion preset Editing master saved."
    assert PresetStore(tmp_path).load()[0].settings["adv_depth"] == "32f"
    depth.SetSelection(0)
    converter._dest.SetValue(str(tmp_path / "another output"))
    converter_presets.load(converter)
    assert converter.current_spec().pcm_encoding == "32f"
    assert converter._dest.GetValue() == str(tmp_path / "another output")
    assert "Editing master loaded" in converter.said[-1]

    monkeypatch.setattr(converter, "_show_message_box", lambda *_args: wx.NO)
    converter_presets.delete(converter)
    assert len(PresetStore(tmp_path).load()) == 1
    monkeypatch.setattr(converter, "_show_message_box", lambda *_args: wx.YES)
    converter_presets.delete(converter)
    assert PresetStore(tmp_path).load() == []


def test_unavailable_saved_format_does_not_change_choices(converter, tmp_path: Path) -> None:
    from quill.apps.converter_presets import _restore
    from quill.core.converter_presets import PresetStore
    from quill.core.converter_settings import ConverterSettings

    store = PresetStore(tmp_path)
    store.save("Needs MP3", ConverterSettings(fmt="mp3"))
    before = converter.current_spec()
    with pytest.raises(ValueError, match="not available"):
        _restore(converter, store.load()[0])
    assert converter.current_spec() == before


def test_cancel_save_preset_does_not_create_a_store(converter, tmp_path: Path, monkeypatch) -> None:
    import wx

    from quill.apps import converter_presets

    monkeypatch.setattr(converter, "_show_modal_dialog", lambda *_args: wx.ID_CANCEL)
    converter_presets.save(converter)
    assert not (tmp_path / "converter-presets.json").exists()


def test_the_view_menu_holds_advanced_options(converter) -> None:
    bar = converter.frame.GetMenuBar()
    titles = [bar.GetMenuLabelText(i) for i in range(bar.GetMenuCount())]
    assert titles[:5] == ["File", "Edit", "View", "Queue", "Convert"]
    view = bar.GetMenu(2)
    item = view.GetMenuItems()[0]
    assert item.IsCheckable() and item.GetItemLabel().endswith("\tCtrl+Alt+V")


def test_picture_video_uses_selected_sound_and_the_output_folder(
    converter, tmp_path, monkeypatch, wx_call_after
) -> None:
    from types import SimpleNamespace

    import wx
    from PIL import Image

    from quill.apps import converter_picture_video
    from quill.platform.windows import picture_video_maker

    sound = _files(tmp_path, "talk.wav")[0]
    picture = tmp_path / "cover.png"
    Image.new("RGB", (20, 20)).save(picture)
    converter.add_paths([sound])
    converter._list.SetSelection(0)
    converter._dest.SetValue(str(tmp_path / "output"))
    monkeypatch.setattr(converter, "_ffmpeg", lambda: "ffmpeg")

    def show(dialog, _title):
        assert dialog.sound.GetValue() == str(sound)
        assert not dialog.description.IsShown()
        dialog.picture.SetValue(str(picture))
        return wx.ID_OK

    monkeypatch.setattr(converter, "_show_modal_dialog", show)
    seen = []

    def make(_ffmpeg, plan, **kwargs):
        seen.append((plan, kwargs))
        kwargs["live_hooks"].on_fraction(0.5)
        return SimpleNamespace(state="Verified", sentence="Picture and sound checked.")

    monkeypatch.setattr(picture_video_maker, "make_picture_video", make)
    monkeypatch.setattr("quill.ui.outcome_report.keep_outcome", lambda *_a, **_k: None)
    wx_call_after(lambda fn, *args, **kwargs: fn(*args, **kwargs))

    class Inline:
        def __init__(self, target, **_kwargs):
            self.target = target

        def start(self):
            self.target()

    monkeypatch.setattr(converter_picture_video.threading, "Thread", Inline)
    converter_picture_video.open_dialog(converter)
    plan, options = seen[0]
    assert plan.sound == sound and plan.picture == picture
    assert plan.output == tmp_path / "output" / "talk - video.mp4"
    assert options["no_overwrite"] and not options["save_sidecars"]
    assert not converter._busy
    assert "50 percent" in converter.said
    assert "verified" in converter.said[-1] and str(plan.output) in converter.said[-1]


def test_stopping_picture_video_cancels_the_encoder(
    converter, tmp_path, monkeypatch, wx_call_after
) -> None:
    import wx
    from PIL import Image

    from quill.apps import converter_picture_video
    from quill.core.demo_recording import DemoRecordingError
    from quill.platform.windows import picture_video_maker

    sound = _files(tmp_path, "talk.wav")[0]
    picture = tmp_path / "cover.png"
    Image.new("RGB", (20, 20)).save(picture)
    converter.add_paths([sound])
    converter._list.SetSelection(0)
    monkeypatch.setattr(converter, "_ffmpeg", lambda: "ffmpeg")

    def show(dialog, _title):
        dialog.picture.SetValue(str(picture))
        return wx.ID_OK

    def make(_ffmpeg, _plan, **kwargs):
        converter.stop_work()
        assert kwargs["live_hooks"].cancelled()
        raise DemoRecordingError("Making the video was stopped.")

    class Inline:
        def __init__(self, target, **_kwargs):
            self.target = target

        def start(self):
            self.target()

    monkeypatch.setattr(converter, "_show_modal_dialog", show)
    monkeypatch.setattr(picture_video_maker, "make_picture_video", make)
    monkeypatch.setattr("quill.ui.outcome_report.keep_outcome", lambda *_a, **_k: None)
    monkeypatch.setattr(converter_picture_video.threading, "Thread", Inline)
    wx_call_after(lambda fn, *args, **kwargs: fn(*args, **kwargs))
    converter_picture_video.open_dialog(converter)
    assert not converter._busy
    assert "stopped" in converter._last_report
    assert sound.read_bytes() == b"x"


def test_ai_lives_only_in_the_ai_menu(converter) -> None:
    """Quill Converter had no AI (owner decision, 2026-10-05) until codex.md
    Phase 3 (2026-11-01) gave it one AI menu. Find a Setting or Command lists
    exactly the menu bar's rows, so one walk covers both; a shared menu that
    grows an AI row anywhere else would show up here first."""
    import re

    from quill.ui.menu_palette import menu_rows

    rows = menu_rows(converter.frame.GetMenuBar())
    assert rows
    ai = re.compile(r"\bAI\b|ChatGPT|OpenAI|Copilot|Claude|Gemini|Assistant|API key", re.I)
    found = [row.spoken() for row in rows if ai.search(f"{row.path} {row.label}")]
    assert found
    # The AI menu, or its Accounts and Usage submenu (quill/core/ai/ai_menu_layout.py).
    assert all(re.search(r" -- AI\b", row) for row in found), found
    assert [row.path for row in rows if "Release Channel" in row.label] == ["Help"]


def test_the_chapters_choice_reaches_the_spec_and_the_summary(converter) -> None:
    converter._chapters.SetSelection(converter._chapter_ids.index("every-30"))
    assert converter.current_spec().chapter_source == "every-30"
    assert "a chapter every 30 minutes" in converter.describe_choices()


def test_the_workbench_explains_other_formats(converter, tmp_path: Path) -> None:
    converter.add_paths(_files(tmp_path, "talk.wav"), announce=False)
    converter.open_chapter_workbench()
    assert "talk.chapters.txt" in converter.boxes[-1]


def test_edit_tags_opens_the_shared_tag_editor_for_mp3_and_m4b(
    converter, tmp_path, monkeypatch
) -> None:
    import quill.ui.audio_studio.tag_editor as tag_editor

    opened: list[Path] = []
    monkeypatch.setattr(tag_editor, "open_tags_in_editor", lambda _host, path: opened.append(path))
    book, talk = _files(tmp_path, "book.m4b", "talk.flac")
    converter.add_paths([book, talk], announce=False)
    converter._list.SetSelection(0)
    converter.edit_tags()
    assert opened == [book]
    converter._list.SetSelection(1)
    converter.edit_tags()
    assert opened == [book]  # a FLAC is refused, never given an ID3 block
    assert "MP3, M4A, M4B and MP4" in converter.boxes[-1]


def test_edit_tags_is_on_the_queue_menu(converter) -> None:
    bar = converter.frame.GetMenuBar()
    queue = bar.GetMenu(3)
    labels = [item.GetItemLabel() for item in queue.GetMenuItems()]
    assert "Edit &Tags...	Ctrl+T" in labels


# -- Convert from URL: playlists and channels ---------------------------------


def _channel_info():
    from quill.core.audio.url_collections import LinkInfo

    return LinkInfo(
        url="https://www.youtube.com/@x",
        kind="channel",
        title="X",
        sections=(
            ("Videos", "https://www.youtube.com/channel/UCx/videos"),
            ("Shorts", "https://www.youtube.com/channel/UCx/shorts"),
        ),
    )


def test_a_single_video_link_takes_the_one_video_path(
    converter, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.audio.url_collections import LinkInfo
    from quill.ui.audio_studio import convert_audio_dialog

    fetched: list[str] = []
    monkeypatch.setattr(
        convert_audio_dialog, "_download_then_convert", lambda _host, url: fetched.append(url)
    )
    converter._link_read("https://youtu.be/a", LinkInfo("https://youtu.be/a", "video", "A"))
    assert fetched == ["https://youtu.be/a"]


def test_the_channel_dialog_reads_back_a_choice(converter) -> None:
    from quill.ui.converter_dialogs import ConverterLinkDialog

    dialog = ConverterLinkDialog(converter.frame, _channel_info())
    try:
        dialog._section.SetSelection(1)
        dialog._since.SetSelection(2)  # the past month
        choice = dialog.result()
    finally:
        dialog.Destroy()
    assert choice.url == "https://www.youtube.com/channel/UCx/shorts"
    assert (choice.title, choice.is_channel, choice.newest, choice.within_days) == (
        "X - Shorts",
        True,
        25,
        31,
    )
    assert choice.only_new is True


def test_a_video_inside_a_playlist_can_be_taken_alone(converter) -> None:
    from quill.core.audio.url_collections import LinkInfo
    from quill.ui.converter_dialogs import ConverterLinkDialog

    info = LinkInfo("https://y/watch?v=a&list=P", "playlist", "Talks", 9, "Talk 3")
    dialog = ConverterLinkDialog(converter.frame, info)
    try:
        assert dialog.result().newest is None  # the whole playlist by default
        dialog._scope.SetSelection(0)
        assert dialog.result() == "video"
    finally:
        dialog.Destroy()


def test_a_cancelled_question_downloads_nothing(converter, monkeypatch) -> None:
    from quill.ui import converter_dialogs

    monkeypatch.setattr(converter_dialogs, "ask_what_to_download", lambda _h, _i: None)
    started: list[object] = []
    monkeypatch.setattr(converter, "_download_collection", started.append)
    converter._link_read("https://www.youtube.com/@x", _channel_info())
    assert started == []


def test_a_finished_download_fills_the_queue_and_the_report(converter, tmp_path: Path) -> None:
    from quill.core.audio.url_collections import CollectionChoice, CollectionResult

    folder = tmp_path / "quill-url-list-abc" / "Talks"
    folder.mkdir(parents=True)
    files = _files(folder, "001 - One.webm", "002 - Two.webm")
    result = CollectionResult(folder=folder, files=files, failed=["zzz: Video unavailable"])
    converter._busy = True
    converter._collection_done(CollectionChoice(url="u", title="Talks"), result)
    assert not converter._busy
    assert [path for path, _root in converter._entries] == files
    assert converter.said[-1] == (
        "Downloaded 2 files from Talks into the queue. 1 could not be downloaded; "
        "Ctrl+R lists them."
    )
    assert "FAILED: zzz: Video unavailable" in converter._last_report


def test_a_downloaded_playlist_converts_into_its_own_folder(
    converter, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import tempfile

    temp = tmp_path / "temp"
    monkeypatch.setattr(tempfile, "gettempdir", lambda: str(temp))
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path / "home"))
    converter._dest.SetValue("")
    converter._entries = [(temp / "quill-url-list-abc" / "Talks" / "001 - One.webm", None)]
    assert converter._destination() == tmp_path / "home" / "Downloads" / "Converted" / "Talks"


# -- one job at a time, previews, and the close (converter_lifecycle) -----------------


class _CloseEvent:
    def __init__(self) -> None:
        self.vetoed = self.skipped = False

    def CanVeto(self) -> bool:  # noqa: N802 - wx's name
        return True

    def Veto(self) -> None:  # noqa: N802
        self.vetoed = True

    def Skip(self) -> None:  # noqa: N802
        self.skipped = True


def test_a_link_being_read_is_a_job_convert_waits_for(converter, monkeypatch) -> None:
    from quill.apps import converter_lifecycle

    started: list[object] = []
    monkeypatch.setattr(
        converter_lifecycle.threading,
        "Thread",
        lambda target, **_k: type("T", (), {"start": lambda self: started.append(target)})(),
    )
    done: list[object] = []
    converter._run_background_task(
        "Reading the link", lambda _p: "info", done.append, exclusive=True
    )
    assert converter._busy and len(started) == 1
    converter.convert_or_stop()  # while busy, Ctrl+Enter is Stop
    assert converter.said[-1] == "Reading the link cannot be stopped; it ends on its own."
    converter._run_background_task(
        "Checking the files for Auphonic", lambda _p: 0, done.append, exclusive=True
    )
    assert converter.said[-1] == "A job is already running." and len(started) == 1
    converter._finish_task("Reading the link", None, "info", done.append, True)
    assert not converter._busy and done == ["info"]
    converter._run_background_task("Proposing titles", lambda _p: 0, done.append)
    assert not converter._busy  # the Chapter Workbench's helpers are not jobs


def test_a_stopped_preview_never_plays_and_its_file_is_removed(
    converter, tmp_path: Path, monkeypatch
) -> None:
    import os
    import tempfile
    import winsound

    from quill.apps import converter_lifecycle

    monkeypatch.setattr(tempfile, "gettempdir", lambda: str(tmp_path))
    jobs: list = []
    monkeypatch.setattr(converter_lifecycle, "_off_ui_thread", lambda w, d: jobs.append(d))
    played: list[object] = []
    monkeypatch.setattr(winsound, "PlaySound", lambda name, _flags: played.append(name))
    monkeypatch.setattr(converter_lifecycle.wx, "CallLater", lambda *_a: None)
    import quill.core.speech.ffmpeg as ff

    monkeypatch.setattr(ff, "find_ffmpeg", lambda: "ffmpeg")
    (song,) = _files(tmp_path, "song.mp3")
    converter.add_paths([song], announce=False)
    converter.preview(original=True)  # preview 1
    converter.preview(original=True)  # again: stop (and number 2 orphans it)
    converter.preview(original=True)  # preview 3
    wavs = [tmp_path / f"quill-converter-preview-{os.getpid()}-{n}.wav" for n in (1, 3)]
    for wav in wavs:
        wav.write_bytes(b"RIFF")  # what render_preview would have written
    jobs[0](None, None)  # the stopped preview finishes rendering late
    assert played == [None] and not wavs[0].exists()  # not played, and removed
    jobs[1](None, None)
    assert played == [None, str(wavs[1])]
    converter._preview_ended(1)  # the first one's timer cannot end the second
    assert converter._previewing
    converter._preview_ended(converter._preview_number)
    assert not converter._previewing and not wavs[1].exists()


def test_closing_exits_and_removes_the_tray_icon_and_downloads(
    converter, tmp_path: Path, monkeypatch
) -> None:
    import threading

    from quill.core.audio.convert import CancelToken

    folder = tmp_path / "quill-url-list-x"
    (folder / "Talks").mkdir(parents=True)
    converter._download_folders = [folder]
    cancel = CancelToken()
    worker = threading.Thread(target=lambda: cancel_seen.append(cancel_wait()), daemon=True)
    cancel_seen: list[bool] = []

    def cancel_wait() -> bool:
        while not cancel.is_cancelled():
            threading.Event().wait(0.01)
        return True

    converter._cancel, converter._work_thread = cancel, worker
    worker.start()
    event = _CloseEvent()
    converter._on_converter_close(event)  # nothing is a job: closing exits, no question
    assert event.skipped and not event.vetoed
    assert cancel_seen == [True] and not worker.is_alive()  # stopped and waited for
    assert converter._tray_icon is None and not folder.exists()


def test_closing_during_a_conversion_asks_first(converter, monkeypatch) -> None:
    calls: list[object] = []
    monkeypatch.setattr(converter._wx, "CallAfter", lambda fn, *a: calls.append((fn, a)))
    converter._busy = True
    event = _CloseEvent()
    converter._on_converter_close(event)
    assert event.vetoed and not event.skipped and calls  # the question is deferred
    converter._closing_in_progress = False
    converter.boxes.clear()
    monkeypatch.setattr(converter, "_show_message_box", lambda *_a, **_k: 0)  # No
    assert converter._converter_close_confirm() is None
    converter._busy = False


def test_the_close_question_says_how_far_the_batch_got_and_what_stop_does(
    converter, monkeypatch
) -> None:
    """It said only "Converting 5 file(s) is still running" (FUX-05): not how many
    were done, nor that Stop removes the file being made and keeps the rest."""
    from quill.core.audio.convert_batch import CancelToken

    asked: list[str] = []
    monkeypatch.setattr(converter, "_show_message_box", lambda m, *_a, **_k: asked.append(m) or 0)
    converter._busy, converter._cancel = True, CancelToken()
    converter._background_label = ""
    converter._batch_counts = (3, 5)
    assert converter._converter_close_confirm() is None
    question = asked[-1]
    assert question.startswith("Converting 5 files: 3 finished, 2 left. Stop and exit?")
    assert "The 3 finished files are kept." in question
    assert "file being converted now is removed" in question
    assert "original files are not changed" in question
    converter._busy, converter._cancel, converter._batch_counts = False, None, None


def test_pandoc_stop_and_close_explain_cooperative_cancellation(converter, monkeypatch) -> None:
    from quill.apps.converter_local_documents import _CancellationEvent

    cancel = _CancellationEvent()
    cancel.set_batch_counts(2, 4)
    asked: list[str] = []
    monkeypatch.setattr(
        converter, "_show_message_box", lambda text, *_a, **_k: asked.append(text) or 0
    )
    converter._busy = True
    converter._cancel = cancel
    converter._background_label = "Converting documents locally"

    assert converter._converter_close_confirm() is None
    question = asked[-1]
    assert "Converting 4 files: 2 finished, 2 left." in question
    assert "cannot be interrupted" in question
    assert "waits for it to finish" in question
    assert "Files already saved are kept" in question
    assert "file being converted now is removed" not in question

    cancel.start_file()
    converter.stop_work()
    assert cancel.is_set()
    assert "cannot be interrupted once a run starts" in converter.said[-1]
    assert "Finished files stay saved" in converter.said[-1]
    converter._busy, converter._cancel, converter._batch_counts = False, None, None


def test_pandoc_shutdown_waits_for_worker_without_blocking_or_destroying_window(
    converter, monkeypatch
) -> None:
    import threading

    from quill.apps import converter_lifecycle
    from quill.apps.converter_local_documents import _CancellationEvent

    release = threading.Event()
    worker = threading.Thread(target=release.wait, daemon=True)
    worker.start()
    cancel = _CancellationEvent()
    converter._cancel = cancel
    converter._busy = True
    converter._background_label = "Converting documents locally"
    converter._work_thread = worker
    later: list[tuple[object, tuple[object, ...]]] = []
    monkeypatch.setattr(
        converter_lifecycle.wx,
        "CallLater",
        lambda _delay, callback, *args: later.append((callback, args)),
    )
    closed: list[bool] = []
    monkeypatch.setattr(converter.frame, "Close", lambda: closed.append(True))

    assert converter._converter_shutdown() is False
    assert cancel.is_set() and cancel.shutting_down
    assert worker.is_alive()
    assert not converter.frame.IsBeingDeleted()
    assert later and not closed

    release.set()
    worker.join(timeout=2)
    assert not worker.is_alive()
    callback, args = later[-1]
    callback(*args)
    assert converter._exit_requested
    assert not converter._converter_exit_waiting
    assert closed == [True]


def test_forced_close_requests_pandoc_stop_without_deferring(converter, monkeypatch) -> None:
    import threading

    from quill.apps import converter_lifecycle
    from quill.apps.converter_local_documents import _CancellationEvent

    release = threading.Event()
    worker = threading.Thread(target=release.wait, daemon=True)
    worker.start()
    cancel = _CancellationEvent()
    converter._cancel = cancel
    converter._busy = True
    converter._work_thread = worker
    monkeypatch.setattr(converter_lifecycle, "_STOP_WAIT_SECONDS", 0)

    class ForcedClose:
        skipped = False

        def CanVeto(self):
            return False

        def Skip(self):
            self.skipped = True

    event = ForcedClose()
    try:
        converter._on_converter_close(event)
        assert event.skipped
        assert cancel.shutting_down and cancel.is_set()
        assert not getattr(converter, "_converter_exit_waiting", False)
    finally:
        release.set()
        worker.join(timeout=2)


def test_a_running_batch_keeps_count_of_finished_files(
    converter, monkeypatch, tmp_path, wx_call_after
) -> None:
    """What the close question reads: kept up to date as files finish, cleared after."""
    from quill.apps import converter_actions
    from quill.core.audio.convert import BatchResult, ConversionJob

    seen: list[object] = []

    def batch(_ffmpeg, jobs, *, on_progress, **_kw):
        seen.append(converter._batch_counts)
        on_progress(1, len(jobs), jobs[0])
        seen.append(converter._batch_counts)
        return BatchResult(results=[])

    class Inline:
        def __init__(self, target, **_kw):
            self._target = target

        def start(self):
            self._target()

    monkeypatch.setattr(converter_actions, "run_conversion_batch", batch)
    monkeypatch.setattr(converter_actions.threading, "Thread", Inline)
    wx_call_after(lambda *_a, **_k: None)  # the result is not delivered here
    spec = converter.current_spec()
    jobs = [ConversionJob(tmp_path / f"{n}.wav", tmp_path / f"{n}.mp3", spec) for n in "ab"]
    converter._run_jobs("ffmpeg", jobs, "Converting 2 files", tmp_path, quiet=True)
    assert seen == [(0, 2), (1, 2)]
    converter._end_work()
    assert converter._batch_counts is None


def test_batch_reports_format_adjustments_once(
    converter, monkeypatch, tmp_path, wx_call_after
) -> None:
    from quill.apps import converter_actions
    from quill.core.audio.convert import BatchResult, ConversionJob, ConversionSpec, JobResult

    class Inline:
        def __init__(self, target, **_kw):
            self._target = target

        def start(self):
            self._target()

    monkeypatch.setattr(converter_actions.threading, "Thread", Inline)
    monkeypatch.setattr(
        converter_actions,
        "run_conversion_batch",
        lambda _ff, jobs, **_kw: BatchResult(
            results=[
                JobResult(
                    job,
                    True,
                    output_warnings=("a.mp3: encoder used 160 kbps instead of 320 kbps.",)
                    if job.source.name == "a.wav"
                    else (),
                )
                for job in jobs
            ]
        ),
    )
    wx_call_after(lambda fn, *args, **kwargs: fn(*args, **kwargs))
    spec = ConversionSpec(fmt="mp3", sample_rate=96000)
    jobs = [ConversionJob(tmp_path / f"{n}.wav", tmp_path / f"{n}.mp3", spec) for n in "ab"]
    jobs.append(
        ConversionJob(
            tmp_path / "c.mp4",
            tmp_path / "c.mkv",
            ConversionSpec(fmt="mkv", copy_video=True, bit_depth=24),
        )
    )
    converter._run_jobs("ffmpeg", jobs, "Converting", tmp_path, quiet=True)
    rate_note = "MP3 uses 48000 Hz instead of the requested 96000 Hz sample rate."
    for text in (converter.said[-1], converter._last_report):
        assert text.count(rate_note) == 1
        assert "a.mp3: encoder used 160 kbps instead of 320 kbps." in text
        assert "MKV does not use the requested bit depth" not in text
    assert not converter._busy


def test_a_side_job_still_says_what_runs() -> None:
    from quill.apps.converter_lifecycle import close_question

    assert close_question("Reading the link", None) == (
        "Reading the link is still running. Stop it and exit?"
    )
    assert "kept" not in close_question("x", (0, 1))
    assert close_question("x", (0, 1)).startswith("Converting 1 file: 0 finished, 1 left.")


# -- A choice that could not be saved is said, with a Retry (plan.md settings review) --
# converter_settings.save caught OSError and did nothing, so a locked or read-only
# converter.json produced no persistence outcome: the choice was gone after a
# restart with nothing said. Kept here rather than in a file of its own so the
# real window stays on the one machine_global file (test_parallel_grouping).


@pytest.fixture()
def outcomes():
    from quill.core import persistence_outcome

    heard: list = []
    stop = persistence_outcome.subscribe(heard.append)
    yield heard
    stop()


def _on_disk(tmp_path: Path):
    from quill.core import converter_settings

    raw = json.loads((tmp_path / "converter.json").read_text(encoding="utf-8"))
    return converter_settings.ConverterSettings.from_json(raw)


def test_a_locked_settings_file_is_reported_with_a_retry_and_never_claimed(
    converter, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, outcomes
) -> None:
    from quill.core import storage

    real_write = storage.write_json_atomic

    def locked(*_a, **_k):
        raise PermissionError(13, "locked")

    monkeypatch.setattr(storage, "write_json_atomic", locked)
    converter._effect.SetSelection(converter._effect_ids.index("night"))
    converter._on_choice_changed(type("E", (), {"Skip": lambda self: None})())
    failed = [o for o in outcomes if not o.ok]
    assert failed, "the failure reached nobody"
    assert "Converter" in failed[-1].what and failed[-1].retry is not None
    assert not any("saved" in text.lower() for text in converter.said)
    assert converter._effect_ids[converter._effect.GetSelection()] == "night"  # still in use
    # The listener changes another choice; then the disk comes back and Retry runs.
    converter._dest.SetValue(str(tmp_path / "out"))
    monkeypatch.setattr(storage, "write_json_atomic", real_write)
    converter._remember()  # the next change saves everything current
    failed[-1].retry()  # and a late Retry still writes what is current
    saved = _on_disk(tmp_path)
    assert saved.effect == "night" and saved.dest_dir == str(tmp_path / "out")


def test_save_says_whether_it_worked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core import converter_settings, storage

    settings = converter_settings.ConverterSettings(effect="night")
    assert converter_settings.save(settings, tmp_path) is True
    monkeypatch.setattr(
        storage, "write_json_atomic", lambda *_a, **_k: (_ for _ in ()).throw(OSError(28, "full"))
    )
    assert converter_settings.save(settings, tmp_path) is False


def test_a_queue_write_failure_keeps_rows_and_retries_current_order(
    converter, wx_app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, outcomes
) -> None:
    from quill.core import activity, storage
    from quill.core.converter_queue import ConverterQueueStore
    from quill.ui.activity_window import run_action

    real_write = storage.write_json_atomic
    monkeypatch.setattr(
        storage,
        "write_json_atomic",
        lambda *_a, **_k: (_ for _ in ()).throw(PermissionError(13, "locked")),
    )
    a, b = _files(tmp_path, "a.mp3", "b.mp3")
    converter.add_paths([a, b], announce=False)
    failed = [outcome for outcome in outcomes if not outcome.ok]
    assert failed and failed[0].what == "Quill Converter queue"
    assert converter._list.GetCount() == 2
    assert not any(message.startswith("Saved Quill Converter queue") for message in converter.said)
    wx_app.Yield()
    kept = next(
        result
        for result in reversed(activity.LOG.recent())
        if result.object_name == "Quill Converter queue"
    )
    assert kept.has("retry") and kept.has("open_folder")

    converter._list.SetSelection(1)
    converter.move_entry(-1)
    monkeypatch.setattr(storage, "write_json_atomic", real_write)
    assert run_action(kept, "retry") == "Saved Quill Converter queue."

    restored = ConverterQueueStore(tmp_path).load()
    assert [entry.source.name for entry in restored] == ["b.mp3", "a.mp3"]


# -- the actual result, said once and kept (FUX-04) -----------------------------------


def test_retry_in_activity_converts_only_what_the_batch_left(
    converter, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core import activity
    from quill.core.audio.convert import BatchResult, ConversionJob, ConversionSpec, JobResult
    from quill.ui.activity_window import run_action

    out = tmp_path / "out"
    jobs = [
        ConversionJob(tmp_path / f"{name}.wav", out / f"{name}.mp3", ConversionSpec(fmt="mp3"))
        for name in ("a", "b", "c")
    ]
    result = BatchResult(
        results=[
            JobResult(job=jobs[0], ok=True),
            JobResult(job=jobs[1], ok=False, error="bad header"),
            JobResult(job=jobs[2], ok=False, skipped=True),
        ],
        cancelled=True,
    )
    converter._finish_batch(result, 3, out, "", 1.0)
    said = converter.said[-1]
    assert said.startswith("Stopped. Converted 1 of 3 files into the folder out in ")
    assert "converts only the 2 files left" in said
    kept = activity.LOG.recent()[0]
    assert kept.summary == said and kept.has("retry")

    ran: list[list[str]] = []
    import quill.core.speech.ffmpeg as ff

    monkeypatch.setattr(ff, "find_ffmpeg", lambda: "ffmpeg")
    monkeypatch.setattr(
        converter,
        "_run_jobs",
        lambda _ff, todo, label, dest, **k: ran.append([j.source.name for j in todo]),
    )
    before = len(converter.said)
    assert run_action(kept, "retry") == (
        "Converting the 2 files left. Press Ctrl+Enter or the Stop button to stop."
    )
    assert ran == [["b.wav", "c.wav"]]  # a.wav, which worked, is not converted again
    assert len(converter.said) == before  # Activity says the start; nothing else does


def test_join_names_the_file_and_its_folder_and_keeps_it(converter, tmp_path: Path) -> None:
    from quill.core import activity

    made = tmp_path / "Books" / "book.m4b"
    converter._busy = True
    converter._finish_simple(
        "Joined 3 files into book.m4b in Books.", made.parent, action="Join", made=made
    )
    kept = activity.LOG.recent()[0]
    assert kept.action == "Join" and kept.has("open_folder") and not kept.is_problem


def test_help_reaches_activity_and_repeat_last_result(converter) -> None:
    bar = converter.frame.GetMenuBar()
    help_menu = bar.GetMenu(bar.FindMenu("Help"))
    labels = [item.GetItemLabel() for item in help_menu.GetMenuItems()]
    assert "Activit&y...\tShift+F9" in labels
    assert "Re&peat Last Result\tF9" in labels
