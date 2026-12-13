"""The Chapter List's transcript and audio verbs (Podcast PR 6).

Kept out of the window for GATE-11 and because they share one shape: gather the
chapters the person selected, do slow work off the UI thread with progress said
in words, and say how it ended. Escape cancels work in progress.

Each function takes the :class:`~quill.ui.podcasts.chapter_list_window.ChapterListWindow`
and reads what it needs from its ``source``. Nothing here announces on focus
(GATE-13); every announcement is a progress step or an outcome.
"""

from __future__ import annotations

import tempfile
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

import wx

from quill.core.podcasts import chapter_audio as ca
from quill.core.podcasts import chapter_list as cl

__all__ = [
    "Job",
    "cancel_job",
    "copy_transcript",
    "make_transcript",
    "save_chapters",
]


class Job:
    """One piece of slow work in flight, so Escape can cancel it."""

    def __init__(self) -> None:
        self.cancel = threading.Event()


def _say_later(window: Any, text: str) -> None:
    wx.CallAfter(window._say, text)


def _audio_path(window: Any) -> Path | None:
    raw = str(window._source.audio_path() or "")
    path = Path(raw) if raw else None
    if path is None or not path.is_file():
        window._say("Download this episode first; chapter audio is cut from the saved file.")
        return None
    return path


def _spawn(window: Any, name: str, work: Callable[[Job], Any], done: Callable[[Any], None]) -> None:
    if getattr(window, "job", None) is not None:
        window._say("Something is already being made. Press Escape to cancel it.")
        return
    job = Job()
    window.job = job

    def run() -> None:
        try:
            result = work(job)
        except ca.ChapterAudioError as error:
            wx.CallAfter(_finish, window, f"{error}")
            return
        except Exception as error:  # noqa: BLE001 - any failure is said, never swallowed
            wx.CallAfter(_finish, window, f"{name} failed: {error}")
            return
        wx.CallAfter(_finish, window, None, done, result)

    def _finish(win: Any, failure: str | None, callback: Any = None, result: Any = None) -> None:
        win.job = None
        if failure is not None:
            win._say(failure)
        elif callback is not None:
            callback(result)

    submit = window._source.submit
    if submit is not None:
        submit(name, lambda **_k: run())
    else:
        threading.Thread(
            target=run, name=name, daemon=True
        ).start()  # GATE-40-OK: fallback only when the host has no task manager (tests)


def cancel_job(window: Any) -> bool:
    """Cancel the work in flight; True when there was some."""
    job = getattr(window, "job", None)
    if job is None:
        return False
    job.cancel.set()
    window._say("Cancelling.")
    return True


# -- transcripts ----------------------------------------------------------------


def copy_transcript(window: Any, row: cl.ChapterRow) -> None:
    """Copy a chapter's transcript from the episode's own, when there is one."""
    cues = ca.cues_between(window._source.cues(), row.start_ms, row.end_ms)
    if not cues:
        cached = _chapter_cues(window, row)
        cues = cached
    if not cues:
        window._say("There is no transcript for this chapter yet. Make one from this menu.")
        return
    window._copy("\n".join(c.spoken_label for c in cues), f"Copied the transcript of {row.title}.")


def _chapter_cues(window: Any, row: cl.ChapterRow) -> list[Any]:
    from quill.core.podcasts.transcripts import load_cached_transcript_vtt, parse_transcript_cues

    source = window._source
    vtt = load_cached_transcript_vtt(
        source.show_id, ca.chapter_cache_key(source.episode_guid, row.start_ms)
    )
    return parse_transcript_cues(vtt.encode("utf-8"), "text/vtt") if vtt.strip() else []


def make_transcript(window: Any, row: cl.ChapterRow) -> None:
    """Transcribe just this chapter, cancellable, with progress in words."""
    existing = ca.cues_between(window._source.cues(), row.start_ms, row.end_ms)
    if existing:
        window._say(f"The episode's transcript already covers {row.title}. Copy it from this menu.")
        return
    audio = _audio_path(window)
    if audio is None:
        return
    source = window._source

    def work(job: Job) -> list[Any]:
        return ca.transcribe_chapter(
            audio,
            row.start_ms,
            row.end_ms,
            show_id=source.show_id,
            episode_guid=source.episode_guid,
            progress=lambda text: _say_later(window, text),
            cancelled=job.cancel.is_set,
        )

    window._say(f"Making a transcript of {row.title}. Press Escape to cancel.")
    _spawn(
        window,
        "chapter-transcript",
        work,
        lambda cues: window._say(
            f"Transcript of {row.title} is ready; copy it from the Transcript menu."
            if cues
            else f"No speech was found in {row.title}."
        ),
    )


# -- audio -----------------------------------------------------------------------


def _ask_folder(window: Any) -> Path | None:
    dialog = wx.DirDialog(window.frame, "Save the chapters in which folder?")
    try:
        if window._show(dialog, "Save Chapters") != wx.ID_OK:
            return None
        return Path(dialog.GetPath())
    finally:
        dialog.Destroy()


def _ask_file(window: Any, suggested: str, ext: str) -> Path | None:
    dialog = wx.FileDialog(
        window.frame,
        "Save as",
        defaultFile=suggested,
        wildcard=f"{ext.upper()} files (*.{ext})|*.{ext}",
        style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
    )
    try:
        if window._show(dialog, "Save Chapter") != wx.ID_OK:
            return None
        return Path(dialog.GetPath())
    finally:
        dialog.Destroy()


def _ext(audio: Path, fmt: str) -> str:
    return audio.suffix.lstrip(".") or "mp3" if fmt == ca.FORMAT_ORIGINAL else "mp3"


def save_chapters(window: Any, rows: list[cl.ChapterRow], *, fmt: str, join: bool = False) -> None:
    """Save the chapters as files (one each, or joined into one)."""
    if not rows:
        return
    audio = _audio_path(window)
    if audio is None:
        return
    source = window._source
    ext = _ext(audio, fmt)
    pattern = source.file_pattern()

    def name_for(row: cl.ChapterRow) -> str:
        return ca.chapter_file_name(
            pattern,
            podcast=source.podcast_title,
            episode=source.episode_title,
            chapter=row.title,
            ext=ext,
            index=row.index + 1,
        )

    def tags_for(row: cl.ChapterRow) -> ca.ChapterTags:
        return ca.ChapterTags(
            source.podcast_title, source.episode_title, row.title, row.index + 1, row.count
        )

    if join:
        label = f"{source.episode_title} - {len(rows)} chapters"
        target = _ask_file(
            window,
            ca.chapter_file_name(
                pattern,
                podcast=source.podcast_title,
                episode=source.episode_title,
                chapter=f"{len(rows)} chapters",
                ext=ext,
            ),
            ext,
        )
        if target is None:
            return

        replace = target.exists()
        if replace and audio.resolve() == target.resolve():
            window._say("Choose a different name to keep the original episode.")
            return

        def work(job: Job) -> Path:
            with tempfile.TemporaryDirectory(dir=target.parent, prefix=".quill-join-") as scratch:
                with_dir = Path(scratch)
                pieces: list[Path] = []
                for step, row in enumerate(rows, 1):
                    if job.cancel.is_set():
                        raise ca.ChapterAudioError("Cancelled.")
                    _say_later(window, f"Cutting chapter {step} of {len(rows)}: {row.title}.")
                    piece = with_dir / f".quill-part-{step}.{ext}"
                    pieces.append(piece)
                    ca.cut_chapter(audio, piece, row.start_ms, row.end_ms, fmt=fmt)
                tags = ca.ChapterTags(source.podcast_title, source.episode_title, label, 0, 0)
                staged = with_dir / f"joined{target.suffix}"
                ca.join_files(pieces, staged, fmt=fmt, tags=tags)
                return ca.publish_audio(staged, target, replace=replace)

        _spawn(window, "chapter-join", work, lambda path: window._say(f"Saved {path.name}."))
        return
    if len(rows) == 1:
        target = _ask_file(window, name_for(rows[0]), ext)
        if target is None:
            return
        targets = [(rows[0], target)]
    else:
        folder = _ask_folder(window)
        if folder is None:
            return
        targets = [(row, folder / name_for(row)) for row in rows]

    replace = len(targets) == 1 and targets[0][1].exists()

    def work_each(job: Job) -> list[Path]:
        done: list[Path] = []
        for step, (row, path) in enumerate(targets, 1):
            if job.cancel.is_set():
                raise ca.ChapterAudioError("Cancelled.")
            _say_later(window, f"Saving chapter {step} of {len(targets)}: {row.title}.")
            done.append(
                ca.save_cut(
                    audio,
                    path,
                    row.start_ms,
                    row.end_ms,
                    fmt=fmt,
                    tags=tags_for(row),
                    replace=replace,
                )
            )
        return done

    _spawn(
        window,
        "chapter-audio",
        work_each,
        lambda paths: window._say(
            f"Saved {paths[0].name}." if len(paths) == 1 else f"Saved {len(paths)} chapters."
        ),
    )
