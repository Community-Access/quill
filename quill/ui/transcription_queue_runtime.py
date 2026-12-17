"""Runtime and durable persistence for Transcribe a Recording jobs."""

from __future__ import annotations

import itertools
from pathlib import Path
from typing import Any

import wx

from quill.core.windows_dictation import cloud_file_consent as consent
from quill.core.windows_dictation.cloud_files import SAFE_MODE_SENTENCE, is_cloud_model
from quill.core.windows_dictation.file_queue import (
    ACTIVE,
    DONE,
    FAILED,
    STOPPED,
)
from quill.ui import transcription_queue_progress as queue_progress
from quill.ui.transcription_queue_host import durable_host, safe_mode
from quill.ui.transcription_queue_notices import (
    cancel_notice,
    queue_notice,
)
from quill.ui.transcription_queue_poll import after_lock
from quill.ui.transcription_queue_poll import cancel as cancel_poll
from quill.ui.transcription_queue_record import ask_to_send, stored_job
from quill.ui.transcription_queue_repository import repository_for
from quill.ui.transcription_queue_state import (
    Entry,
    Result,
    RuntimeQueue,
    TranscriptPersistenceError,
)
from quill.ui.transcription_queue_state import runtime_queue as _runtime_queue

_ids = itertools.count(1)
_TASK = "dictation-transcribe-file"
_HEARTBEATS: set[Path] = set()


def queue_text(host: Any | None = None) -> str:
    current = _runtime_queue().describe()
    if current or host is None:
        return current
    try:
        return repository_for(host).describe()
    except OSError:
        return ""


def enqueue_many(
    jobs: list[Any],
    host: Any,
    rewrite: Any = None,
    *,
    cloud_approved: bool = False,
    scopes: list[str] | None = None,
    after_download: str = "",
) -> list[Entry]:
    """Persist several files once, then start the first and keep the rest queued."""
    if not jobs:
        return []
    host = durable_host(host)
    batch = f"{jobs[0].path.name} plus {len(jobs) - 1} more" if len(jobs) > 1 else ""
    made = [
        stored_job(job, host, batch=batch, cloud_approved=cloud_approved, cloud_scope=scope)
        for job, scope in zip(jobs, scopes or [""] * len(jobs), strict=True)
    ]
    for job, stored in zip(jobs, made, strict=True):
        if is_cloud_model(job.model) and (safe_mode(host) or not consent.can_send(stored, job)):
            return []
    repository_for(host).add(made)
    runtime = _runtime_queue()
    entries = [
        Entry(job, host, rewrite=rewrite, queue_job=stored, after_download=after_download)
        for job, stored in zip(jobs, made, strict=True)
    ]
    for entry in entries:
        runtime.waiting.append(entry)
        queue_notice(
            entry,
            title=f"Transcription queued: {entry.job.path.name}",
            body="Waiting for the recordings ahead of it.",
            category="progress",
            create=True,
        )
    if runtime.current is None:
        _start_next()
    from quill.ui.work_progress_commands import open_when_work_starts

    open_when_work_starts(host, made[0].id)
    return entries


def stop(host: Any) -> tuple[int, bool]:
    """Cancel one host's current job and everything waiting for this process."""
    requested = host
    owner = durable_host(host)
    runtime = _runtime_queue()
    waiting = [entry for entry in runtime.waiting if entry.host is requested or entry.host is owner]
    runtime.waiting = [
        entry
        for entry in runtime.waiting
        if entry.host is not requested and entry.host is not owner
    ]
    for entry in waiting:
        _persist_stop(entry, "Stopped waiting.")
        cancel_notice(entry)
    current = (
        runtime.current
        if runtime.current is not None
        and (runtime.current.host is requested or runtime.current.host is owner)
        else None
    )
    if current is not None:
        current.cancel.set()
        _persist_stop(current, "Stopped.")
    if current is None and not waiting:
        return 0, False
    return len(waiting), current is not None


def retry(job_id: str, host: Any) -> bool:
    runtime = _runtime_queue()
    if any(
        entry.queue_job is not None and entry.queue_job.id == job_id
        for entry in [
            *runtime.waiting,
            *(([runtime.current]) if runtime.current else []),
        ]
    ):
        return False
    repository = repository_for(host)
    stored = repository.get(job_id)
    scope = ""
    if stored is None:
        return False
    try:
        request = stored.file_job()
    except ValueError as error:
        host._dictation_say(str(error))
        return False
    if is_cloud_model(stored.model):
        if stored.state not in (FAILED, STOPPED):
            return False
        scope = ask_to_send(host, request)
        if not scope:
            return False
    if not repository.retry(job_id, cloud_scope=scope):
        return False
    resume(host)
    return True


def remove(job_id: str, host: Any) -> bool:
    return repository_for(host).remove(job_id)


def cancel_waiting(job_id: str, host: Any) -> bool:
    repository = repository_for(host)
    changed = repository.stop(job_id, "Stopped waiting.")
    if not changed:
        return False
    runtime = _runtime_queue()
    for entry in list(runtime.waiting):
        if entry.queue_job is not None and entry.queue_job.id == job_id:
            runtime.waiting.remove(entry)
            entry.cancel.set()
    current = runtime.current
    if current is not None and current.queue_job is not None and current.queue_job.id == job_id:
        current.cancel.set()
    return True


def resume(host: Any) -> int:
    """Recover interrupted jobs and start the next one when this app may own the runner."""
    host = durable_host(host)
    repository = repository_for(host)
    if not repository.try_acquire(host._dictation_app_name()):  # type: ignore[attr-defined]
        after_lock(host, repository.path, resume)
        return 0
    cancel_poll(repository.path)
    runtime = _runtime_queue()
    known = {
        entry.queue_job.id
        for entry in [*runtime.waiting, *(([runtime.current]) if runtime.current else [])]
        if entry.queue_job is not None
    }
    repository.recover_interrupted(excluding=known)
    jobs = [job for job in repository.jobs() if job.state in ACTIVE]
    if not jobs:
        repository.release()
        return 0
    added = 0
    for stored in jobs:
        if stored.id in known:
            continue
        if is_cloud_model(stored.model):
            if safe_mode(host):
                repository.update(stored.id, message=SAFE_MODE_SENTENCE)
                continue
            if not consent.can_send(stored, stored.file_job()):
                repository.update(
                    stored.id,
                    state=FAILED,
                    message="This recording needs your permission. Choose Retry to review it.",
                )
                continue
        rewrite = getattr(host, "_dictation_file_rewrite", None)
        entry = Entry(
            stored.file_job(),
            host,
            rewrite=rewrite() if callable(rewrite) else None,
            queue_job=stored,
        )
        runtime.waiting.append(entry)
        added += 1
    if runtime.current is None and runtime.waiting:
        _start_next()
    if runtime.current is None and not runtime.waiting:
        _HEARTBEATS.discard(repository.path)
        repository.release()
    if runtime.current is not None:
        _schedule_heartbeat(host)
    return added


def suspend(host: Any) -> None:
    """Requeue current work while an app closes, so the next app can carry on."""
    requested = host
    host = durable_host(host)
    runtime = _runtime_queue()
    repository = repository_for(host)
    current = runtime.current
    if current is not None and (current.host is requested or current.host is host):
        current.suspended = True
        current.cancel.set()
        if current.queue_job is not None:
            repository.requeue(current.queue_job.id, "Will carry on after the next start")
    runtime.waiting = [
        entry for entry in runtime.waiting if entry.host is not requested and entry.host is not host
    ]
    if current is not None and (current.host is requested or current.host is host):
        runtime.current = None
    _HEARTBEATS.discard(repository.path)
    cancel_poll(repository.path)
    repository.release()


def _schedule_heartbeat(host: Any) -> None:
    repository = repository_for(host)
    if repository.path in _HEARTBEATS:
        return
    get_app = getattr(wx, "GetApp", None)
    call_later = getattr(wx, "CallLater", None)
    if not callable(call_later) or (callable(get_app) and get_app() is None):
        return

    def beat() -> None:
        if repository.path not in _HEARTBEATS:
            return
        if repository.try_acquire(host._dictation_app_name()):  # type: ignore[attr-defined]
            try:
                call_later(10000, beat)
            except Exception:  # noqa: BLE001 - heartbeat loss must not break transcription
                _HEARTBEATS.discard(repository.path)
            return
        _HEARTBEATS.discard(repository.path)

    try:
        _HEARTBEATS.add(repository.path)
        call_later(10000, beat)
    except Exception:  # noqa: BLE001 - a timer is optional in headless/test hosts
        _HEARTBEATS.discard(repository.path)


def _persist_stop(entry: Entry, message: str) -> None:
    if entry.queue_job is None:
        return
    repository_for(entry.host).stop(entry.queue_job.id, message)
    entry.queue_job.state = STOPPED


def _start_next() -> None:
    runtime = _runtime_queue()
    if runtime.current is not None or not runtime.waiting:
        return
    first = runtime.waiting[0]
    host = first.host
    repository = repository_for(host)
    if first.queue_job is None:
        stored = stored_job(first.job, host, batch="", cloud_approved=False)
        repository.add([stored])
        first.queue_job = stored
    if not repository.try_acquire(host._dictation_app_name()):  # type: ignore[attr-defined]
        after_lock(host, repository.path, resume)
        return
    entry = queue_progress.claim_waiting(runtime, repository)
    if entry is None:
        repository.release()
        if runtime.waiting:
            _start_next()
        return
    runtime.current = entry
    host = entry.host
    from quill.ui.transcription_notify import remember_runner

    remember_runner(host)
    name = entry.job.path.name
    job = entry.queue_job
    entry.tracker = queue_progress.QueueProgress(
        repository,
        job.id,
        model_id=job.model,
        language=job.language,
        find_speakers=job.find_speakers,
    )
    entry.tracker.report(step="decoding")
    from quill.core import activity

    entry.operation = f"transcribe-{next(_ids)}"
    message = f"Transcribing {name}"
    announcer = activity.ProgressAnnouncer(step=25)
    first = activity.Progress(entry.operation, "transcribing", message, 0, 100, can_cancel=True)
    activity.LOG.begin(first)
    announcer.next_sentence(first)
    host._dictation_say(entry.start_sentence())
    host._dictation_status(f"{message}...")
    _schedule_heartbeat(host)

    from quill.core.transcription.service import recognize

    def work(cancellation_token: Any = None, progress_callback: Any = None, **_kwargs: Any) -> Any:
        if entry.notice_future is None:
            queue_notice(
                entry,
                title=f"Transcription queued: {name}",
                body="Waiting to start.",
                category="progress",
                create=True,
            )
        queue_notice(
            entry,
            title=f"Transcribing: {name}",
            body="Transcription is running.",
            category="progress",
        )

        def cancelled() -> bool:
            return queue_progress.worker_cancelled(entry, repository, cancellation_token)

        def progress(fraction: float | None, seconds: float) -> None:
            entry.tracker.heard(fraction, seconds)
            if entry.tracker.progress.step == "finding_speakers":
                # Only the durable row needs the percentage. Do not replace
                # the stage on the status bar or say a second announcement.
                return
            if fraction is not None:
                percent = int(fraction * 100)
                if percent >= entry.notified_percent + 25 and percent < 100:
                    entry.notified_percent = percent - (percent % 25)
                    queue_notice(
                        entry,
                        title=f"Transcribing: {name}",
                        body=f"{entry.notified_percent} percent complete.",
                        category="progress",
                    )
            if progress_callback is not None:
                progress_callback((fraction, seconds))

        from quill.core import notification_targets
        from quill.core.windows_dictation.file_transcribe import TranscriptionCancelled, plain

        stage = queue_progress.StageReport(repository, entry, name, progress_callback, queue_notice)
        try:
            if is_cloud_model(job.model) or is_cloud_model(entry.job.model):
                from quill.core.windows_dictation.file_transcribe import FileTranscribeError

                if safe_mode(host):
                    raise FileTranscribeError(SAFE_MODE_SENTENCE)
                if not consent.can_send(job, entry.job):
                    raise FileTranscribeError("This recording needs your permission.")
                if problem := consent.unavailable(job.model):
                    raise FileTranscribeError(problem)
            transcript = recognize(
                entry.job,
                rewrite=entry.rewrite,
                progress=progress,
                cancelled=cancelled,
                stage=stage,
                approval=lambda current: consent.can_send(job, current),
            )
            if cancelled():
                raise TranscriptionCancelled("Transcription stopped.")
        except Exception as error:  # noqa: BLE001 - persist terminal state without failing the worker
            canceled = isinstance(error, TranscriptionCancelled)
            notice_saved = queue_notice(
                entry,
                title=f"Transcription {'canceled' if canceled else 'failed'}: {name}",
                body=plain(error)
                if canceled
                else f"{plain(error)} Open Progress and choose Retry.",
                target="" if canceled else notification_targets.for_transcription_job(job.id),
                category="warning" if canceled else "error",
            ).result()
            return Result(error=error, notice_error="" if notice_saved else entry.notice_error)

        entry.tracker.report(step="formatting")
        text = transcript.text(entry.job.timestamps)
        from quill.core.windows_dictation.file_transcribe import done_sentence

        sentence = done_sentence(name, transcript)
        transcript_id = ""
        transcript_path = ""
        storage_error: BaseException | None = None
        if text.strip():
            entry.tracker.report(step="saving", output_format="Plain text")
            try:
                transcript_id = host._dictation_save_transcript(text)
                transcript_path = str(
                    Path(host._dictation_data_dir())
                    / "dictation"
                    / "transcripts"
                    / f"{transcript_id}.txt"
                )
            except Exception as error:  # noqa: BLE001 - transcription succeeded; delivery did not
                storage_error = error
        if transcript_path and storage_error is None:
            from quill.core.transcription.reader_source import save_result

            try:
                save_result(Path(transcript_path), text, transcript, name, entry.job)
            except (OSError, ValueError, OverflowError):
                from dataclasses import replace

                from quill.core.windows_dictation.file_transcript import FileTranscript

                warning = (
                    "The private transcript is saved. The Cast copy could not be confirmed."
                    if getattr(entry.job, "destination", "") in ("episode", "chapter")
                    else "The transcript is saved as text only. Reader timings could not be saved."
                )
                if isinstance(transcript, FileTranscript):
                    transcript = replace(
                        transcript, notice=f"{transcript.notice} {warning}".strip()
                    )
                else:
                    sentence += " " + warning
        if transcript.notice:
            sentence += " " + transcript.notice
        if storage_error is not None:
            title = f"Transcript could not be saved: {name}"
            body = f"{sentence} The transcript could not be saved privately."
            target = notification_targets.for_transcription_job(job.id)
            category = "error"
        else:
            title = f"Transcription complete: {name}"
            body = sentence
            target = notification_targets.for_transcript(transcript_id, job.id)
            category = "success"
        notice_saved = queue_notice(
            entry,
            title=title,
            body=body,
            target=target,
            category=category,
        ).result()
        return Result(
            transcript=transcript,
            error=storage_error,
            notice_error="" if notice_saved else entry.notice_error,
            output_id=transcript_id,
            output_path=transcript_path,
        )

    def on_progress(_operation: str, payload: Any) -> None:
        if runtime.current is not entry or entry.cancel.is_set():
            return
        if queue_progress.show_stage(entry, host, payload):  # "Finding speakers in ..."
            return
        fraction, seconds = payload
        if fraction is None:
            from quill.core.windows_dictation.file_models import spoken_length

            host._dictation_status(f"{message}: {spoken_length(seconds)} heard")
            return
        entry.percent = int(fraction * 100)
        from quill.core import activity

        update = activity.Progress(
            entry.operation, "transcribing", message, entry.percent, 100, can_cancel=True
        )
        activity.LOG.update(update)
        host._dictation_status(f"{message}: {entry.percent} percent")
        sentence = announcer.next_sentence(update)
        if sentence and entry.percent < 100:
            from quill.ui.transcription_notify import report_quarter

            report_quarter(host, name, entry.percent)

    def finished(_operation: str, transcript: Any) -> None:
        _finish(entry, transcript, None)

    def failed(_operation: str, error: BaseException) -> None:
        _finish(entry, None, error)

    try:
        host._dictation_task_manager().submit(
            _TASK, work, on_success=finished, on_failure=failed, on_progress=on_progress
        )
    except Exception as error:  # noqa: BLE001 - reported like any transcription failure
        _finish(entry, None, error)


def _persist_terminal(entry: Entry, result: Result, error: BaseException | None) -> None:
    if entry.queue_job is None:
        return
    from quill.core.windows_dictation.file_transcribe import TranscriptionCancelled

    repository = repository_for(entry.host)
    if isinstance(error, TranscriptionCancelled):
        repository.update(
            entry.queue_job.id,
            state=STOPPED,
            message="Stopped",
            progress=0.0,
            finished_at=repository._clock(),
        )
    elif error is not None:
        from quill.core.windows_dictation.file_transcribe import plain

        repository.update(
            entry.queue_job.id,
            state=FAILED,
            message=plain(error),
            finished_at=repository._clock(),
        )
    else:
        repository.update(
            entry.queue_job.id,
            state=DONE,
            progress=1.0,
            message="Done",
            output_id=result.output_id,
            output_path=result.output_path,
            finished_at=repository._clock(),
        )


def _finish(entry: Entry, transcript: Any, error: BaseException | None) -> None:
    """Report one recording without opening or changing an editor."""
    from quill.core import activity
    from quill.core.windows_dictation.file_transcribe import TranscriptionCancelled
    from quill.ui.transcription_queue_outcome import report_outcome

    activity.LOG.end(entry.operation)
    runtime = _runtime_queue()
    if runtime.current is entry:
        runtime.current = None
    host = entry.host
    host._dictation_status("")
    has_worker_result = isinstance(transcript, Result)
    result = transcript if has_worker_result else Result(transcript, error)
    error = result.error
    if entry.suspended and isinstance(error, TranscriptionCancelled):
        _start_next()
        return
    _persist_terminal(entry, result, error)
    if entry.suspended:
        _start_next()
        return
    report_outcome(entry, result, has_worker_result=has_worker_result)
    if runtime.current is None:
        _start_next()
        if runtime.current is None:
            try:
                repository = repository_for(host)
                _HEARTBEATS.discard(repository.path)
                repository.release()
            except OSError:
                pass


__all__ = [
    "Entry",
    "Result",
    "RuntimeQueue",
    "TranscriptPersistenceError",
    "cancel_waiting",
    "enqueue_many",
    "queue_text",
    "remove",
    "repository_for",
    "resume",
    "retry",
    "stop",
    "suspend",
]
