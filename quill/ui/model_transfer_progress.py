"""Report the existing speech-model workers without changing consent or providers.

No URL, access token, provider error body or credentials are kept in the
Progress file. Retry re-enters the app's own picker/confirmation route.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.model_download_work import work_root
from quill.core.speech.provider import SpeechError
from quill.core.work_progress import DONE, FAILED, KIND_MODEL_DOWNLOAD, STOPPED, WorkProgress
from quill.core.work_progress_store import WorkReporter, WorkStore


class ReportedDownloadFailure(RuntimeError):
    """The download's own notification and Progress row already explain the failure."""


def _finish(
    host: Any,
    reporter: WorkReporter | None,
    name: str,
    *,
    output: str = "",
    failure: str = "",
    stopped: bool = False,
    model_id: str = "",
) -> None:
    """Finish the durable attempt before notifying. Never speak in a worker."""
    from functools import partial

    from quill.ui.transcription_notify import model_download_ended

    if stopped:
        if reporter:
            reporter.finish(STOPPED, message="Download stopped.")
        return
    if reporter:
        if failure:
            reporter.finish(
                FAILED,
                failure=failure,
                advice="Check the connection and free space, then choose Retry in Progress.",
            )
        else:
            reporter.finish(DONE, message=f"{name} is ready.", output_path=output)
    wx = getattr(host, "_wx", None)
    if wx is None:
        import wx
    wx.CallAfter(
        partial(
            model_download_ended,
            model_id or name,
            name,
            failure,
            host=host,
            item_id=reporter.item_id if reporter else "",
        )
    )


def show_transfer(host: Any, reporter: WorkReporter) -> None:
    """Worker thread. Defer even the preference and focus checks to the UI thread."""
    import wx

    from quill.ui.work_progress_commands import open_when_work_starts

    def reveal() -> None:
        active = wx.GetActiveWindow()
        if isinstance(active, wx.Dialog) and active.IsModal():
            # Speech Models presents progress and Cancel. Keep the active modal's focus.
            return
        open_when_work_starts(host, reporter.item_id)

    wx.CallAfter(reveal)


def _begin(
    host: Any,
    title: str,
    *,
    source: str,
    model_id: str,
    provider_id: str = "",
    controllable: bool = True,
) -> WorkReporter | None:
    from quill.ui.work_progress_sources import app_name

    try:
        reporter = WorkStore(work_root()).begin(
            KIND_MODEL_DOWNLOAD,
            title,
            app=app_name(host) or "QUILL",
            progress=WorkProgress(step="downloading", model=title, engine=provider_id or source),
            extra={"source": source, "model_id": model_id, "provider": provider_id},
            can_pause=controllable,
            can_stop=controllable,
        )
    except OSError:
        return None  # A busy status store must not prevent an approved download.
    show_transfer(host, reporter)
    return reporter


def provider_transfer(
    host: Any,
    provider: Any,
    model_id: str,
    progress: Callable[[float, str], None],
    cancel: threading.Event,
) -> Any:
    """Run the selected provider exactly once. It owns the fetch and verification."""
    reporter = _begin(
        host,
        model_id,
        source="Speech Models",
        model_id=model_id,
        provider_id=str(getattr(provider, "id", "")),
    )
    lock = threading.Lock()  # Some providers report concurrent file chunks.

    def report(fraction: float, message: str) -> None:
        with lock:
            if cancel.is_set() or (reporter and reporter.should_stop(cancel.is_set)):
                cancel.set()
                raise SpeechError("Download cancelled.")
            if reporter:
                reporter.report(percent=max(0.0, min(1.0, fraction)) * 100)
            progress(fraction, message)

    try:
        result = provider.download_model(model_id, report)
    except Exception:
        _finish(
            host,
            reporter,
            model_id,
            stopped=cancel.is_set(),
            failure="The speech model did not download. Check the connection and free space.",
        )
        raise
    _finish(host, reporter, model_id, output=str(getattr(result, "path", "")))
    return result


def whisperer_transfer(host: Any, spec: Any, progress: Callable[[int, int], None]) -> Path:
    """Whisperer's cache reports start and end only. Never offer a fictitious stop."""
    from quill.core.bw_speech import download_model

    reporter = _begin(
        host, str(spec.name), source="Whisperer", model_id=str(spec.id), controllable=False
    )
    try:
        path = download_model(spec, progress=progress)
    except Exception as exc:
        reason = "Whisperer could not get the model. Check the connection and free space."
        _finish(host, reporter, str(spec.name), failure=reason, model_id=str(spec.id))
        raise ReportedDownloadFailure(reason) from exc
    _finish(host, reporter, str(spec.name), output=str(path), model_id=str(spec.id))
    return path


def voice_transfer(
    host: Any,
    name: str,
    target: Path,
    download: Callable[..., Any],
    progress: Callable[[float, str], None],
    cancel: threading.Event | None = None,
) -> None:
    """Mirror a voice model into Progress, keeping the verified downloader."""
    cancelled = cancel if cancel is not None else threading.Event()
    reporter = _begin(host, name, source="Voices", model_id=name)

    def should_cancel() -> bool:
        if reporter and reporter.should_stop(cancelled.is_set):
            cancelled.set()
        return cancelled.is_set()

    def report(fraction: float, message: str) -> None:
        if reporter:
            reporter.report(percent=max(0.0, min(1.0, fraction)) * 100)
        progress(fraction, message)

    try:
        download(progress=report, should_cancel=should_cancel)
    except Exception:
        _finish(
            host,
            reporter,
            name,
            stopped=cancelled.is_set(),
            failure="The voice model did not download. Check the connection and free space.",
        )
        raise
    _finish(host, reporter, name, output=str(target))


def kokoro_transfer(
    host: Any,
    target: Path,
    progress: Callable[[float, str], None],
    *,
    fetch_models: bool,
    cancel: threading.Event,
) -> None:
    """One outcome for the model and the engine, whichever pieces were missing."""
    from quill.core.read_aloud import kokoro_onnx_ready
    from quill.core.release_assets import DownloadCancelled, fetch_component
    from quill.core.speech.engine_install import install_kokoro_onnx, is_kokoro_onnx_available

    def install(*, progress: Any, should_cancel: Callable[[], bool]) -> None:
        if fetch_models:
            fetch_component(
                "kokoro",
                target,
                progress=lambda f, text: progress(0.8 * f, text),
                should_cancel=should_cancel,
                label="Downloading Kokoro voices...",
            )
        if should_cancel():
            raise DownloadCancelled("Stopped.")
        if not is_kokoro_onnx_available():
            install_kokoro_onnx(progress=lambda f, text: progress(0.8 + 0.2 * f, text))
        if not kokoro_onnx_ready(target):
            raise SpeechError("Kokoro model files are incomplete.")

    voice_transfer(host, "Kokoro", target, install, progress, cancel)


def retry_transfer(host: Any, extra: dict[str, Any]) -> str:
    """Use only trusted catalogue entries, never a path or URL from a job file."""
    from quill.core.net_metered import METERED, connection_cost
    from quill.ui.transcription_queue_host import safe_mode

    if safe_mode(host):
        return "Downloading speech models is turned off in Safe Mode."
    if extra.get("source") == "Phonon":
        from quill.core.speech.phonon_language_packs import PACK_ID
        from quill.ui.phonon_download import offer

        if extra.get("model_id") == PACK_ID and callable(getattr(host, "open_speech_hub", None)):
            offer(host)
            return ""
        return "Open Progress in QUILL or Studio to retry the Phonon download."
    if connection_cost() == METERED:
        return "This connection is metered. Open Speech Models to review the download."
    model_id = str(extra.get("model_id") or "")
    source = extra.get("source")
    if source == "Voices" and callable(getattr(host, "choose_read_aloud_configuration", None)):
        host.choose_read_aloud_configuration()
        return "Choose the voice in Manage Voices to try the download again."
    if source == "Speech Models" and callable(getattr(host, "_maybe_download_speech_model", None)):
        from quill.core.speech.service import default_registry

        provider = default_registry().get(str(extra.get("provider") or ""))
        if provider is not None:
            row = next((m for m in provider.list_supported_models() if m.id == model_id), None)
            if row:
                host._maybe_download_speech_model(provider, row)
                return ""
    if source == "Whisperer" and callable(getattr(host, "_start_bw_model_download", None)):
        from quill.core.bw_speech import get_model, has_disk_capacity

        model = get_model(model_id)
        if model and has_disk_capacity(model):
            host._start_bw_model_download(model)
            return ""
    return "Open Speech Models in QUILL to try this download again."
