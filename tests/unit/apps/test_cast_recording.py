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
    show = SimpleNamespace(
        id="show",
        title="Growing things",
        is_local=True,
        feed_username="",
        feed_url="https://example.invalid/feed",
    )
    audio = tmp_path / "blueberry.test"
    audio.write_bytes(b"synthetic")
    names = [SimpleNamespace(name=s) for s in ["Anne", "Dan", " DAN "]]
    episode = SimpleNamespace(
        title="Blueberries",
        guid="berries",
        tags=SimpleNamespace(people=names),
        downloaded_path=str(audio),
        audio_url="",
        transcript_url="",
        description="",
        duration_seconds=90,
    )
    show.find_episode = lambda guid: episode if guid == episode.guid else None
    host._podcast_library = SimpleNamespace(find_show=lambda key: show if key == show.id else None)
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


def test_tree_and_main_transcription_share_exact_action(cast):
    from quill.ui.podcasts.episode_transcribe import rows

    host, show, episode, calls = cast
    [(_label, action)] = rows(host, show, episode)
    host._selected_episode = lambda: None
    action()
    assert calls[0]["result"].output.episode.guid == episode.guid


def test_episode_menu_refuses_replaced_enclosure(cast):
    from quill.ui.podcasts.episode_transcribe import rows

    host, show, episode, calls = cast
    [(_label, action)] = rows(host, show, episode)
    episode.audio_url = "https://example.invalid/changed.mp3"
    action()
    assert not calls
    assert "changed" in host._announce.call_args.args[0]


def test_active_recording_opens_progress_not_second_dialog(cast, monkeypatch):
    from quill.ui.podcasts import episode_transcribe

    host, show, episode, calls = cast
    monkeypatch.setattr(
        episode_transcribe,
        "_active",
        lambda *_args: SimpleNamespace(id="test-job", state_words="Queued"),
    )
    progress = Mock()
    monkeypatch.setattr("quill.ui.work_progress_commands.open_progress_window", progress)
    host.podcast_make_transcript()
    assert not calls
    progress.assert_called_once_with(host, select="test-job")


def test_download_and_transcribe_requires_review_and_exact_completion(cast, tmp_path, monkeypatch):
    from quill.ui.podcasts import episode_transcribe, show_actions
    from quill.ui.podcasts.manager_lookups import download_id

    host, show, episode, calls = cast
    show.is_local = False
    episode.downloaded_path = ""
    episode.audio_url = "https://example.invalid/episode.mp3"
    host._podcast_download_root = lambda: tmp_path
    transfers = {}
    host._podcast_download_queue = SimpleNamespace(get=transfers.get)
    monkeypatch.setattr(wx, "MessageDialog", lambda *_args: SimpleNamespace(Destroy=lambda: None))

    def start(_queue, root, selected_show, selected_ep):
        del root
        item_id = download_id(selected_show, selected_ep)
        transfers[item_id] = SimpleNamespace(
            item_id=item_id,
            show_id=selected_show.id,
            episode_guid=selected_ep.guid,
            url=selected_ep.audio_url,
            destination=tmp_path / "episode.mp3",
            status="queued",
        )

    enqueue = Mock(side_effect=start)
    monkeypatch.setattr(show_actions, "enqueue_episode_download", enqueue)
    host._show_modal_dialog.return_value = wx.ID_NO
    host.podcast_make_transcript()
    enqueue.assert_not_called()
    host._show_modal_dialog.side_effect = [wx.ID_YES, wx.ID_OK]
    host.podcast_make_transcript()
    enqueue.assert_called_once()
    assert not calls
    destination = tmp_path / "episode.mp3"
    destination.write_bytes(b"synthetic")
    episode.downloaded_path = str(destination)
    item = transfers[download_id(show, episode)]
    item.status = "completed"
    episode_transcribe.download_complete(host, item)
    episode_transcribe.download_complete(host, item)
    assert len(calls) == 1
    assert calls[0]["result"].output.episode.guid == episode.guid


def test_compact_custom_profile_episode_menu_targets_selected_not_playing(cast, monkeypatch):
    from quill.core.podcasts import interface_profiles as profiles
    from quill.core.podcasts.subscriptions import PodcastLibrary
    from quill.ui.podcasts import (
        arrange,
        context_menus,
        context_rows,
        manager_menus,
        my_command_menu,
    )
    from tests.unit.apps.test_cast_copy_details import _Menu

    host, show, episode, calls = cast
    library = PodcastLibrary()
    state = profiles.read(library, "simple")
    custom = profiles.duplicate(state, "simple", "Listening project")
    profiles.switch(library, state, custom)
    host._podcast_library.extra_settings = library.extra_settings
    host._podcast_controller = SimpleNamespace(
        state=SimpleNamespace(show_id="other", episode_guid="playing-episode")
    )
    menus = []

    def menu():
        result = _Menu()
        menus.append(result)
        return result

    host._wx.Menu = menu
    host._wx.ID_ANY = -1
    host._wx.EVT_MENU = object()
    host._episodes = SimpleNamespace(GetSelectedItemCount=lambda: 1)
    host._podcast_download_queue = {}
    host._download_item_id = lambda _ep: episode.guid
    show.feed_url = ""
    episode.tags.is_empty = True
    monkeypatch.setattr(arrange, "append_menu", lambda *_a, **_k: None)
    monkeypatch.setattr(my_command_menu, "append_pins", lambda *_a: None)
    monkeypatch.setattr(context_menus, "_append_selection_items", lambda *_a: None)
    monkeypatch.setattr(context_rows, "episode_rows", lambda *_a, **_k: [])
    monkeypatch.setattr(context_rows, "command_chords", lambda *_a: {})
    monkeypatch.setattr(context_menus, "popup", lambda *_a: None)
    host._content = SimpleNamespace(control=None)
    actions = [
        manager_menus.ResolvedAction("episode_notes", "Episode Notes", True, lambda: None),
        manager_menus.ResolvedAction("download", "Download", True, lambda: None),
        manager_menus.ResolvedAction("chapters", "Chapter List...", True, lambda: None),
        manager_menus.ResolvedAction("analyze_chapters", "Analyse Chapters...", True, lambda: None),
    ]
    monkeypatch.setattr(context_menus, "resolved_episode_actions", lambda *_a: actions)
    context_menus.episode_row_menu(host)
    top = next(menu.items for menu in menus if any("More Actions" in i.label for i in menu.items))
    assert any("Download" in item.label and "Ctrl+2" in item.label for item in top)
    assert not any("Episode Notes" in item.label for item in top)
    assert any("Chapter List" in item.label.replace("&", "") for item in top)
    assert not any("Analyse Chapters" in item.label.replace("&", "") for item in top)
    # It starts in Standard, so a profile made from Simple does not list it at all.
    rest = [item for menu in menus if menu.items is not top for item in menu.items]
    assert not any("Analyse Chapters" in item.label.replace("&", "") for item in rest)
    assert any("More Actions" in item.label for item in top)
    row = next(item for item in top if "Transcribe Episode" in item.label)
    host._selected_episode = lambda: None
    row.run(None)
    assert calls[0]["result"].output.episode.guid == episode.guid
    assert host._podcast_controller.state.episode_guid == "playing-episode"


def test_cancelled_download_and_replacement_ignore_late_success(cast):
    from quill.ui.podcasts import episode_transcribe

    host, show, episode, calls = cast
    episode.audio_url = "https://example.invalid/episode.mp3"
    old = SimpleNamespace(
        item_id="same",
        show_id=show.id,
        episode_guid=episode.guid,
        url=episode.audio_url,
        destination=Path(episode.downloaded_path),
        status="cancelled",
    )
    host._episode_transcribe_pending = {"same": (show.id, episode.guid, episode.audio_url, old)}
    episode_transcribe.download_status(host, old)
    old.status = "completed"
    episode_transcribe.download_complete(host, old)
    assert not calls
    replacement = SimpleNamespace(**vars(old))
    host._episode_transcribe_pending = {
        "same": (show.id, episode.guid, episode.audio_url, replacement)
    }
    episode_transcribe.download_complete(host, old)
    assert not calls and host._episode_transcribe_pending
    episode_transcribe.download_complete(host, replacement)
    assert len(calls) == 1


def test_unidentified_download_callbacks_do_not_consume_pending_transcription(cast):
    from quill.ui.podcasts import episode_transcribe

    host, show, episode, calls = cast
    expected = SimpleNamespace(item_id="expected", status="queued")
    host._episode_transcribe_pending = {
        "expected": (show.id, episode.guid, episode.audio_url, expected)
    }
    unrelated = SimpleNamespace(status="failed")
    episode_transcribe.download_status(host, unrelated)
    unrelated.status = "completed"
    episode_transcribe.download_complete(host, unrelated)
    assert host._episode_transcribe_pending["expected"][3] is expected
    assert not calls


def test_episode_b_context_ignores_playing_episode_a(cast):
    from quill.ui.podcasts.episode_transcribe import rows

    host, show, episode, calls = cast
    playing = SimpleNamespace(guid="other", audio_url="https://example.invalid/other.mp3")
    show.find_episode = {playing.guid: playing, episode.guid: episode}.get
    host._selected_episode = lambda: (show, playing)
    host._podcast_controller = SimpleNamespace(
        state=SimpleNamespace(show_id=show.id, episode_guid=playing.guid)
    )
    [(_label, action)] = rows(host, show, episode)
    action()
    assert calls[0]["result"].output.episode.guid == episode.guid


def test_generated_transcript_offers_read_and_transcribe_again(cast):
    from quill.ui.podcasts.episode_transcribe import rows

    host, show, episode, calls = cast
    host.podcast_make_transcript()
    labels = [label for label, _action in rows(host, show, episode)]
    assert any(label.startswith("Transcribe Again") for label in labels)
    assert any(label.startswith("Read Transcript") for label in labels)


def test_preview_transcription_uses_exact_selected_row_without_following():
    from quill.ui.podcasts.feed_preview_dialog import FeedPreviewDialog

    preview = FeedPreviewDialog.__new__(FeedPreviewDialog)
    preview._episodes = SimpleNamespace(GetSelection=lambda: 1)
    one, two = object(), object()
    preview._episode_rows = [one, two]
    preview._transcribe_action = Mock()
    preview._announce = Mock()
    preview._transcribe()
    preview._transcribe_action.assert_called_once_with(two)
    preview._announce.assert_not_called()


def test_guarded_transcription_refuses_disabled_or_dead_collection(cast, monkeypatch):
    from quill.core.podcasts import public_collection_library as store
    from quill.ui import collection_surface
    from quill.ui.podcasts import collection_membership, episode_transcribe

    host, show, episode, calls = cast
    load = Mock(side_effect=AssertionError("guarded store must not be read"))
    monkeypatch.setattr(store, "load", load)
    monkeypatch.setattr(collection_membership, "enabled", lambda: False)
    episode_transcribe.local_collection(host, show.id, episode.guid, episode.audio_url)
    monkeypatch.setattr(collection_membership, "enabled", lambda: True)
    monkeypatch.setattr(collection_surface, "alive", lambda _host: False)
    episode_transcribe.local_collection(host, show.id, episode.guid, episode.audio_url)
    load.assert_not_called()
    assert not calls
