"""Process with Auphonic in Quill Converter: the queue's sound files, and whole
videos (:mod:`quill.core.publish.auphonic_video`), post-produced online through
the person's own Auphonic account.

The one online exception to the Converter's local-first promise, and an
explicit one (``docs/planning/QUILL-Converter-Auphonic-Integration-PRD.md``):
Convert > Process with Auphonic (Ctrl+Shift+A) checks the queue -- off the UI
thread, and without the network -- opens
:class:`~quill.ui.converter_auphonic_dialog.AuphonicDialog` for the choices,
shows one confirmation naming everything that will be sent, and only then
uploads. Convert > Auphonic Work Waiting (Ctrl+Alt+A) lists productions
Auphonic accepted whose results were not fetched, and Resume fetches them.
Neither contacts Auphonic by opening, nor does launching the app.

The job is a Converter job like the others -- the same progress bar, status
line and tray tooltip, the same quarter-way announcements, the same Stop
(Ctrl+Enter), the outcome in the Conversion Report (Ctrl+R) and the folder
behind Ctrl+Shift+F. The lifecycle itself is wx-free
(:mod:`quill.core.publish.auphonic_run`) and every request goes through the
shared client (:mod:`quill.core.publish.auphonic`), the one reviewed egress
site. The API token is the family's one Auphonic credential, in the system's
credential store under :data:`~quill.core.publish.auphonic.CREDENTIAL_TARGET`
-- the same entry the Audio Studio's publish dialog reads and writes.
Unavailable in Safe Mode. Every Auphonic row is hidden, and these commands
decline, until File > Preferences > Auphonic (beta) is checked
(:func:`quill.apps.converter_menu.show_auphonic_rows`); off by default.
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

import wx

from quill.apps import converter_auphonic_storage as storage
from quill.apps.converter_auphonic_history import ConverterAuphonicHistoryMixin
from quill.core.audio.convert import CancelToken
from quill.core.publish.auphonic_plan import (
    FIELDS,
    AuphonicChoices,
    PendingProduction,
    Skipped,
    SourceDetails,
)
from quill.core.publish.auphonic_run import said

_TITLE = "Process with Auphonic"

#: Auphonic in Quill Converter is a work in progress for 1.0.0: it has not had
#: its full live run against a real Auphonic account (release step 2, #2248).
#: While this is True the menu row says so, and so does the question before
#: anything is uploaded. Set it to False once that run has passed.
WORK_IN_PROGRESS = True
WORK_IN_PROGRESS_NOTE = (
    "Processing with Auphonic is a work in progress in this version of Quill "
    "Converter: it has not yet had its full test with a real Auphonic account. "
    "Check the results before you rely on them."
)
_log = logging.getLogger(__name__)
#: How each outcome is said when a batch reports file by file.
_STATE_WORDS = {"waiting": "still at Auphonic"}


class ConverterAuphonicMixin(ConverterAuphonicHistoryMixin):
    """Process with Auphonic and Auphonic Work Waiting. Mixed into the Converter window.

    Production History and the account view come from the base class
    (:mod:`quill.apps.converter_auphonic_history`), so the Converter window's
    own module does not grow.
    """

    # -- Process with Auphonic --------------------------------------------------------

    def process_with_auphonic(self) -> None:
        """Convert > Process with Auphonic (Ctrl+Shift+A)."""
        if self._auphonic_hidden():
            return
        if getattr(self, "_safe_mode", False):
            self._show_message_box("Processing with Auphonic is unavailable in Safe Mode.", _TITLE)
            return
        if self._busy:
            self._announce("A job is already running.")
            return
        paths = [entry for entry, _root in self._entries]
        if not paths:
            self._show_message_box(
                "Add the sound or video files to send to the queue first.", _TITLE
            )
            return
        limit = storage.upload_limit(self._settings)  # the person's own ceiling
        self._run_background_task(
            "Checking the files for Auphonic",
            lambda _progress: inspect_files(paths, limit=limit),
            self._auphonic_inspected,
            exclusive=True,
        )

    def _auphonic_inspected(self, inspected: Any) -> None:
        from quill.core.publish.auphonic_plan import problem
        from quill.ui.converter_auphonic_dialog import ask_choices

        eligible, skipped, details = inspected
        if not eligible:
            reasons = "\n".join(f"{item.path.name}: {item.reason}." for item in skipped)
            self._show_message_box(
                f"None of the queued files can be sent to Auphonic.\n\n{reasons}", _TITLE
            )
            return

        def why_not(choices: AuphonicChoices, token: str) -> str:
            if not token:
                return "Type or paste your Auphonic API token first."
            return problem(choices, eligible)

        single = details.get(eligible[0]) if len(eligible) == 1 else None
        # Which of them are videos, uploaded whole: a fact about the queue that the
        # window, the confirmation and the run all read from the choices.
        videos = tuple(
            found.video_input
            for found in (details.get(path) for path in eligible)
            if found is not None and found.video_input is not None
        )
        answer = ask_choices(
            self,
            eligible,
            skipped=len(skipped),
            initial=replace(self._auphonic_initial(), videos=videos),
            token=load_token(),
            check=start_account_check,
            problem=why_not,
            source_chapters=single.chapters if single is not None else (),
        )
        if answer is None:
            self._set_status("Nothing was sent to Auphonic.")
            return
        choices, token, remember, account = answer
        choices = replace(choices, videos=videos)
        self._remember_auphonic(choices)
        multitrack = choices.mode == "multitrack"
        # The multitrack editor may have reordered, renamed, removed or added tracks.
        files = list(choices.track_files) if multitrack and choices.track_files else eligible
        sync = choices.tracks.master.sync_tracks if multitrack and choices.tracks else None
        ask = (choices, token, remember, account, eligible, skipped, details, files)
        if not sync:
            self._auphonic_confirm(*ask, [])
            return
        # Sync Tracks wants about a minute of shared sound in every track: measure
        # the lengths off the UI thread, then say so in the confirmation (#2200).
        from quill.core.publish.auphonic_credit import probe_seconds
        from quill.core.publish.auphonic_sync import length_warning, measure_tracks

        names = choices.tracks.ids if choices.tracks else []

        def warn(lengths: Any) -> None:
            self._auphonic_confirm(*ask, [length_warning(sync, names, lengths)])

        self._run_background_task(
            "Measuring the tracks",
            lambda _progress: measure_tracks(files, probe_seconds),
            warn,
            exclusive=True,
        )

    def _auphonic_confirm(
        self,
        choices: AuphonicChoices,
        token: str,
        remember: bool,
        account: str,
        eligible: list[Path],
        skipped: list[Skipped],
        details: dict[Path, SourceDetails],
        files: list[Path],
        warnings: list[str],
    ) -> None:
        """The one confirmation, then the upload (the second half of Process with Auphonic)."""
        from quill.core.publish.auphonic_plan import confirmation_text, tracks_choose_settings
        from quill.ui.converter_auphonic_dialog import confirm

        dest = self._destination()
        place = storage.place_for(self._settings)  # where the person wants results
        multitrack = choices.mode == "multitrack"
        text = confirmation_text(
            choices,
            files,
            skipped,
            dest,
            account=account,
            track_plan=choices.tracks
            if multitrack and tracks_choose_settings(choices.tracks)
            else None,
            warnings=warnings,
            place=place,
        )
        if WORK_IN_PROGRESS:
            text = f"{WORK_IN_PROGRESS_NOTE}\n\n{text}"
        if not confirm(self, text):
            self._announce("Nothing was sent to Auphonic.")
            return
        if remember and not save_token(token):
            self._announce(
                "Your Auphonic token could not be stored on this computer, so it is "
                "used for this run only."
            )
        count = len(files)
        label = (
            f"Sending {choices.title} to Auphonic as one multitrack production"
            if choices.mode == "multitrack"
            else f"Sending {count} file{'s' if count != 1 else ''} to Auphonic"
        )
        self._auphonic_run(
            token,
            lambda runner: runner.send(choices, eligible, dest, details=details.get),
            label,
            place.root(dest, files),
            skipped=skipped,
            heading=text,
        )

    def _auphonic_initial(self) -> AuphonicChoices:
        from quill.core.publish.auphonic_outputs import kept_bitrate

        s = self._settings
        return AuphonicChoices(
            mode=s.auphonic_mode,
            preset_uuid=s.auphonic_preset,
            preset_label=s.auphonic_preset_name,
            processing=s.auphonic_processing,
            denoise=s.auphonic_denoise,
            output_format=s.auphonic_format,
            # A remembered rate the format no longer offers is the format's default.
            bitrate=kept_bitrate(s.auphonic_format, s.auphonic_bitrate),
            only_mine=s.auphonic_only_mine,
        )

    def _remember_auphonic(self, choices: AuphonicChoices) -> None:
        s = self._settings
        # The field-by-field choices are for this submission only (like the tracks),
        # so what is remembered for next time is the plain preset.
        kept = "preset" if choices.processing == FIELDS else choices.processing
        s.auphonic_mode, s.auphonic_processing = choices.mode, kept
        s.auphonic_preset, s.auphonic_preset_name = choices.preset_uuid, choices.preset_label
        s.auphonic_denoise, s.auphonic_format = choices.denoise, choices.output_format
        s.auphonic_only_mine, s.auphonic_bitrate = choices.only_mine, choices.bitrate
        self._remember()

    # -- Auphonic Work Waiting --------------------------------------------------------

    def show_auphonic_work(self) -> None:
        """Convert > Auphonic Work Waiting (Ctrl+Alt+A): read locally, Resume contacts Auphonic."""
        from quill.core.publish.auphonic_plan import load_pending, pending_path, remove_pending
        from quill.ui.converter_auphonic_dialog import ask_resume

        if self._auphonic_hidden():
            return
        if getattr(self, "_safe_mode", False):
            self._show_message_box("Processing with Auphonic is unavailable in Safe Mode.", _TITLE)
            return
        if self._busy:
            self._announce("A job is already running.")
            return
        store = pending_path()
        records = load_pending(store)
        if not records:
            self._announce("No Auphonic work is waiting.")
            return

        def dismiss(record: PendingProduction) -> None:
            remove_pending(store, record.uuid)
            self._announce(f"Forgot {record.title}. It is still in your Auphonic account.")

        chosen = ask_resume(self, records, dismiss=dismiss)
        if not chosen:
            return
        token = load_token()
        if not token:
            self._show_message_box(
                "Fetching these needs your Auphonic API token, and none is stored. Open "
                "Process with Auphonic, enter the token with Remember checked, cancel at "
                "the confirmation, and resume again.",
                _TITLE,
            )
            return
        noun = "production" if len(chosen) == 1 else "productions"
        self._auphonic_run(
            token,
            lambda runner: runner.resume(chosen),
            f"Fetching {len(chosen)} {noun} from Auphonic",
            storage.fetched_folder(self._settings, [record.out_dir for record in chosen]),
        )

    def _note_pending_auphonic(self) -> None:
        """At launch: say pending work exists, from the local file only.

        Silent while Auphonic (beta) is off: the work is kept, not mentioned.
        """
        from quill.core.publish.auphonic_plan import load_pending, pending_path

        if not self._settings.auphonic_beta:
            return
        count = len(load_pending(pending_path()))
        if not count:
            return
        noun = "production is" if count == 1 else "productions are"
        message = f"{count} Auphonic {noun} waiting to be fetched. Press Ctrl+Alt+A to see them."
        self._set_status(message)
        wx.CallLater(1500, self._announce, message)

    def _converter_purpose(self, title: str) -> str:
        """F1's purpose for *title*; the main window's names Auphonic only while it is on."""
        from quill.core.converter_surface_help import purpose_for_title

        return purpose_for_title(title, auphonic=bool(self._settings.auphonic_beta))

    # -- the run --------------------------------------------------------------------------

    def _auphonic_run(
        self,
        token: str,
        work: Any,
        label: str,
        dest: Path,
        *,
        skipped: list[Skipped] | tuple[Skipped, ...] = (),
        heading: str = "",
        door: str = "",
    ) -> None:
        from quill.core.publish.auphonic_history import history_path
        from quill.core.publish.auphonic_plan import pending_path
        from quill.core.publish.auphonic_run import FAILED, Runner, RunResult

        cancel = CancelToken()
        self._begin_work(label, cancel)
        started = time.monotonic()

        def on_outcome(outcome: Any, index: int, total: int) -> None:
            if total > 1:  # one file's outcome is the final summary itself
                words = _STATE_WORDS.get(outcome.state, outcome.state)
                wx.CallAfter(self._announce, f"{index + 1} of {total}: {outcome.name}, {words}.")

        runner = Runner(
            token,
            pending_path(),
            on_progress=lambda text, fraction: wx.CallAfter(
                self._note_progress, text, int(fraction * 1000), 1000
            ),
            on_outcome=on_outcome,
            on_warning=lambda text: wx.CallAfter(self._announce, text, force=True),
            is_cancelled=cancel.is_cancelled,
            check_credits=True,  # #2180: no upload Auphonic would refuse for credits
            history=history_path(),  # Production History (Ctrl+Alt+H) records each one
            report_fetch=_report_reader(),  # one read of Auphonic's report as each ends (#2183)
            upload_limit=storage.upload_limit(self._settings),
            place=storage.place_for(self._settings),
        )
        if door:
            runner.waiting_door = door

        def worker() -> None:
            try:
                result = work(runner)
            except Exception as error:  # noqa: BLE001 - reported in words on the UI thread
                _log.exception("Auphonic run failed")
                from quill.core.publish.auphonic_run import Outcome

                result = RunResult([Outcome(label, FAILED, f"Auphonic work failed: {said(error)}")])
            wx.CallAfter(
                self._auphonic_done,
                result,
                dest,
                list(skipped),
                heading,
                time.monotonic() - started,
            )

        threading.Thread(target=worker, daemon=True, name="converter-auphonic").start()

    def _auphonic_done(
        self, result: Any, dest: Path, skipped: list[Skipped], heading: str, seconds: float
    ) -> None:
        from quill.core.publish.auphonic_run import SAVED

        self._end_work()
        summary = result.summary()
        if skipped:
            summary += (
                f" {len(skipped)} queued item{'s were' if len(skipped) != 1 else ' was'} not sent."
            )
        saved = [item for item in result.outcomes if item.state == SAVED and item.files]
        if len(result.outcomes) > 1 or any(item.state != SAVED for item in result.outcomes):
            summary += " Press Ctrl+R for the report."
        open_now = bool(saved) and self._settings.open_folder_when_done
        if saved and not open_now:
            summary += " Ctrl+Shift+F opens the folder."
        lines = [
            f"Auphonic report, {time.strftime('%Y-%m-%d %H:%M')}",
            f"Took {int(seconds)} seconds.",
            result.summary(),
            "",
            *result.report_lines(),
        ]
        if skipped:
            lines += ["", "Not sent:"] + [f"  {item.path.name}: {item.reason}." for item in skipped]
        if heading:
            lines += ["", "What was confirmed:", heading]
        self._last_report = "\n".join(lines)
        if len(saved) == 1 and saved[0].files:
            self._last_output = saved[0].files[0].parent
        else:
            self._last_output = dest
        self._set_status(summary)
        self._announce(summary, force=True)
        # Kept in Activity with Open Folder (FUX-04): said once, reachable after.
        from quill.ui.outcome_report import keep_outcome

        keep_outcome(
            "Process with Auphonic",
            summary,
            path=self._last_output if saved else None,
            failed=not saved,
            partial=bool(saved) and len(saved) < len(result.outcomes),
        )
        if open_now:
            self.open_output_folder()


# -- wx-free helpers (module level so tests can replace them) ----------------------------


def inspect_files(
    paths: list[Path], *, limit: int | None = None
) -> tuple[list[Path], list[Skipped], dict[Path, SourceDetails]]:
    """Which queued files may be sent, and what each passes through. No network.

    ffprobe answers whether a file holds a moving picture (a cover image does
    not count), how long it is, and reads its title, artist, album and
    chapters. A file with a picture is a video and is uploaded whole; its size
    and length go into the confirmation. Without ffprobe, the extension decides
    and Auphonic reads the file's own tags. *limit* is the most one upload may
    be, in bytes (the person's setting); ``None`` is Quill Converter's own 8 GB.
    """
    from quill.core.audio.media_probe import probe
    from quill.core.publish.auphonic_plan import check_inputs
    from quill.core.publish.auphonic_video import VIDEO_INPUT_EXTENSIONS, VideoInput

    eligible, skipped = check_inputs(paths, videos=True, limit=limit)
    details: dict[Path, SourceDetails] = {}
    for path in eligible:
        info = probe(path)
        pictured = (
            any(stream.kind == "video" for stream in info.streams)
            if info.streams
            else path.suffix.lower() in VIDEO_INPUT_EXTENSIONS
        )
        try:
            size = path.stat().st_size
        except OSError:
            size = 0
        tags = info.tags
        details[path] = SourceDetails(
            title=tags.get("title", ""),
            artist=tags.get("artist", ""),
            album=tags.get("album", ""),
            chapters=tuple((chapter.start_s, chapter.title) for chapter in info.chapters),
            video_input=VideoInput(path, size, info.duration_s if info.duration_s > 0 else None)
            if pictured
            else None,
        )
    return eligible, skipped, details


def check_account(token: str) -> tuple[list[Any], Any]:
    """The account check: presets and credits. Never uploads anything."""
    from quill.core.publish import auphonic

    return auphonic.list_presets(token), auphonic.account_info(token)


def start_account_check(token: str, deliver: Any) -> None:
    """Run :func:`check_account` off the UI thread; ``deliver(presets, info, error)`` on it."""

    def worker() -> None:
        try:
            presets, info = check_account(token)
        except Exception as error:  # noqa: BLE001 - said in words on the UI thread
            wx.CallAfter(deliver, None, None, said(error))
            return
        wx.CallAfter(deliver, presets, info, "")

    threading.Thread(target=worker, daemon=True, name="converter-auphonic-check").start()


def load_token() -> str:
    """The family's one stored Auphonic token, or ``""``."""
    try:
        from quill.core.publish.auphonic import CREDENTIAL_TARGET
        from quill.platform.windows.credential_manager import load_generic_credential

        credential = load_generic_credential(CREDENTIAL_TARGET)
    except Exception:  # noqa: BLE001 - no credential store here
        return ""
    return (credential.secret or "").strip() if credential is not None else ""


def save_token(token: str) -> bool:
    """Store *token* where the Audio Studio keeps it too (never in settings or logs).

    ``True`` only when the credential store took it. ``save_generic_credential``
    returns nothing and raises on every failure (``OSError`` from CredWriteW,
    ``RuntimeError`` off Windows, ``ValueError`` for a bad target), so any
    exception means nothing was stored and the caller must not say it was.
    """
    try:
        from quill.core.publish.auphonic import CREDENTIAL_TARGET
        from quill.platform.windows.credential_manager import save_generic_credential

        save_generic_credential(CREDENTIAL_TARGET, token, user_name="auphonic")
    except Exception:  # noqa: BLE001 - reported to the caller as False
        _log.warning("Could not store the Auphonic token in the credential manager")
        return False
    return True


def _report_reader() -> Any:
    """The report reader for a real run, or ``None`` when the client is a stand-in.

    The reader asks Auphonic itself, so a run driven by a scripted client must
    not get it: its report would be fetched over a real connection.
    """
    from types import ModuleType

    from quill.core.publish import auphonic_run
    from quill.core.publish.auphonic_report import fetch_report

    return fetch_report if isinstance(auphonic_run._default_client(), ModuleType) else None
