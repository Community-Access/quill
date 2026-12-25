"""Transcribe a Recording: dictation's engines on a recording, in the background.

Shared by QUILL and QUILL Lite, like every dictation command: QUILL Lite mixes
it in through :class:`~quill.ui.windows_dictation_commands.WindowsDictationMixin`,
and QUILL reaches it on the same key (Shift+F5) through its adapter, which
answers two hooks and has no command of its own.

**What happens.** The window (:mod:`quill.ui.dictation_transcribe_dialog`)
asks for the recording, model, language and transcription options. The work
runs on the editor's task manager -- never on the interface thread -- in
:class:`~quill.core.windows_dictation.file_transcribe.FileTranscriber`, so the
person keeps editing while it runs. Several recordings wait their turn and run
one after another. Progress and outcomes are retained in Notifications. A
successful transcript is saved privately and opened only when its notice is
activated.

**What is heard** (GATE-13: only what the screen reader cannot know):

* one sentence when it starts ("Transcribing meeting.mp3 in the background");
* the percentage at each quarter, quietly, and the same percentage in the
  status bar as it moves (never spoken more often than that);
* the ending, told once (:mod:`quill.ui.transcription_notify`): spoken and
  brailled when the app is in front ("Transcribed meeting.mp3: 12 minutes,
  1,804 words, 3 speakers, in 3 minutes. Open Notifications (Help,
  Notifications) to read the transcript."), a Windows notification when it is
  not, and spoken without cutting in when no notification could be shown;
  a failure carries its plain reason and the next step;
* the error tone on failure.

Every result, finished or failed, is also kept in Activity, so a sentence said
while the person was elsewhere is still there to read.

**OpenAI, Google Gemini and Microsoft Azure** are offered only with the
person's own key, outside Safe Mode, and each asks before a recording is sent
(:func:`~quill.core.windows_dictation.cloud_files.consent_for`; No is the
default). **Set Up Cloud Transcription** (:meth:`cmd_cloud_transcription_setup`)
is where the keys are saved, tested and removed; the window is
:mod:`quill.ui.cloud_transcription_setup`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import wx

from quill.core.transcription.recording_output import Episode
from quill.ui import transcription_queue_runtime as queue_runtime
from quill.ui.transcribe_find_speakers import should_remember

__all__ = ["DictationTranscribeMixin", "queue_text"]

_Entry = queue_runtime.Entry
_Queue = queue_runtime.RuntimeQueue
_TranscriptPersistenceError = queue_runtime.TranscriptPersistenceError
_QUEUE = _Queue()


def queue_text(host: Any | None = None) -> str:
    """What is being transcribed now, for the window's status line ("" when nothing)."""
    return queue_runtime.queue_text(host)


def _hinted(host: Any, job: Any, hint: str) -> Any:
    """*job* with its hint (*hint*, then My Words and Phrases), for a model that
    takes names; any other job as it was."""
    from dataclasses import replace

    from quill.core.windows_dictation.hinted_engine import job_hint, takes_names

    if not takes_names(job.model):
        return job
    return replace(job, hint=job_hint(job.model, hint, host._transcribe_keywords()))


class DictationTranscribeMixin:
    """The Transcribe a Recording command and its background runner."""

    # -- hooks: QUILL Lite's answers; QUILL overrides them ------------------- #

    def _dictation_task_manager(self) -> Any:
        """The app's one task manager, made the first time it is needed."""
        app = getattr(self, "app", None)
        manager = getattr(app, "task_manager", None)
        if manager is None:
            from quill.stability.task_manager import TaskManager

            manager = TaskManager(max_workers=2)
            if app is not None:
                app.task_manager = manager
        return manager

    # -- the command ----------------------------------------------------------- #

    def cmd_transcribe_audio_file(
        self,
        paths: list[Path] | None = None,
        *,
        episode: Episode | None = None,
        speaker_count: int = 0,
        purpose: str = "",
        hint: str = "",
    ) -> None:
        """Choose a recording and a model; the text arrives when it is ready.

        *hint* is the words the recording is likely to hold (QUILL Cast: the
        show, the episode and its people); only Whisper with names hears it."""
        from quill.core.transcription import reader_store
        from quill.ui.dictation_transcribe_dialog import (
            STOP_TRANSCRIBING,
            TranscribeFileDialog,
            job_for,
        )
        from quill.ui.transcribe_options import OutputChoice
        from quill.ui.transcription_queue_host import safe_mode

        preferences = self._dictation_preferences()  # type: ignore[attr-defined]
        initial = OutputChoice.defaults(self._dictation_app_name(), episode)
        dialog = TranscribeFileDialog(
            self._dictation_parent(),  # type: ignore[attr-defined]
            language=preferences.speech_language,
            saved_model=getattr(preferences, "engine", ""),
            safe_mode=lambda: purpose == "radio-safe" or safe_mode(self),
            paths=paths or (),
            result=initial,
            speaker_count=speaker_count,
            purpose=purpose,
            load_openai=purpose != "offline",
            running=queue_text(self),
            sample_job=lambda choice, path: (
                _hinted(self, job_for(choice, path, preferences), hint),
                preferences.rewrite,
            ),
            announce=self._dictation_say,  # type: ignore[attr-defined]
            find_speakers=bool(getattr(preferences, "find_speakers", False)),
            setup_cloud=None
            if purpose in ("offline", "wordpress")
            else lambda parent: self.cmd_cloud_transcription_setup(parent=parent),
        )
        try:
            answer = self._dictation_run_modal(dialog, "Transcribe a Recording")  # type: ignore[attr-defined]
            choice = dialog.choice() if answer == wx.ID_OK else None
        finally:
            dialog.Destroy()
        if answer == STOP_TRANSCRIBING:
            self._transcribe_stop()
            return
        if choice is None:
            return
        from quill.core.windows_dictation.cloud_file_consent import terms_for
        from quill.ui.transcription_queue_record import ask_to_send

        if not choice.model.cloud and should_remember(
            choice.find_speakers, bool(getattr(preferences, "find_speakers", False))
        ):
            self._transcribe_remember_speakers(choice.find_speakers)
        keywords: tuple[str, ...] = ()
        if choice.model.cloud:
            keywords = terms_for(choice.model.id, self._transcribe_keywords())
        jobs, scopes = [], []
        sources = dict(getattr(choice, "sources", ()))
        lengths = dict(getattr(choice, "lengths", ()))
        for path in choice.paths:
            job = _hinted(self, job_for(choice, path, preferences, keywords), hint)
            scope = (
                ask_to_send(
                    self, job, measured_seconds=lengths.get(path, 0.0), source=sources.get(path, ())
                )
                if choice.model.cloud
                else ""
            )
            if choice.model.cloud and not scope:
                continue
            jobs.append(job)
            scopes.append(scope)
        if not jobs:
            return
        if getattr(choice, "output", None) is not None and not reader_store.remember_format(
            self._dictation_app_name(), choice.output.format
        ):
            self._dictation_say("The output format could not be remembered.")  # type: ignore[attr-defined]
        if getattr(choice, "output", None) is not None:
            # The Cast library reopens the shared reader from the episode.
            # Persist only display changes the user made in this dialog.
            current = reader_store.load_options()
            chosen = choice.output.render_options(current)
            if chosen != initial.output.render_options(current) and chosen != current:
                try:
                    reader_store.save_options(chosen)
                except OSError:
                    self._dictation_say("The display options could not be remembered.")  # type: ignore[attr-defined]
        after_download = getattr(choice, "after_download", "")
        entries = queue_runtime.enqueue_many(
            jobs,
            self,
            preferences.rewrite,
            cloud_approved=choice.model.cloud,
            scopes=scopes,
            after_download=after_download,
        )
        if after_download:
            if entries and not entries[0].operation:
                entries[0].after_download = ""
                self._dictation_say(f"Model ready. Your {after_download} is queued.")  # type: ignore[attr-defined]
            return
        if _QUEUE.current is not None:
            count = len(_QUEUE.waiting)
            self._dictation_say(  # type: ignore[attr-defined]
                f"Added to the queue; {count} recording{'s' if count != 1 else ''} waiting."
            )
            return
        queue_runtime.resume(self)

    # -- pieces ------------------------------------------------------------------ #

    def _transcribe_remember_speakers(self, value: bool) -> None:
        """Keep Find speakers for next time, in this program only (it is one of
        the family-local dictation settings). QUILL Transcribe overrides this."""
        settings = self._dictation_settings()  # type: ignore[attr-defined]
        settings.windows_dictation_find_speakers = bool(value)
        self._dictation_save_settings()  # type: ignore[attr-defined]

    def cmd_cloud_transcription_setup(self, parent: Any = None, *, service_id: str = "") -> None:
        """Set Up Cloud Transcription: save, test or remove a cloud service's key.

        Refused in Safe Mode with one sentence, before the window opens.
        """
        from quill.core.windows_dictation.cloud_files import SAFE_MODE_SENTENCE
        from quill.ui.transcription_queue_host import safe_mode

        if safe_mode(self):
            self._dictation_say(SAFE_MODE_SENTENCE)  # type: ignore[attr-defined]
            return
        from quill.ui.cloud_transcription_setup import TITLE, CloudTranscriptionSetupDialog

        dialog = CloudTranscriptionSetupDialog(
            parent if parent is not None else self._dictation_parent(),  # type: ignore[attr-defined]
            service_id=service_id,
            announce=self._dictation_say,  # type: ignore[attr-defined]
        )
        try:
            self._dictation_run_modal(dialog, TITLE)  # type: ignore[attr-defined]
        finally:
            dialog.Destroy()

    def _transcribe_keywords(self) -> tuple[str, ...]:
        from quill.core.windows_dictation.profile import load

        try:
            return tuple(load(self._dictation_profile_path()).vocabulary)  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 - no words is a fine answer
            return ()

    def _transcribe_stop(self) -> None:
        current = _QUEUE.current
        name = current.job.path.name if current is not None and current.host is self else ""
        waiting, current = queue_runtime.stop(self)
        if not current and not waiting:
            self._dictation_say("Nothing is being transcribed.")  # type: ignore[attr-defined]
            return
        plural = "s" if waiting != 1 else ""
        extra = f", and {waiting} waiting recording{plural} canceled" if waiting else ""
        if current and name:
            self._dictation_say(f"Stopping the transcription of {name}{extra}.")  # type: ignore[attr-defined]
        elif waiting:
            self._dictation_say(  # type: ignore[attr-defined]
                f"Canceled {waiting} waiting recording{plural}."
            )

    def _dictation_data_dir(self) -> Path:
        app = getattr(self, "app", None)
        if getattr(app, "frames", None) is not None:
            app_data = getattr(app, "data_dir", None)
            if app_data is not None:
                return Path(app_data)
            from quill.core.lite.paths import data_dir

            return data_dir()
        from quill.core.paths import app_data_dir

        return app_data_dir()

    def _dictation_notification_path(self) -> Path:
        from quill.core.notifications import notifications_path

        return notifications_path(self._dictation_data_dir())

    def _dictation_app_name(self) -> str:
        if getattr(getattr(self, "app", None), "frames", None) is not None:
            from quill.core.lite import APP_NAME

            return APP_NAME
        return "QUILL"

    def _dictation_open_transcript(self, path: Path) -> None:
        from quill.ui.recording_delivery import open_result

        if not open_result(self, path):
            self._dictation_open_file(path)  # type: ignore[attr-defined]

    # -- how a result is told (quill.ui.transcription_notify) ------------------ #

    def _notification_settings(self) -> Any:
        """Whose switches and ``action_feedback`` answer: this editor's own."""
        return self._dictation_settings()  # type: ignore[attr-defined]

    def _dictation_say_background(self, text: str) -> None:
        """A result that arrived while the person was elsewhere: spoken and
        brailled without cutting off whatever they are listening to."""
        self._announce(text, interrupt=False)  # type: ignore[attr-defined]

    def _dictation_notifications_where(self) -> str:
        """Where Notifications is, for the sentence that sends you there."""
        return "Help, Notifications"

    def _dictation_new_document(self, text: str, name: str) -> None:
        """*text* in a new, untitled document, said with the recording's name."""
        _host, control = self._dictation_open_transcript_document()  # type: ignore[attr-defined]
        control.SetValue(text)
        control.SetInsertionPoint(0)
        self._dictation_say(f"Transcript of {name} opened in a new document.")  # type: ignore[attr-defined]

    def _dictation_job_name(self, job_id: str) -> str:
        """ "Episode 212.mp3": the recording a queued job transcribed, or ``""``."""
        if not job_id:
            return ""
        try:
            from quill.core.windows_dictation.file_queue import TranscriptionQueue

            job = TranscriptionQueue(self._dictation_data_dir()).get(job_id)
        except Exception:  # noqa: BLE001 - an unreadable queue is a job we cannot name
            return ""
        source = str(getattr(job, "source_path", "") or "")
        return Path(source).name if source else ""

    def open_dictation_notifications(self) -> None:
        from quill.ui.notification_center import open_notification_center

        open_notification_center(
            self,
            on_open=self.open_notification_target,
            path=self._dictation_notification_path(),
        )

    def cmd_read_transcript(self) -> None:
        """Read a local transcript without starting a job or changing a document."""
        from quill.ui.transcript_reader_open import choose_file

        choose_file(self)

    def cmd_open_transcriptions(self) -> None:
        """Progress...: every long background job, in the shared Progress window."""
        from quill.ui.work_progress_commands import open_progress_window

        open_progress_window(self)

    def cmd_say_progress(self) -> None:
        """Say Progress: what the Progress cell says, in full words, opening nothing."""
        from quill.ui.work_progress_commands import say_progress

        say_progress(self)

    def open_notification_target(self, target: str) -> None:
        """Open a saved dictation transcript only after its notice is activated.

        Failures and model downloads lead to the exact job in Progress.
        """
        from quill.core import notification_targets

        target = str(target)
        from quill.ui.ai_task_notify import open_target as open_ai_task

        if open_ai_task(self, target):  # an AI task notice: its window comes forward (#2559)
            return None
        opener = getattr(self, "open_github_accounts_notice", None)  # github_token_expiry
        if target == "github-accounts" and callable(opener):
            return opener()
        kind, value = notification_targets.parse(target)
        jobs = {
            notification_targets.KIND_TRANSCRIPTION_JOB: "transcription",
            notification_targets.KIND_MODEL_DOWNLOAD: "download",
        }
        if kind in jobs:
            from quill.ui.notification_open import NOTHING_TO_OPEN
            from quill.ui.transcription_notify import open_job_progress

            if not open_job_progress(self, value, jobs[kind]):
                self._dictation_say(NOTHING_TO_OPEN)  # type: ignore[attr-defined]
            return None
        identifier, job_id = notification_targets.transcript_parts(target)
        if not identifier:
            self._dictation_say("This notification has no transcript to open.")  # type: ignore[attr-defined]
            return
        path = self._dictation_data_dir() / "dictation" / "transcripts" / f"{identifier}.txt"
        from quill.ui.recording_delivery import open_result, read_saved_text

        if open_result(self, path, job_id=job_id):
            return
        text = read_saved_text(path, self._dictation_say)  # type: ignore[attr-defined]
        if text is None:
            return
        # The text, in a new untitled document named for the recording -- never
        # the private store's own file, whose name is 32 hex digits.
        name = self._dictation_job_name(job_id) or "the recording"
        review = getattr(self, "_review_saved_transcript", None)
        if callable(review):
            review(text, name, path)
        else:
            self._dictation_new_document(text, name)

    def _dictation_save_transcript(self, text: str) -> str:
        from quill.ui.transcription_queue_host import save_transcript

        try:
            return save_transcript(self._dictation_data_dir(), text)
        except Exception as error:
            raise _TranscriptPersistenceError(str(error)) from error
