"""What Quill Converter's commands do: convert, stop, preview, join, split, report.

Split out of :mod:`quill.apps.converter` so the window file stays the window
(GATE-11). Mixed into :class:`~quill.apps.converter.QuillConverterFrame`,
which supplies the queue (``_entries``), the choices on screen, and the shell
(``_announce``, ``_set_status``, ``_show_message_box``, ``frame``).

Every long job runs on a worker thread and reports back through
``wx.CallAfter`` -- the family's threading rule -- and every one can be
stopped. A batch reports how far each file has got, not only how many are
finished, so a single long audiobook is not silence until it ends; and Stop
stops the file being encoded as well as the rest, removing its unfinished
output, because FFmpeg writes to a temp file that only a finished encode
moves into place. A Join still stops before its next source.
"""

from __future__ import annotations

import os
import tempfile
import threading
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

import wx

from quill.apps import converter_row_help
from quill.apps.converter_lifecycle import ConverterLifecycleMixin
from quill.apps.converter_scribe import ConverterScribeMixin
from quill.core import converter_queue
from quill.core.audio.batch_progress import BatchProgress
from quill.core.audio.convert import (
    BatchResult,
    CancelToken,
    ConversionJob,
    ConversionSpec,
    JobResult,
    OnExisting,
    default_destination,
    output_adjustments,
    plan_jobs,
    run_conversion_batch,
)
from quill.core.audio.effect_recipes import CUSTOM_RECIPE_ID, recipe_by_id, recipe_filters
from quill.core.audio.formats import AUDIO_EXTENSIONS, format_label
from quill.core.audio.presets import preset_by_id, preset_spec
from quill.ui.about_notices import show_app_about

_TITLE = "Quill Converter"


class ConverterActionsMixin(ConverterLifecycleMixin, ConverterScribeMixin):
    """The Converter's commands. See the module docstring for the contract."""

    # -- the recipe on screen ---------------------------------------------------

    def _chosen_format(self) -> str:
        return self._formats[max(0, self._format.GetSelection())]

    def _chosen_preset_id(self) -> str:
        return self._preset_ids[max(0, self._preset.GetSelection())]

    def _chosen_effect_id(self) -> str:
        return self._effect_ids[max(0, self._effect.GetSelection())]

    def current_spec(self) -> ConversionSpec:
        """Format + preset + effects + keep-only-part, as the window says now."""
        fmt = self._chosen_format()
        spec = replace(preset_spec(self._chosen_preset_id()), fmt=fmt)
        effects = recipe_filters(self._chosen_effect_id(), self._settings.custom_effects)
        merged = list(spec.filters)
        merged += [f for f in effects if f not in merged]
        from quill.apps import converter_advanced

        spec = replace(
            spec,
            filters=tuple(merged),
            start_s=self._settings.start_s,
            end_s=self._settings.end_s,
            chapter_source=self._chosen_chapters(),
        )
        return converter_advanced.apply(self, spec)

    def _chosen_chapters(self) -> str:
        return self._chapter_ids[max(0, self._chapters.GetSelection())]

    def describe_choices(self) -> str:
        """One line naming what Convert will do (spoken, and heads the report)."""
        preset = preset_by_id(self._chosen_preset_id())
        effect_id = self._chosen_effect_id()
        if effect_id == CUSTOM_RECIPE_ID:
            from quill.core.audio.effect_recipes import describe_custom

            effect = f"custom effects ({describe_custom(self._settings.custom_effects)})"
        else:
            recipe = recipe_by_id(effect_id)
            effect = recipe.name.lower() if recipe else "no effects"
        part = ""
        if self._settings.start_s or self._settings.end_s:
            until = f" to {self._settings.end_s:g}" if self._settings.end_s else " to the end"
            part = f", keeping {self._settings.start_s:g} seconds{until}"
        from quill.core.audio.chapter_plan import CHAPTER_SOURCES

        chapters = dict(CHAPTER_SOURCES).get(self._chosen_chapters(), "").split(" (")[0]
        return (
            f"{format_label(self._chosen_format()).split(' -- ')[0]}, "
            f"{preset.name if preset else 'default'} preset, {effect}{part}. "
            f"Chapters: {chapters.lower()}"
        )

    def _on_custom_effects(self, _event: Any) -> None:
        """Custom Effects (Ctrl+E), seeded with what the Effects choice means now."""
        from quill.ui.converter_dialogs import edit_effects

        recipe = recipe_by_id(self._chosen_effect_id())
        base = recipe.dsp if recipe is not None else self._settings.custom_effects
        edited = edit_effects(
            self, base, start_s=self._settings.start_s, end_s=self._settings.end_s
        )
        if edited is None:
            return
        self._settings.custom_effects, self._settings.start_s, self._settings.end_s = edited
        self._effect.SetSelection(self._effect_ids.index(CUSTOM_RECIPE_ID))
        self._remember()
        self._announce(f"Custom effects set: {self.describe_choices()}.")

    def _destination(self) -> Path:
        dest = self._dest.GetValue().strip()
        if dest:
            return Path(dest)
        first = converter_queue.as_pair(self._entries[0])[0]
        # A file from Convert from URL sits in a temp folder that Windows may
        # empty; its conversion goes where downloads go instead.
        if _is_under(first, Path(tempfile.gettempdir())):
            converted = Path.home() / "Downloads" / "Converted"
            # A playlist or channel keeps its own folder, named after it.
            if first.parent.parent.name.startswith("quill-url-list-"):
                return converted / first.parent.name
            return converted
        return default_destination(first)

    # -- convert / stop -------------------------------------------------------

    def convert_or_stop(self) -> None:
        """Convert (Ctrl+Enter) -- or, while a batch runs, Stop."""
        if self._busy:
            self.stop_work()
            return
        if not self._entries:
            self._show_message_box("Add some files or a folder first.", _TITLE)
            return
        ffmpeg = self._ffmpeg()
        if ffmpeg is None:
            return
        spec = self.current_spec()
        if spec.copy_video and spec.filters:
            self._announce(
                "Change the container only copies the sound untouched, so effects are skipped."
            )
            spec = replace(spec, filters=())
        dest = self._destination()
        jobs, skipped = plan_jobs(
            [converter_queue.as_pair(item) for item in self._entries],
            dest,
            spec,
            recurse=self._recurse.GetValue(),
            on_existing=OnExisting(self._settings.on_existing or "rename"),
        )
        notes = " ".join(
            part
            for part in (
                self._skip_notes(spec, skipped),
                converter_queue.unavailable_note(self._entries),
            )
            if part
        )
        if not jobs:
            message = "Nothing to convert." + (f" {notes}" if notes else "")
            self._last_results = {}  # F1 must not report an older run as the last
            self._set_status(message)
            self._announce(message)
            return
        self._remember()
        self._run_jobs(ffmpeg, jobs, f"Converting {len(jobs)} file(s)", dest, notes=notes)

    def _skip_notes(self, spec: ConversionSpec, skipped: list[Path]) -> str:
        if not skipped:
            return ""
        if spec.is_video() and all(p.suffix.lower() in AUDIO_EXTENSIONS for p in skipped):
            return (
                f"{len(skipped)} sound file(s) skipped: a video format needs a picture to convert."
            )
        return f"{len(skipped)} file(s) skipped because a file of that name already exists."

    def _run_jobs(
        self,
        ffmpeg: str,
        jobs: list[ConversionJob],
        label: str,
        dest: Path,
        *,
        notes: str = "",
        quiet: bool = False,
    ) -> None:
        adjustments = list(
            dict.fromkeys(note for job in jobs for note in output_adjustments(job.spec))
        )
        notes = " ".join(part for part in (notes, *adjustments) if part)
        cancel = CancelToken()
        self._begin_work(label, cancel, quiet=quiet)
        # Video encoders use every core on their own; running several at once
        # only makes each one slower and the machine unresponsive.
        workers = 1 if any(job.spec.is_video() for job in jobs) else 0
        total = len(jobs)
        started = time.monotonic()
        tracker = BatchProgress(total)

        def post(update: tuple[str, float] | None) -> None:
            if update is not None:
                text, overall = update
                wx.CallAfter(self._note_progress, text, int(overall * 1000), 1000)

        # How far the batch is, for the question asked if the window closes.
        self._batch_counts = (0, total)

        def on_progress(done: int, total_jobs: int, job: ConversionJob) -> None:
            self._batch_counts = (done, total_jobs)
            post(tracker.file_done(job.source))

        def on_file_progress(job: ConversionJob, fraction: float) -> None:
            post(tracker.file_progress(job.source, fraction))

        def worker() -> None:
            try:
                result = run_conversion_batch(
                    ffmpeg,
                    jobs,
                    workers=workers,
                    on_progress=on_progress,
                    on_file_progress=on_file_progress,
                    cancel=cancel,
                )
            except Exception as error:  # noqa: BLE001 - reported on the UI thread
                result = BatchResult(results=[JobResult(job=jobs[0], ok=False, error=str(error))])
            wx.CallAfter(self._finish_batch, result, total, dest, notes, time.monotonic() - started)

        self._work_thread = threading.Thread(target=worker, daemon=True, name="converter-batch")
        self._work_thread.start()

    def _finish_batch(
        self, result: BatchResult, total: int, dest: Path, notes: str, seconds: float
    ) -> None:
        # The actual result, said once and kept (FUX-04): where the files went,
        # what a Stop left, and a Retry in Activity that converts only the rest.
        from quill.apps.converter_results import batch_sentence, keep_batch, left_over

        self._end_work()
        warnings = [warning for item in result.results for warning in item.output_warnings]
        warning_summary = " ".join(warnings[:3])
        if len(warnings) > 3:
            warning_summary += f" {len(warnings) - 3} more output warnings are in the report."
        loudness = [
            item.loudness_summary for item in result.results if item.ok and item.loudness_summary
        ]
        loudness_summary = " ".join(loudness[:3])
        if len(loudness) > 3:
            loudness_summary += f" {len(loudness) - 3} more loudness results are in the report."
        summary_notes = " ".join(
            part for part in (notes, warning_summary, loudness_summary) if part
        )
        summary = batch_sentence(
            result,
            total,
            dest,
            notes=summary_notes,
            activity_key=self._binding_for("app.activity") or "",
        )
        self._last_report = self._report_text(result, total, dest, notes, seconds)
        converter_row_help.remember(self, result.results)  # F1 on a row says its result
        self._last_output = dest
        self._set_status(summary)
        self._announce(summary, force=True)
        rest = left_over(result)
        keep_batch(
            summary,
            result,
            dest,
            retry=lambda: self._retry_left(rest, dest),
            open_folder=lambda: _open_folder(dest),
        )
        if result.converted and self._settings.open_folder_when_done:
            self.open_output_folder()

    def _retry_left(self, jobs: list[ConversionJob], dest: Path) -> str:
        """Activity's Retry: convert only what a batch left, to the names it planned.

        A file that has appeared at one of those names since is left alone
        rather than overwritten. Returns the one sentence Activity says, so the
        start of the run is not also announced (GATE-13).
        """
        if self._busy:
            return "The Converter is still working. Stop it or let it finish, then retry."
        jobs = [job for job in jobs if not job.dest.exists()]
        if not jobs:
            return "Nothing is left to convert: every file is already there."
        from quill.core.speech.ffmpeg import find_ffmpeg

        ffmpeg = find_ffmpeg()  # quietly: the sentence below is the whole answer
        if ffmpeg is None:
            return "Nothing was converted: FFmpeg was not found. Help, Get FFmpeg puts it back."
        noun = "file" if len(jobs) == 1 else "files"
        label = f"Converting the {len(jobs)} {noun} left"
        self._run_jobs(str(ffmpeg), jobs, label, dest, quiet=True)
        return f"{label}. Press Ctrl+Enter or the Stop button to stop."

    def _report_text(
        self, result: BatchResult, total: int, dest: Path, notes: str, seconds: float
    ) -> str:
        lines = [
            f"Conversion report, {time.strftime('%Y-%m-%d %H:%M')}",
            f"Settings: {self.describe_choices()}",
            f"Output folder: {dest}",
            f"Took {int(seconds)} seconds.",
            result.summary(total),
        ]
        if notes:
            lines.append(notes)
        lines.append("")
        # Whole source paths, and output paths under the folder: two files
        # called track01.wav from two discs must be told apart (FUX-04).
        for item in result.results:
            if item.skipped:
                lines.append(f"Not converted (stopped): {item.job.source}")
            elif item.ok:
                lines.append(f"Converted: {item.job.source} -> {_under(item.job.dest, dest)}")
                if item.error:  # on success, a note: where the chapters went, and so on
                    lines.append(f"  Note: {item.error}")
                if item.loudness_summary:
                    lines.append(f"  {item.loudness_summary}")
                lines.extend(f"  Warning: {warning}" for warning in item.output_warnings)
            else:
                lines.append(f"FAILED: {item.job.source}")
                lines.append(f"  Reason: {item.error}")
        return "\n".join(lines)

    def _begin_work(self, label: str, cancel: CancelToken, *, quiet: bool = False) -> None:
        self._busy = True
        self._cancel = cancel
        self._milestone = 0
        self._convert_btn.SetLabel("Stop Converting")
        self._set_progress(0, 1)
        self._set_status(f"{label} started")
        if not quiet:  # quiet: the caller says the start itself (Activity's Retry)
            self._announce(f"{label}. Press Ctrl+Enter or the Stop button to stop.")

    def _end_work(self) -> None:
        self._busy = False
        self._cancel = None
        self._batch_counts = None
        self._convert_btn.SetLabel("Convert")
        self._set_progress(0, 1)
        self._refresh_statusbar()

    def _set_progress(self, current: int, total: int) -> None:
        gauge = getattr(self, "_progress", None)
        if gauge is not None:
            gauge.SetValue(int(gauge.GetRange() * current / total) if total else 0)

    def _note_progress(self, text: str, current: int, total: int) -> None:
        self._set_status(text)
        self._set_progress(current, total)
        pct = int(current * 100 / total) if total else 0
        milestone = pct - pct % 25
        if 0 < milestone < 100 and milestone > self._milestone:
            self._milestone = milestone
            self._announce(f"{milestone} percent")
        if self._tray_icon is not None:
            try:
                icon = self._app_icon or wx.ArtProvider.GetIcon(
                    wx.ART_INFORMATION, wx.ART_OTHER, (16, 16)
                )
                self._tray_icon.SetIcon(icon, f"{_TITLE} -- {text}")
            except Exception:  # noqa: BLE001 - a tooltip must never break a run
                pass

    def _finish_simple(
        self, message: str, folder: Path, *, action: str = "", made: Path | None = None
    ) -> None:
        """A one-file job is over. *made* is the file it wrote, kept in Activity
        with Open Folder; without it, the job is kept as a failure (FUX-04)."""
        self._end_work()
        self._last_output = folder
        self._last_report = message
        self._set_status(message)
        self._announce(message, force=True)
        if action:
            from quill.ui.outcome_report import keep_outcome

            keep_outcome(action, message, path=made, failed=made is None)

    def show_report(self) -> None:
        """The last conversion's full report (Ctrl+R)."""
        from quill.ui.converter_dialogs import show_text

        if not self._last_report:
            self._announce("Nothing has been converted yet in this session.")
            return
        show_text(self, "Conversion Report", self._last_report)

    def open_output_folder(self) -> None:
        """Open the folder the last run wrote to (or will write to) in Explorer."""
        folder = self._last_output
        if folder is None:
            if not self._entries and not self._dest.GetValue().strip():
                self._announce("There is no output folder yet.")
                return
            folder = self._destination()
        if not folder.is_dir():
            self._announce(
                "The output folder does not exist yet; it is made by the first conversion."
            )
            return
        try:
            os.startfile(str(folder))  # type: ignore[attr-defined]  # Windows only
        except (AttributeError, OSError) as error:
            self._announce(f"Could not open the folder: {error}")

    def show_context_help(self) -> None:
        from quill.ui import app_context_help

        app_context_help.show_help(self.frame)

    def show_keyboard_shortcuts(self) -> None:
        from quill.apps.converter_menu import shortcut_list
        from quill.ui.converter_dialogs import show_text

        show_text(
            self, "Keyboard Shortcuts", shortcut_list(self.frame.GetMenuBar(), self._show_hide_key)
        )

    def _show_about(self) -> None:
        show_app_about(
            self,
            f"{_TITLE} {_version()}\n\n"
            "Convert audio and video between formats -- sound to sound, video to "
            "sound, and video to video -- with presets, effects you can preview, "
            "Join into One File and Split by Chapters. Converting happens on this "
            "computer; nothing is uploaded unless you choose Process with Auphonic "
            "and confirm.\n\n"
            "Includes FFmpeg (GPL-3.0), yt-dlp (Unlicense) and mutagen (GPL-2.0).\n\n"
            "Support: support@community-access.org",
            app="converter",
            app_name=_TITLE,
        )

    def edit_tags(self) -> None:
        """Queue > Edit Tags (Ctrl+T): every tag and the cover of the highlighted file.

        The Audio Studio's Tag Editor, shared rather than rebuilt: title,
        artist, album and twenty-three more fields over five pages, and the
        cover art. It writes MP3 (ID3) and M4A/M4B/MP4 tags; other formats are
        refused in words, because writing an ID3 block onto a FLAC or a WAV
        would damage it.
        """
        source = self._preview_source()
        if source is None:
            self._announce("Highlight a file in the queue first.")
            return
        if source.suffix.lower() not in (".mp3", ".m4a", ".m4b", ".mp4"):
            self._show_message_box(
                f"The Tag Editor edits MP3, M4A, M4B and MP4 files. {source.name} is not one "
                "of those; convert it to one of them first -- its tags come along -- and "
                "edit the converted copy.",
                "Tag Editor",
            )
            return
        from quill.ui.audio_studio.tag_editor import open_tags_in_editor

        open_tags_in_editor(self, source)

    def queue_downloaded(self, path: Path) -> None:
        """Convert from URL: the downloaded file joins this window's queue."""
        self.add_paths([path], announce=False)
        self._announce(
            f"Downloaded {path.name}. It is in the queue; press Ctrl+Enter to convert it."
        )

    def _ffmpeg(self) -> str | None:
        from quill.core.speech.ffmpeg import find_ffmpeg

        found = find_ffmpeg()
        if found is None:
            self._show_message_box(
                "Quill Converter cannot find FFmpeg, which does the converting. It is "
                "normally installed with the app; Help > Get FFmpeg puts it back.",
                _TITLE,
            )
        return found


def _under(path: Path, folder: Path) -> str:
    """*path* as it reads under *folder* (``Disc 1\\track01.mp3``), else whole."""
    try:
        return str(path.relative_to(folder))
    except ValueError:
        return str(path)


def _open_folder(folder: Path) -> str:
    """Activity's Open Folder for a batch: the folder it wrote to, if it is still there."""
    if not folder.is_dir():
        return f"{folder} is no longer there."
    wx.LaunchDefaultApplication(str(folder))
    return f"Opened {folder.name}."


def _is_under(path: Path, folder: Path) -> bool:
    try:
        path.resolve().relative_to(folder.resolve())
    except (OSError, ValueError):
        return False
    return True


def _version() -> str:
    from quill.apps.converter import _BUILD, _VERSION
    from quill.core.app_version import describe_version

    return describe_version(_VERSION, build=_BUILD)
