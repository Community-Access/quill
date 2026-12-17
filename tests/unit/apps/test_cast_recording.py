"""Exercise the real Cast command, queue and reader with inert media and test-only hosts."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.apps.podcasts import PodcastsAppFrame
from quill.core.podcasts import chapter_audio, chapter_list, transcripts
from quill.core.transcription import reader_store
from quill.core.windows_dictation import file_transcribe
from quill.core.windows_dictation.file_models import FileModel
from quill.core.windows_dictation.file_queue import DONE, TranscriptionQueue
from quill.core.windows_dictation.file_transcript import FileTranscript, Paragraph, Phrase
from quill.stability.task_manager import CancellationToken
from quill.ui import dictation_transcribe_dialog as dialogs
from quill.ui import windows_dictation_transcribe as runner
from quill.ui.podcasts import chapter_list_actions, recording, transcript_window


class Tasks:
    def submit(self, name, work, **callbacks):
        result = work(cancellation_token=CancellationToken())
        callbacks["on_success"](name, result)


@pytest.fixture
def cast(tmp_path, monkeypatch):
    monkeypatch.setattr(transcripts, "_cache_dir", lambda: tmp_path / "cache")
    monkeypatch.setattr(reader_store, "_data_dir", lambda: tmp_path)
    monkeypatch.setattr(runner, "_QUEUE", runner._Queue())
    monkeypatch.setattr("quill.ui.transcription_notify.app_in_front", lambda: True)
    monkeypatch.setattr("quill.ui.work_progress_commands.open_when_work_starts", lambda *args: None)
    monkeypatch.setattr(
        transcripts, "fetch_transcript_cues", lambda *a, **k: pytest.fail("network")
    )
    host = PodcastsAppFrame.__new__(PodcastsAppFrame)
    host.frame = SimpleNamespace()
    host.settings = SimpleNamespace()
    host._task_manager = Tasks()
    host._wx = SimpleNamespace(CallAfter=lambda fn, *args: fn(*args))
    host._dictation_data_dir = lambda: tmp_path
    host._dictation_cue = Mock()
    host._announce = Mock()
    host._set_status = Mock()
    host._show_modal_dialog = Mock(return_value=wx.ID_OK)
    host._safe_mode = False
    show = SimpleNamespace(id="show", title="Growing things")
    audio = tmp_path / "blueberry.test"
    audio.write_bytes(b"synthetic")
    names = [SimpleNamespace(name=s) for s in ["Anne", "Dan", " DAN "]]
    episode = SimpleNamespace(
        title="Blueberries",
        guid="berries",
        tags=SimpleNamespace(people=names),
        downloaded_path=str(audio),
        transcript_url="",
        description="",
        duration_seconds=90,
    )
    host._selected_episode = lambda: (show, episode)
    calls = []

    class Picker:
        def __init__(self, parent, **kwargs):
            assert parent is host.frame
            self.kwargs = kwargs
            calls.append(kwargs)

        def choice(self):
            choices = self.kwargs["result"]
            return dialogs.TranscribeChoice(
                tuple(self.kwargs["paths"]),
                FileModel("chosen", "Chosen", "", ("en",), 1.0),
                "en",
                False,
                False,
                find_speakers=True,
                speaker_count=self.kwargs["speaker_count"],
                destination=choices.destination,
                output=choices.output,
            )

        def Destroy(self):
            pass

    def recognise(self, *args):
        assert self.job.model == "chosen"
        return FileTranscript(
            (Paragraph(1, "Water.", (Phrase(1, 2, "Water.", "Speaker 1"),)),), 3, 1
        )

    monkeypatch.setattr(dialogs, "TranscribeFileDialog", Picker)
    monkeypatch.setattr(file_transcribe.FileTranscriber, "_recording", recognise)
    return host, show, episode, calls


def test_episode_menu_reaches_real_queue_and_reads_local_transcript(cast, tmp_path, monkeypatch):
    host, show, episode, calls = cast
    host.podcast_make_transcript()
    [request] = calls
    assert request["find_speakers"] and request["speaker_count"] == 2
    assert request["result"].output.format == "md"
    [row] = TranscriptionQueue(tmp_path).jobs()
    assert row.state == DONE and row.destination == "episode" and row.model == "chosen"
    assert row.app == "QUILL Cast"
    assert "Water." in transcripts.load_cached_transcript("show", "berries")
    assert "00:00:01.000" in transcripts.load_cached_transcript_vtt("show", "berries")
    opened = Mock()
    monkeypatch.setattr(transcript_window, "open_transcript_window", opened)
    host.podcast_read_transcript()
    session = opened.call_args.kwargs["session"]
    assert session.doc.meta.automatic and session.doc.meta.title == "Blueberries"
    session.rename("s1", "Anne")
    episode.transcript_url = "https://example.invalid/unused"
    host.podcast_read_transcript()
    assert "Anne" in opened.call_args.kwargs["session"].export("txt")


def test_episode_command_without_a_download_does_not_offer_a_different_file(cast):
    host, show, episode, calls = cast
    episode.downloaded_path = ""
    host.podcast_make_transcript()
    assert not calls and "Download" in host._announce.call_args.args[0]


def test_chapter_menu_and_list_reach_the_same_picker(cast, tmp_path, monkeypatch):
    from quill.core.podcasts import chapter_sources
    from quill.ui import transcript_reader_commands

    host, show, episode, calls = cast
    parts = [
        SimpleNamespace(start_ms=start, title=name)
        for start, name in [(0, "Early"), (30000, "Late")]
    ]
    monkeypatch.setattr(
        chapter_sources, "build_episode_chapters", lambda *a, **kw: SimpleNamespace(chapters=parts)
    )
    monkeypatch.setattr(transcript_reader_commands, "choose", lambda *args, **kw: 1)
    monkeypatch.setattr(chapter_audio, "_find_ffmpeg", lambda: "synthetic")
    monkeypatch.setattr(chapter_audio, "_default_runner", lambda: lambda *a, **kw: None)
    host.podcast_make_chapter_transcript()
    assert calls[0]["result"].duration(90) == 60
    key = chapter_audio.chapter_cache_key("berries", 30000)
    assert "00:00:31.000" in transcripts.load_cached_transcript_vtt("show", key)
    assert not transcripts.load_cached_transcript_vtt("show", "berries")
    source = SimpleNamespace(
        transcribe=lambda row: recording.make_transcript(host, show, episode, row)
    )
    chapter_list_actions.make_transcript(
        SimpleNamespace(_source=source), chapter_list.chapter_bounds(parts, 90000)[1]
    )
    assert calls[0]["result"] == calls[1]["result"]
    source.show_id, source.episode_guid = show.id, episode.guid
    source.cues = lambda: pytest.fail("Use the chapter's own transcript first")
    window = SimpleNamespace(_source=source, _copy=Mock())
    chapter_list_actions.copy_transcript(window, chapter_list.chapter_bounds(parts, 90000)[1])
    assert "Water." in window._copy.call_args.args[0]


def test_tagged_names_are_hints_and_unknown_duration_is_only_allowed_on_the_last_row(cast):
    host, show, episode, _ = cast
    assert recording.people(episode) == ("Anne", "Dan")
    last = chapter_list.ChapterRow(1, "Last", 5000, 5000, 2)
    assert recording._target(show, episode, last).end_ms == 0
    with pytest.raises(ValueError):
        recording._target(show, episode, chapter_list.ChapterRow(0, "Bad", 5000, 5000, 2))
    assert host._dictation_preferences().find_speakers
    host._transcribe_remember_speakers(False)
    assert not host._dictation_preferences().find_speakers


def test_legacy_editor_commands_keep_their_intent_and_one_direct_speech_row(monkeypatch):
    from quill.ui.main_frame import MainFrame
    from quill.ui.main_frame_windows_dictation import _ROWS

    host = MainFrame.__new__(MainFrame)
    host.cmd_transcribe_audio_file = Mock()
    host.ai_transcribe_audio_file()
    host.cmd_transcribe_audio_file.assert_called_once_with(purpose="ai")
    host.transcribe_audio_offline()
    host.cmd_transcribe_audio_file.assert_called_with(purpose="offline")
    direct, nested = Mock(), Mock()
    monkeypatch.setattr(wx, "Menu", lambda: nested)
    host._windows_dictation_ids = lambda: range(len(_ROWS))
    host._menu_label = lambda label, command: command
    host._append_windows_dictation_menu(direct)
    command = "tools.windows_dictation_transcribe_file"
    assert [c.args[1] for c in direct.Append.call_args_list] == [command]
    assert command not in [c.args[1] for c in nested.Append.call_args_list]


def test_cast_notification_and_progress_reuse_the_matching_library_edits(
    cast, tmp_path, monkeypatch
):
    from quill.core import notification_targets
    from quill.ui import notification_open, transcript_reader_open

    host, _show, _episode, _calls = cast
    host.podcast_make_transcript()
    [job] = TranscriptionQueue(tmp_path).jobs()
    monkeypatch.setattr(notification_open, "_data_dir", lambda: tmp_path)
    reader = Mock()
    monkeypatch.setattr(transcript_reader_open, "TranscriptReader", reader)
    target = notification_targets.for_transcript(job.output_id, job.id)
    host.open_notification_target(target)
    first = reader.call_args.kwargs["session"]
    assert first.doc.meta.title == "Blueberries"
    first.rename("s1", "Anne")
    other = Mock()
    monkeypatch.setattr(transcript_window, "open_transcript_window", other)
    host.podcast_read_transcript()
    current = other.call_args.kwargs["session"]
    assert "Anne" in current.export("txt")
    current.rename("s1", "Dan")
    host._dictation_open_transcript(Path(job.output_path))
    assert "Dan" in reader.call_args.kwargs["session"].export("txt")
    transcript_reader_open.read_file(host, Path(job.output_path), parent=host.frame)
    assert "Dan" in reader.call_args.kwargs["session"].export("txt")
    with pytest.raises(OSError, match="changed"):
        first.rename("s1", "Stale")
    assert "Dan" in first.store.load().display_name("s1")


def test_cast_preview_binds_the_selected_episode_only(cast):
    from quill.core.ai.tool_gateway import ToolError

    host, _show, _episode, _calls = cast
    host.podcast_make_transcript()
    host._transcript_episode = host._selected_episode
    host._open_app_task = Mock()
    host.podcast_recording_outline()
    spec, make_tools = host._open_app_task.call_args.args
    assert spec.app == "cast" and spec.agent_id.startswith("cast-recording-outline-")
    preview = Mock(return_value=False)
    read, propose = make_tools(SimpleNamespace(preview=preview))
    data = read.handler({})
    assert "Water." in data and "blueberry.test" not in data and "show" not in data
    with pytest.raises(ToolError, match="declined"):
        propose.handler({"summary": "Water the plants.", "names": [], "sections": []})
    preview.assert_called_once()


def test_the_feed_names_reach_the_job_as_its_hint(cast):
    """Whisper with names (T12): the show, the episode and its people."""
    host, show, episode, _calls = cast
    host.cmd_transcribe_audio_file = Mock()
    recording.make_transcript(host, show, episode)
    kwargs = host.cmd_transcribe_audio_file.call_args.kwargs
    assert kwargs["hint"] == "Growing things. Blueberries. With Anne and Dan."
    assert kwargs["speaker_count"] == 2


def test_only_a_names_model_takes_the_hint_and_my_words_follow_it(cast):
    from quill.core.windows_dictation.file_transcribe import FileJob

    host, *_rest = cast
    host._transcribe_keywords = lambda: ("Highbush", "Duke")
    named = runner._hinted(host, FileJob(path="a.mp3", model="whisper_names_small"), "Show.")
    assert named.hint == "Show. Highbush, Duke."
    other = runner._hinted(host, FileJob(path="a.mp3", model="parakeet_unified"), "Show.")
    assert other.hint == ""
