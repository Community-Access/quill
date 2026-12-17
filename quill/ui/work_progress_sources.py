"""Where a host's background work comes from, and what can be done to it.

The Progress window (:mod:`quill.ui.work_progress_window`), the status cells
and Say Progress all ask one question -- what is running, queued and finished
on this host's data root -- and act on a job the same few ways: Stop, Retry,
Forget, Move Up and Down, Open Result, Open Folder. This module answers for
every app:

* **QUILL, QUILL Cast, QUILL Transcribe and QUILL Lite** run transcriptions, so their
  actions go through the queue runtime (:mod:`quill.ui.transcription_queue_runtime`),
  which also stops or reorders the job in this process. QUILL Lite's queue is
  its own private one (its own data root), found the same way.
* **Quill Radio** only watches. It reads the family data root
  QUILL and Transcribe share, and act on the durable queue directly: a Stop is
  seen by the app running the job within a second, and a Retry is picked up by
  the next app that runs the queue.
* **Model downloads and other kinds** come from
  :class:`~quill.core.work_progress_store.WorkStore`; Retry for a kind goes to
  whatever registered for it with :func:`register_retry`.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.work_progress import (
    DONE,
    FAILED,
    FINISHED,
    KIND_MODEL_DOWNLOAD,
    KIND_TRANSCRIPTION,
    QUEUED,
    RUNNING,
    STOPPED,
    WorkItem,
    ordered,
)
from quill.core.work_progress_store import WorkStore, from_transcription_job

__all__ = [
    "WorkSource",
    "app_name",
    "data_dir",
    "register_retry",
    "say",
    "source_for",
]

#: kind -> retry(host, item, extra) -> a sentence, or "" when it could not.
_RETRY: dict[str, Callable[[Any, WorkItem, dict[str, Any]], str]] = {}


def register_retry(kind: str, handler: Callable[[Any, WorkItem, dict[str, Any]], str]) -> None:
    """Let the Progress window's Retry start a finished job of *kind* again."""
    _RETRY[kind] = handler


def _durable(host: Any) -> Any:
    from quill.ui.transcription_queue_host import durable_host

    return durable_host(host)


def runs_transcriptions(host: Any) -> bool:
    """Whether this host can run the queue itself (it has the dictation hooks)."""
    owner = _durable(host)
    return callable(getattr(owner, "_dictation_task_manager", None)) and callable(
        getattr(owner, "_dictation_data_dir", None)
    )


def data_dir(host: Any) -> Path:
    """The data root whose queue and store this host shows."""
    owner = _durable(host)
    found = getattr(owner, "_dictation_data_dir", None)
    if callable(found):
        return Path(found())
    from quill.core.paths import app_data_dir

    return Path(app_data_dir())


def app_name(host: Any) -> str:
    """The name this host's jobs are recorded under ("QUILL Lite")."""
    owner = _durable(host)
    named = getattr(owner, "_dictation_app_name", None)
    if callable(named):
        try:
            return str(named())
        except Exception:  # noqa: BLE001 - a name is a nicety
            return ""
    return str(
        getattr(host, "app_title", "")
        or getattr(host, "_app_title", "")
        or getattr(host, "_app_sounds_name", "")
        or ""
    )


def say(host: Any, text: str, *, quiet: bool = False) -> None:
    """Through the host's announcement service, which speaks and brailles.

    *quiet* is for news the user did not ask for (a job another app finished):
    it takes the path Quiet Mode and Meeting Mode may hold back. An answer to a
    key press, and every failure, is said in full.
    """
    owner = _durable(host)
    routes = ((owner, "_dictation_say"), (host, "_announce"), (owner, "_announce"))
    if quiet:
        routes = ((owner, "_dictation_say_quietly"), (host, "_announce"), (owner, "_announce"))
    for candidate, name in routes:
        route = getattr(candidate, name, None)
        if callable(route):
            route(text)
            return


class WorkSource:
    """One host's view of its data root's background work."""

    def __init__(self, host: Any) -> None:
        self.host = host
        self.root = data_dir(host)
        self.store = WorkStore(self.root)
        self._queue: Any = None

    @property
    def queue(self) -> Any:
        if self._queue is None:
            if runs_transcriptions(self.host):
                from quill.ui.transcription_queue_repository import repository_for

                self._queue = repository_for(self.host)
            else:
                from quill.core.windows_dictation.file_queue import TranscriptionQueue

                self._queue = TranscriptionQueue(self.root)
        return self._queue

    def items(self) -> list[WorkItem]:
        """Running first, then queued, then the recent history. Raises OSError."""
        made = [from_transcription_job(job) for job in self.queue.jobs()]
        made.extend(self.store.items())
        return ordered(made)

    # -- what each button may do -------------------------------------------

    @staticmethod
    def can_stop(item: WorkItem) -> bool:
        return item.active and item.can_stop

    @staticmethod
    def can_pause(item: WorkItem) -> bool:
        return (
            item.state == RUNNING
            and item.can_pause
            and item.progress.step not in {"saving", "formatting", "installing", "verifying"}
        )

    @staticmethod
    def can_retry(item: WorkItem) -> bool:
        if item.state not in {FAILED, STOPPED} or not item.can_retry:
            return False
        return item.kind == KIND_TRANSCRIPTION or item.kind in _RETRY

    @staticmethod
    def can_forget(item: WorkItem) -> bool:
        return item.state in FINISHED

    @staticmethod
    def can_move(item: WorkItem) -> bool:
        return item.kind == KIND_TRANSCRIPTION and item.state == QUEUED

    @staticmethod
    def result_path(item: WorkItem) -> Path | None:
        if item.kind != KIND_TRANSCRIPTION or item.state != DONE:
            return None
        found = item.progress.output_path
        try:
            return Path(found) if found and Path(found).is_file() else None
        except (OSError, TypeError, ValueError):
            return None

    @staticmethod
    def folder(item: WorkItem) -> Path | None:
        """What Open Folder shows selected in File Explorer: the result, else the source."""
        for candidate in (item.progress.output_path, item.source_path):
            if candidate:
                return Path(candidate)
        return None

    # -- the actions; each returns the sentence to say ----------------------

    def toggle_pause(self, item: WorkItem) -> str:
        """Address one running job. A reader in another app can resume it."""
        target = self.queue if item.kind == KIND_TRANSCRIPTION else self.store
        try:
            if self.can_pause(item) and target.set_paused(item.id, not item.pause):
                if item.pause:
                    return f"Resuming {item.title}."
                return f"Pausing {item.title} at the next break."
        except OSError:
            return "The progress file is busy. Try again."
        return f"{item.title} cannot change state now."

    def stop(self, item: WorkItem) -> str:
        if item.kind != KIND_TRANSCRIPTION:
            done = self.store.request_stop(item.id)
        elif runs_transcriptions(self.host):
            from quill.ui import transcription_queue_runtime as runtime

            done = runtime.cancel_waiting(item.id, self.host)
        else:
            done = self.queue.stop(
                item.id, "Stopped." if item.state != QUEUED else "Stopped waiting."
            )
        if not done:
            return f"{item.title} cannot be stopped now."
        if item.state == QUEUED:
            return f"Removed {item.title} from the queue."
        return f"Stopping {item.title}."

    def retry(self, item: WorkItem) -> str:
        if item.kind != KIND_TRANSCRIPTION:
            handler = _RETRY.get(item.kind)
            extra = self.store.extra(item.id)
            if item.kind == KIND_MODEL_DOWNLOAD and extra.get("source"):
                from quill.ui.model_transfer_progress import retry_transfer

                return retry_transfer(self.host, extra)
            said = handler(self.host, item, extra) if handler else ""
            return said or f"{item.title} cannot be tried again now."
        if runs_transcriptions(self.host):
            from quill.ui import transcription_queue_runtime as runtime

            if runtime.retry(item.id, self.host):
                return f"Queued {item.title} to try again."
        elif self.queue.retry(item.id):
            return (
                f"Queued {item.title} to try again. QUILL or QUILL Transcribe runs it "
                "the next time either one transcribes."
            )
        return f"{item.title} cannot be tried again now."

    def forget(self, item: WorkItem) -> str:
        if item.kind == KIND_TRANSCRIPTION:
            done = self.queue.remove(item.id)
        else:
            done = self.store.remove(item.id)
        if done:
            return f"Forgot {item.title}."
        return f"{item.title} is still running and cannot be forgotten."

    def move(self, item: WorkItem, offset: int) -> bool:
        if not self.can_move(item):
            return False
        if runs_transcriptions(self.host):
            from quill.ui.transcription_queue_progress import move

            return move(item.id, offset, self.host)
        return bool(self.queue.move(item.id, offset))

    def open_result(self, item: WorkItem) -> str:
        path = self.result_path(item)
        if path is None:
            return f"The result of {item.title} is not available."
        opener = getattr(_durable(self.host), "_dictation_open_transcript", None)
        if callable(opener):
            opener(path)
            return ""
        from quill.ui import scribe_app_host
        from quill.ui.recording_delivery import read_saved_text

        # A host without a recording editor delegates to another app. Give the
        # reason here before launching it if the transcript cannot be read.
        if read_saved_text(path, lambda message: say(self.host, message)) is None:
            return ""
        where = scribe_app_host.open_in_editor(path)
        if where:
            return f"Opening the transcript in {where}."
        return "Neither QUILL nor QUILL Lite could be opened, so the transcript was not opened."


def _retry_model_download(host: Any, item: WorkItem, extra: dict[str, Any]) -> str:
    from quill.ui.model_download_retry import retry_download

    return retry_download(host, item, extra)


register_retry(KIND_MODEL_DOWNLOAD, _retry_model_download)


def source_for(host: Any) -> WorkSource:
    """A fresh view; cheap, and always on the host's current data root."""
    return WorkSource(host)
