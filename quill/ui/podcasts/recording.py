"""Cast's recording adapter. Jobs run on the same queue as QUILL and Transcribe."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.transcription.recording_output import Episode
from quill.ui.windows_dictation_transcribe import DictationTranscribeMixin


def people(episode: Any) -> tuple[str, ...]:
    """Names in the episode's podcast:person tags are hints, never speaker assignments."""
    tags = getattr(episode, "tags", None)
    names = {}
    for person in getattr(tags, "people", ()) or ():
        name = " ".join(str(getattr(person, "name", "") or "").split())
        if name:
            names.setdefault(name.casefold(), name)
    return tuple(names.values())


def _recording(host: Any, episode: Any) -> Path | None:
    value = getattr(episode, "downloaded_path", "")
    if not value or not Path(value).is_file():
        host._announce("Download this episode first, then choose Transcribe Episode.")
        return None
    return Path(value)


def _name(value: Any) -> str:
    return " ".join(str(getattr(value, "title", "") or "").split())


def _target(show: Any, episode: Any, row: Any) -> Episode:
    from quill.core.podcasts.chapter_sources import parse_show_notes_chapters, psc_chapters

    if row is not None:
        start, end = row.start_ms, row.end_ms
        # Chapter List uses start == end for the last row of unknown duration.
        if end == start and row.index == row.count - 1:
            end = 0
        elif end <= start:
            raise ValueError("Check this chapter's start and end.")
        return Episode(
            str(show.id), str(episode.guid), _name(row), _name(show), start_ms=start, end_ms=end
        )
    chapters = psc_chapters(episode) or parse_show_notes_chapters(
        getattr(episode, "description", "") or ""
    )
    return Episode(
        str(show.id),
        str(episode.guid),
        _name(episode),
        _name(show),
        tuple((c.start_ms, c.title) for c in chapters),
    )


def make_transcript(
    host: Any, show: Any, episode: Any, row: Any = None, *, source: Path | None = None
) -> None:
    """A context menu passes its own episode, even when another one is playing."""
    source = source or _recording(host, episode)
    if source is None:
        return
    try:
        target = _target(show, episode, row)
    except ValueError:
        host._announce("Check the episode details and chapter times before transcribing.")
        return
    from quill.core.windows_dictation.hinted_engine import episode_hint

    names = people(episode)
    count = len(names)
    host.cmd_transcribe_audio_file(
        [source],
        episode=target,
        speaker_count=count if 2 <= count <= 8 else 0,
        hint=episode_hint(_name(show), _name(episode), names),
    )


def choose_chapter(host: Any, show: Any, episode: Any) -> None:
    """Offer the same sources, bounds and labels as Chapter List."""
    from quill.core.podcasts import chapter_list, chapter_sources
    from quill.ui.transcript_reader_commands import choose

    if _recording(host, episode) is None:
        return

    def work(**_kwargs: Any) -> Any:
        return chapter_sources.build_episode_chapters(episode, show, safe_mode=host._safe_mode)

    def ready(_name: str, result: Any) -> None:
        if getattr(host, "_cast_closing", False):
            return
        duration = int(getattr(episode, "duration_seconds", 0) or 0) * 1000
        rows = chapter_list.chapter_bounds(result.chapters, duration)
        if not rows:
            host._announce("No chapters found. Use Find Chapters or transcribe the whole episode.")
            return
        pick = choose(
            host.frame,
            "Make a Transcript of This Chapter",
            "Choose one chapter",
            [chapter_list.row_text(row) for row in rows],
            0,
            modal=host._show_modal_dialog,
        )
        if pick is not None:
            make_transcript(host, show, episode, rows[pick])

    def failed(_op: str, error: BaseException) -> None:
        if not getattr(host, "_cast_closing", False):
            host._announce(f"Could not load chapters. {error}")

    host._announce("Loading chapters...")
    host._task_manager.submit(
        "cast-transcription-chapters", work, on_success=ready, on_failure=failed
    )


class CastRecordingMixin(DictationTranscribeMixin):
    """Only recording hooks, without a microphone, dictation window or active editor."""

    def _dictation_app_name(self) -> str:
        return "QUILL Cast"

    def _dictation_parent(self) -> Any:
        return self.frame  # type: ignore[attr-defined]

    def _dictation_task_manager(self) -> Any:
        return self._task_manager  # type: ignore[attr-defined]

    def _dictation_settings(self) -> Any:
        return self.settings  # type: ignore[attr-defined]

    def _dictation_preferences(self) -> Any:
        from quill.core.transcription.reader_store import cast_find_speakers
        from quill.core.windows_dictation.preferences import DictationPreferences

        return DictationPreferences(find_speakers=cast_find_speakers(), remove_fillers=True)

    def _transcribe_remember_speakers(self, value: bool) -> None:
        from quill.core.transcription.reader_store import remember_cast_speakers

        try:
            remember_cast_speakers(value)
        except OSError:
            self._dictation_say("Cast could not remember the Find speakers setting.")

    def _transcribe_keywords(self) -> tuple[str, ...]:
        return ()

    def _dictation_say(self, text: str) -> None:
        if not getattr(self, "_cast_closed", False):
            self._announce(text)  # type: ignore[attr-defined]

    _dictation_say_background = _dictation_say
    _dictation_say_quietly = _dictation_say

    def _dictation_status(self, text: str) -> None:
        if not getattr(self, "_cast_closed", False):
            self._set_status(text)  # type: ignore[attr-defined]

    def _dictation_cue(self, event: str) -> None:
        from quill.ui.sound_manager import post_sound

        post_sound(event)

    def _dictation_run_modal(self, dialog: Any, label: str) -> int:
        return int(self._show_modal_dialog(dialog, label))  # type: ignore[attr-defined]

    def _dictation_open_file(self, path: Path) -> None:
        from quill.ui.transcript_reader_open import read_file

        read_file(self, path, parent=self._dictation_parent())

    def _resume_cast_recordings(self) -> None:
        from quill.ui.transcription_queue_repository import repository_for
        from quill.ui.transcription_queue_runtime import resume

        if not getattr(self, "_cast_closing", False) and repository_for(self).path.is_file():
            resume(self)

    def _suspend_cast_recordings(self) -> None:
        from quill.ui.transcription_queue_runtime import suspend

        suspend(self)
