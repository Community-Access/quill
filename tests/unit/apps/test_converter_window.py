"""Quill Converter's window, driven: queue, choices, effects, report, keys.

The window registers a tray icon and the global show/hide hotkey, which is why
the module is ``machine_global`` (tests/conftest.py groups those on one worker).
"""

from __future__ import annotations

import io
import json
import os
from pathlib import Path
from types import SimpleNamespace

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
        "Ctrl+Shift+P",  # Find a Setting or Command, the family's palette key
        "Ctrl+Alt+O",  # Preview Original, which held Ctrl+Shift+P until 2026-12-14
        "Ctrl+Alt+P",
        "Ctrl+J",
        "Alt+Enter",
        "Ctrl+Alt+F2",
        "Ctrl+F1",
    ):
        assert wanted in keys, wanted


def test_compare_picture_menu_dispatches_to_the_queue(converter) -> None:
    import wx

    menu = converter.frame.GetMenuBar()
    command = menu.FindMenuItem("Convert", "Compare Converted Picture...")
    assert command != wx.NOT_FOUND
    converter.frame.ProcessWindowEvent(wx.CommandEvent(wx.EVT_MENU.typeId, command))
    assert converter.said[-1] == "Select a queued video first."


def test_picture_review_opens_on_converted_and_switches_source(converter, monkeypatch) -> None:
    import io

    import wx
    from PIL import Image

    from quill.apps.converter_picture import show_comparison
    from quill.core.audio.picture_preview import PictureComparison
    from quill.ui.accessible_group import GroupedRadioBox
    from quill.ui.picture_preview import PicturePreview

    def png(color):
        out = io.BytesIO()
        Image.new("RGB", (8, 8), color).save(out, format="PNG")
        return out.getvalue()

    observed = []
    original_show = converter._show_modal_dialog

    def show(dialog, label):
        def inspect():
            try:
                group = next(c for c in dialog.GetChildren() if isinstance(c, GroupedRadioBox))
                bitmap = next(c for c in dialog.GetChildren() if isinstance(c, PicturePreview))
                observed.append((group.GetStringSelection(), bitmap.GetName()))
                converted_key = bitmap.key
                observed.append(
                    wx.Window.FindFocus() in group.GetChildren()
                    or group.IsDescendant(wx.Window.FindFocus())
                )
                group.SetSelection(0)
                group.ProcessWindowEvent(wx.CommandEvent(wx.EVT_RADIOBOX.typeId, group.GetId()))
                observed.append((group.GetStringSelection(), bitmap.GetName()))
                observed.append(bitmap.image is not None and bitmap.key != converted_key)
            finally:
                dialog.EndModal(wx.ID_OK)

        wx.CallAfter(inspect)
        return original_show(dialog, label)

    monkeypatch.setattr(converter, "_show_modal_dialog", show)
    show_comparison(
        converter, Path("moving.mkv"), PictureComparison(png("red"), png("blue"), "Measured")
    )
    assert observed == [
        ("Converted", "Converted picture"),
        True,
        ("Source", "Source picture"),
        True,
    ]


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


def test_the_view_menu_holds_advanced_options(converter) -> None:
    bar = converter.frame.GetMenuBar()
    titles = [bar.GetMenuLabelText(i) for i in range(bar.GetMenuCount())]
    assert titles[:4] == ["File", "Queue", "View", "Convert"]
    view = bar.GetMenu(2)
    item = view.GetMenuItems()[0]
    assert item.IsCheckable() and item.GetItemLabel().endswith("\tCtrl+Alt+V")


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
    queue = bar.GetMenu(1)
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
    converter._settings_saver.flush()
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


@pytest.mark.parametrize("selection", [0, 1])
def test_safe_copy_button_uses_selected_frame(converter, tmp_path, monkeypatch, selection):
    import io

    import wx
    from PIL import Image

    from quill.apps.converter_picture import show_comparison
    from quill.core.audio.picture_preview import PictureComparison
    from quill.ui import picture_share_review
    from quill.ui.accessible_group import GroupedRadioBox

    def image(color):
        out = io.BytesIO()
        Image.new("RGB", (20, 20), color).save(out, format="PNG")
        return out.getvalue()

    target = tmp_path / "saved.png"

    def review(dialog, label):
        if isinstance(dialog, wx.TextEntryDialog):
            dialog.SetValue("0,0,50,100")
        elif isinstance(dialog, wx.FileDialog):
            dialog.SetPath(str(target))
        else:
            fields = [c for c in dialog.GetChildren() if isinstance(c, wx.TextCtrl)]
            fields[0].SetValue("Reviewed frame")
            checkbox = next(c for c in dialog.GetChildren() if isinstance(c, wx.CheckBox))
            assert not checkbox.IsChecked()
            checkbox.SetValue(True)
        return wx.ID_OK

    def compare(dialog, label):
        controls = dialog.GetChildren()
        group = next(c for c in controls if isinstance(c, GroupedRadioBox))
        group.SetSelection(selection)
        button = next(
            c for c in controls if isinstance(c, wx.Button) and "safe copy" in c.GetLabel()
        )
        button.ProcessWindowEvent(wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId()))
        return wx.ID_OK

    monkeypatch.setattr(converter, "_show_modal_dialog", compare)
    monkeypatch.setattr(picture_share_review, "show_modal_dialog", review)
    show_comparison(
        converter, Path("film.mkv"), PictureComparison(image("red"), image("blue"), "Measured")
    )
    with Image.open(target) as result:
        assert result.getpixel((2, 10)) == (0, 0, 0)
        assert result.getpixel((17, 10)) == ((255, 0, 0), (0, 0, 255))[selection]
        assert b"Reviewed frame" in result.info["xmp"]


def test_alt_review_retains_manual_words_after_incomplete_or_complete_proposal(
    converter, monkeypatch
):
    from types import SimpleNamespace

    import wx

    from quill.core.ai import own_key
    from quill.core.ai import reviewed_picture_alt as ui_core
    from quill.core.ai.reviewed_picture_alt import LENGTHS
    from quill.ui import reviewed_picture_alt as ui

    version = "reviewed-version"
    picture = SimpleNamespace(version=version, encoded=b"synthetic-reviewed-png")
    reviewed = {"Short": "My approved words"}
    service = SimpleNamespace(
        connection_in_use="own_key",
        own_key_provider="openai",
        can_do=lambda _: True,
        connection_model=lambda _: "test-model",
    )
    monkeypatch.setattr(converter, "_safe_mode", False)
    monkeypatch.setattr(converter, "_ai_switched_on", lambda: True)
    monkeypatch.setattr(converter, "_ai_service", lambda: service)
    monkeypatch.setattr(own_key, "has_own_key", lambda _: True)
    responses = [wx.ID_NO, wx.ID_YES, wx.ID_YES, wx.ID_YES]

    def consent(message, *args):
        if message != ui_core.REPLACE_QUESTION:  # the last Yes replaces the shown words
            assert "reviewed-version" in message and "billing-enabled" in message
        return responses.pop(0)

    monkeypatch.setattr(converter, "_show_message_box", consent)

    def submit(name, work, *, on_success, on_failure):
        try:
            result = work()
        except ValueError as error:
            on_failure(name, error)
        else:
            on_success(name, result)

    monkeypatch.setattr(converter._task_manager, "submit", submit)
    calls = []

    def suggest(pixels, approval):
        calls.append(pixels)
        if len(calls) == 1:
            raise ValueError("Incomplete picture drafts")
        return {key: f"Suggestion for {key}" for key in LENGTHS}

    monkeypatch.setattr(ui, "suggest_drafts", suggest)
    with ui.PictureAltDialog(
        converter.frame, converter, "Converted frame", picture, reviewed
    ) as dialog:
        assert dialog.length.GetStringSelection() == "Short"
        dialog._suggest(None)
        assert not calls
        dialog._suggest(None)
        assert dialog.text.GetValue() == "My approved words" and not dialog.proposals
        dialog._suggest(None)  # the third Yes is to replacing the words shown
        assert dialog.text.GetValue() == "Suggestion for Short"
        assert reviewed["Short"] == "Suggestion for Short"
        dialog.purpose.SetStringSelection("Decorative")
        dialog._suggest(None)
        assert calls == [picture.encoded, picture.encoded]
        dialog.stop()


def test_safe_copy_revision_action_preserves_selected_png(converter, monkeypatch):
    import io

    import wx
    from PIL import Image

    from quill.ui import picture_share_review as share
    from quill.ui import reviewed_picture_revision as revision

    pixels = io.BytesIO()
    Image.new("RGB", (12, 8), "green").save(pixels, "PNG")
    reviewed = []

    def activate(dialog, label):
        if isinstance(dialog, wx.TextEntryDialog):
            return wx.ID_OK
        button = next(
            c
            for c in dialog.GetChildren()
            if isinstance(c, wx.Button) and "vise this copy with AI" in c.GetLabel()
        )
        assert "&" in button.GetLabel() and button.GetHelpText()
        button.ProcessWindowEvent(wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId()))
        return wx.ID_CANCEL

    def capture(parent, host, label, picture):
        assert host is converter
        reviewed.append((label, picture.encoded))

    monkeypatch.setattr(share, "show_modal_dialog", activate)
    monkeypatch.setattr(revision, "review_revision", capture)
    assert not share.review_frame_copy(
        converter.frame, converter, "Converted frame", pixels.getvalue(), {}
    )
    assert reviewed == [("Converted frame", pixels.getvalue())]


def test_decorative_safe_copy_embeds_nothing_and_keeps_the_words(converter, tmp_path, monkeypatch):
    import io

    import wx
    from PIL import Image

    from quill.ui import picture_share_review
    from quill.ui import reviewed_picture_alt as alt_ui

    out = io.BytesIO()
    Image.new("RGB", (20, 20), "red").save(out, format="PNG")
    target = tmp_path / "decorative.png"
    drafts = {}

    class ChooseDecorative:
        def __init__(self, _parent, _host, _label, _picture, reviewed):
            reviewed["Purpose"] = "Decorative"

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def stop(self):
            pass

    monkeypatch.setattr(alt_ui, "PictureAltDialog", ChooseDecorative)
    seen = {}

    def review(dialog, label):
        if isinstance(dialog, wx.TextEntryDialog):
            dialog.SetValue("")
        elif isinstance(dialog, wx.FileDialog):
            dialog.SetPath(str(target))
        elif not isinstance(dialog, ChooseDecorative):
            children = dialog.GetChildren()
            fields = [c for c in children if isinstance(c, wx.TextCtrl)]
            fields[0].SetValue("A red square")
            button = next(
                c for c in children if isinstance(c, wx.Button) and "alt text" in c.GetLabel()
            )
            button.ProcessWindowEvent(wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId()))
            embed = next(c for c in children if isinstance(c, wx.CheckBox))
            seen.update(
                boxes=[f.GetValue() for f in fields],
                editable=fields[0].IsEditable(),
                embed=embed.IsEnabled(),
            )
            embed.SetValue(True)  # even forced on, nothing may be embedded
        return wx.ID_OK

    monkeypatch.setattr(picture_share_review, "show_modal_dialog", review)
    assert picture_share_review.review_frame_copy(
        converter.frame, converter, "Frame", out.getvalue(), drafts
    )
    assert seen == {"boxes": ["", ""], "editable": False, "embed": False}
    (reviewed,) = drafts.values()
    assert reviewed["Short"] == "A red square"  # kept, never erased by the empty boxes
    with Image.open(target) as result:
        assert b"A red square" not in result.info.get("xmp", b"")


def test_no_two_rows_in_one_menu_share_an_access_letter(converter) -> None:
    """Alt, then the menu's letter, then the row's letter chooses the row --
    unless two rows share the letter, when the press only moves between them.
    Help once had Find a &Setting or Command and Get Help from &Support."""
    import collections

    bar = converter.frame.GetMenuBar()
    shared = []
    for index in range(bar.GetMenuCount()):
        rows = collections.defaultdict(list)
        for item in bar.GetMenu(index).GetMenuItems():
            label = item.GetItemLabel().split("\t")[0]
            if item.IsSeparator() or "&" not in label.replace("&&", ""):
                continue
            letter = label.replace("&&", "")[label.replace("&&", "").index("&") + 1].lower()
            rows[letter].append(label.replace("&", ""))
        title = bar.GetMenuLabelText(index)
        shared += [f"{title}: {k!r} on {v}" for k, v in rows.items() if len(v) > 1]
    assert shared == [], "; ".join(shared)


# --- Inspect Compared Frames in Studio (#4154) ---
# From Compare Converted Picture, the source and converted frames go to QUILL
# Studio's picture inspector -- only when the person chooses it -- and without
# Studio the command offers to save a copy instead. Kept in this file so the
# machine_global group gains no new file.


def _png(color):
    from PIL import Image

    out = io.BytesIO()
    Image.new("RGB", (8, 8), color).save(out, format="PNG")
    return out.getvalue()


def _comparison():
    from quill.core.audio.picture_preview import PictureComparison

    return PictureComparison(_png("red"), _png("blue"), "Measured")


@pytest.fixture()
def studio(tmp_path, monkeypatch):
    """Studio installed (or not), every launch recorded, the frames under tmp_path."""
    from quill.apps import capture_after_save, converter_studio
    from quill.core import app_launcher

    state = SimpleNamespace(installed=True, starts=True, launches=[])
    monkeypatch.setattr(converter_studio, "_frames_root", lambda base=None: tmp_path / "frames")
    monkeypatch.setattr(
        app_launcher,
        "build_launch_argv",
        lambda key: ["quill-studio.exe"] if state.installed and key == "studio" else None,
    )

    def launch(key, *, extra_args=()):
        state.launches.append((key, extra_args))
        return state.starts

    monkeypatch.setattr(app_launcher, "launch_app", launch)
    monkeypatch.setattr(capture_after_save, "_let_studio_come_forward", lambda: None)
    return state


def _press_studio_button(converter, monkeypatch, selection, save=None):
    """Open the comparison, pick *selection*, press Inspect in QUILL Studio."""
    import wx

    from quill.apps.converter_picture import show_comparison
    from quill.ui.accessible_group import GroupedRadioBox

    def modal(dialog, label):
        if isinstance(dialog, wx.FileDialog):
            assert save is not None, "no save dialog was expected"
            return save(dialog)
        controls = dialog.GetChildren()
        group = next(c for c in controls if isinstance(c, GroupedRadioBox))
        group.SetSelection(selection)
        button = next(c for c in controls if isinstance(c, wx.Button) and "Studio" in c.GetLabel())
        assert button.GetHelpText()  # F1 answers on the new button
        button.ProcessWindowEvent(wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId()))
        return wx.ID_OK

    monkeypatch.setattr(converter, "_show_modal_dialog", modal)
    show_comparison(converter, Path("film.mkv"), _comparison())


@pytest.mark.parametrize(
    ("selection", "first", "second"), [(0, "source", "converted"), (1, "converted", "source")]
)
def test_the_selected_frame_goes_to_studio_first(
    converter, monkeypatch, studio, selection, first, second
):
    from quill.core.app_handoff import OPEN_FLAG

    _press_studio_button(converter, monkeypatch, selection)
    [(key, args)] = studio.launches
    assert key == "studio" and args[0] == args[2] == OPEN_FLAG
    first_path, second_path = Path(args[1]), Path(args[3])
    assert first_path.name == f"film - {first} frame.png"
    assert second_path.name == f"film - {second} frame.png"
    pixels = {"source": _png("red"), "converted": _png("blue")}
    assert first_path.read_bytes() == pixels[first]
    assert second_path.read_bytes() == pixels[second]
    assert converter.said[-1] == (
        f"Opening the {first} frame in QUILL Studio's inspector; "
        f"the {second} frame follows when you close it."
    )


def test_without_studio_the_command_offers_to_save_a_copy(converter, monkeypatch, studio, tmp_path):
    import wx

    from quill.ui import dialog_contract

    studio.installed = False
    asked = []
    monkeypatch.setattr(
        dialog_contract,
        "show_message_box",
        lambda message, caption, style, parent=None, **_k: asked.append(caption) or wx.YES,
    )
    target = tmp_path / "kept.png"

    def save(dialog):
        dialog.SetPath(str(target))
        return wx.ID_OK

    _press_studio_button(converter, monkeypatch, 0, save)
    assert asked == ["QUILL Studio is not installed"]
    assert studio.launches == []  # nothing started, nothing written for Studio
    assert not (tmp_path / "frames").exists()
    assert target.read_bytes() == _png("red")  # the selected (source) frame


def test_without_studio_declining_saves_nothing(converter, monkeypatch, studio):
    import wx

    from quill.ui import dialog_contract

    studio.installed = False
    monkeypatch.setattr(dialog_contract, "show_message_box", lambda *_a, **_k: wx.NO)
    _press_studio_button(converter, monkeypatch, 1)  # a save dialog would fail the test
    assert studio.launches == []


def test_a_launch_that_fails_still_offers_the_copy(converter, monkeypatch, studio):
    import wx

    from quill.ui import dialog_contract

    studio.starts = False
    asked = []
    monkeypatch.setattr(
        dialog_contract, "show_message_box", lambda *a, **_k: asked.append(a[1]) or wx.NO
    )
    _press_studio_button(converter, monkeypatch, 1)
    assert len(studio.launches) == 1 and asked == ["QUILL Studio is not installed"]
    assert not any("Opening" in said for said in converter.said)


def test_the_menu_row_hands_the_last_comparison(converter, studio) -> None:
    import wx

    from quill.apps.converter_studio import NOTHING_COMPARED

    bar = converter.frame.GetMenuBar()
    command = bar.FindMenuItem("Convert", "Inspect Compared Frames in Studio...")
    assert command != wx.NOT_FOUND
    assert bar.FindItemById(command).GetItemLabel().endswith("\tCtrl+Alt+Shift+O")
    converter.frame.ProcessWindowEvent(wx.CommandEvent(wx.EVT_MENU.typeId, command))
    assert converter.said[-1] == NOTHING_COMPARED and studio.launches == []
    converter._last_picture_comparison = (Path("clip.mp4"), _comparison())
    converter.frame.ProcessWindowEvent(wx.CommandEvent(wx.EVT_MENU.typeId, command))
    [(_key, args)] = studio.launches
    assert Path(args[1]).name == "clip - converted frame.png"  # what the dialog opens on


def test_handed_pairs_older_than_a_week_are_removed(tmp_path) -> None:
    from quill.apps import converter_studio

    [first] = converter_studio.write_frame_pair(
        Path("a.mkv"), [("Source", b"1")], base=tmp_path, now=1_000.0
    )
    os.utime(first.parent, (1_000.0, 1_000.0))
    later = 1_000.0 + converter_studio.KEEP_SECONDS + 1
    [second] = converter_studio.write_frame_pair(
        Path("a.mkv"), [("Source", b"2")], base=tmp_path, now=later
    )
    assert not first.parent.exists() and second.read_bytes() == b"2"


def test_the_queue_row_menu_opens_from_the_applications_key_with_real_keys(
    converter, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The Applications key, Shift+F10 and a right-click all raise
    EVT_CONTEXT_MENU; the row menu offers the queue's verbs on its own keys."""
    import wx

    from quill.apps import converter_menu

    a, b = _files(tmp_path, "a.mp3", "b.mp3")
    converter.add_paths([a, b], announce=False)
    shown: list[list[str]] = []
    monkeypatch.setattr(
        converter._list,
        "PopupMenu",
        lambda menu, *_a: shown.append([item.GetItemLabel() for item in menu.GetMenuItems()]),
    )
    event = wx.ContextMenuEvent(wx.wxEVT_CONTEXT_MENU, converter._list.GetId())
    event.SetEventObject(converter._list)
    converter._list.GetEventHandler().ProcessEvent(event)
    assert shown == [
        [
            "File &Properties...\tAlt+Enter",
            "&Remove from Queue\tDelete",
            "Move &Up\tAlt+Up",
            "Move &Down\tAlt+Down",
        ]
    ]

    # Each row does what the queue's own key does.
    entries = dict(converter_menu.queue_row_entries(converter))
    converter._list.SetSelection(0)
    entries["Move &Down\tAlt+Down"]()
    assert [e.name for e, _r in converter._entries] == ["b.mp3", "a.mp3"]
    entries["Move &Up\tAlt+Up"]()
    assert [e.name for e, _r in converter._entries] == ["a.mp3", "b.mp3"]
    entries["&Remove from Queue\tDelete"]()
    assert [e.name for e, _r in converter._entries] == ["b.mp3"]
    opened: list[bool] = []
    monkeypatch.setattr(converter, "show_properties", lambda: opened.append(True))
    dict(converter_menu.queue_row_entries(converter))["File &Properties...\tAlt+Enter"]()
    assert opened == [True]


def test_the_queue_row_menu_on_an_empty_queue_says_how_to_fill_it(
    converter, monkeypatch: pytest.MonkeyPatch
) -> None:
    import wx

    from quill.apps import converter_menu

    shown: list[object] = []
    monkeypatch.setattr(converter._list, "PopupMenu", lambda *a: shown.append(a))
    converter_menu.show_queue_menu(converter, wx)
    assert shown == []
    assert converter.said[-1] == "The queue is empty. Add Files or paste files to fill it."


def test_leaving_the_destination_field_saves_off_the_ui_thread(
    converter, tmp_path: Path, monkeypatch
) -> None:
    """EVT_KILL_FOCUS must not wait on the disk, and must not lose the value (#2438)."""
    import json
    import threading

    from quill.core import converter_settings

    real_save = converter_settings.save
    threads: list[threading.Thread] = []

    def recording_save(settings, data_dir=None):
        threads.append(threading.current_thread())
        return real_save(settings, data_dir)

    monkeypatch.setattr(converter_settings, "save", recording_save)

    class FocusEvent:
        skipped = False

        def Skip(self) -> None:
            self.skipped = True

    converter._dest.SetValue(str(tmp_path / "elsewhere"))
    event = FocusEvent()
    converter._on_choice_changed(event)  # the handler EVT_KILL_FOCUS is bound to
    assert event.skipped  # focus still moves on
    converter._settings_saver.flush()  # what the window's shutdown does
    assert threads and all(t is not threading.main_thread() for t in threads)
    on_disk = json.loads((tmp_path / "converter.json").read_text(encoding="utf-8"))
    assert on_disk["dest_dir"] == str(tmp_path / "elsewhere")


def test_rapid_focus_changes_keep_the_newest_choice(converter, tmp_path: Path) -> None:
    import json

    for name in ("a", "b", "c"):
        converter._dest.SetValue(str(tmp_path / name))
        converter._on_choice_changed(type("E", (), {"Skip": lambda self: None})())
    converter._settings_saver.flush()
    on_disk = json.loads((tmp_path / "converter.json").read_text(encoding="utf-8"))
    assert on_disk["dest_dir"] == str(tmp_path / "c")
