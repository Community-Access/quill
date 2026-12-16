"""Speech-model downloads, reported into the family's one progress model.

:func:`download_with_progress` wraps
:func:`quill.core.windows_dictation.model_store.download` -- the one hardened
downloader, unchanged -- and reports each step into a
:class:`~quill.core.work_progress_store.WorkStore`, so the Progress window,
the Progress status cell and Say Progress show a download the way they show a
transcription: "Downloading Parakeet Ultra, 61%, 2 min left".

What it reports:

* **downloading**, with bytes done of the total, the speed, and the file being
  fetched ("encoder, 2 of 4 files");
* **verifying** ("Checking the download") once a file's bytes are all here
  and its SHA-256 is being checked, before it takes its real name;
* the end: done (with the model's folder), stopped (what arrived is kept, so
  Retry carries on), or failed (the downloader's own sentence, and what to try).

Stop pressed in the Progress window -- in this app or another -- reaches the
download through :meth:`~quill.core.work_progress_store.WorkReporter.should_stop`,
beside whatever cancel the caller already had.

**Where the record goes.** :func:`work_root` is the data root the Progress
window of this process reads: QUILL's family root, unless the app said
otherwise with :func:`set_work_root` (QUILL Lite says its own private root).

wx-free; the network is only ever touched by ``model_store.download``.
"""

from __future__ import annotations

import inspect
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.work_progress import (
    DONE,
    FAILED,
    KIND_MODEL_DOWNLOAD,
    STOPPED,
    WorkProgress,
)
from quill.core.work_progress_store import WorkReporter, WorkStore

__all__ = ["download_with_progress", "downloading", "set_work_root", "work_root"]

_ROOT: list[Path] = []
_APP: list[str] = []
_FAILED_ADVICE = (
    "Check the internet connection and the free space on the drive, then press Retry. "
    "Files that already arrived whole are kept."
)


def set_work_root(root: Path, app: str = "") -> None:
    """Say where this process records background work, and under which app name."""
    _ROOT[:] = [Path(root)]
    _APP[:] = [app] if app else []


def work_root() -> Path:
    if _ROOT:
        return _ROOT[0]
    from quill.core.paths import app_data_dir

    return Path(app_data_dir())


def _work_app() -> str:
    return _APP[0] if _APP else ""


def downloading(model_id: str, store: WorkStore | None = None) -> bool:
    """Whether *model_id* is downloading now, in this app or another one.

    The Speech Models window and the Progress window's Retry both ask, so one
    model is never fetched twice at once into the same ``.part`` files.
    """
    from quill.core.work_progress import RUNNING

    store = store or WorkStore(work_root())
    try:
        items = store.items()
    except OSError:
        return False
    return any(
        item.kind == KIND_MODEL_DOWNLOAD
        and item.state == RUNNING
        and store.extra(item.id).get("model_id") == model_id
        for item in items
    )


def download_failure(error: BaseException, model_name: str) -> str:
    """Only curated, user-facing model-store errors can enter local history."""
    from quill.core.windows_dictation.model_store import ModelDownloadError

    if isinstance(error, ModelDownloadError) and error.args:
        return str(error.args[0])
    return f"{model_name} could not be downloaded. Check the connection and free space."


def download_with_progress(
    model: Any,
    store: WorkStore | None = None,
    *,
    progress: Callable[[float, str], None] | None = None,
    should_cancel: Callable[[], bool] | None = None,
    fetch: Callable[..., Path] | None = None,
    on_start: Callable[[WorkReporter], None] | None = None,
) -> Path:
    """Download *model* like ``model_store.download``, reporting as it goes.

    *progress* and *should_cancel* are the caller's own, passed through.
    *on_start* hears the reporter as soon as the job is recorded (to open the
    Progress window on it). Raises what ``model_store.download`` raises.
    """
    from quill.core.release_assets import DownloadCancelled
    from quill.core.windows_dictation import model_store

    store = store or WorkStore(work_root())
    files = list(getattr(model, "files", ()) or ())
    total = int(getattr(model, "download_bytes", 0) or 0)
    reporter = store.begin(
        KIND_MODEL_DOWNLOAD,
        str(model.name),
        app=_work_app(),
        source_path=str(model_store.model_folder(model)),
        extra={"model_id": str(model.id)},
        progress=WorkProgress(
            step="downloading",
            percent=0.0,
            bytes_total=total,
            file_count=len(files),
            model=str(model.name),
            engine=str(getattr(model, "source", "") or ""),
        ),
    )
    if on_start is not None:
        on_start(reporter)
    names = [str(getattr(item, "name", "")) for item in files]
    started = time.monotonic()
    first_done: list[int] = []

    def overall(fraction: float, message: str) -> None:
        done = int(max(0.0, min(1.0, fraction)) * total)
        if not first_done:
            first_done.append(done)  # bytes already here from an earlier try
        elapsed = time.monotonic() - started
        speed = (done - first_done[0]) / elapsed if elapsed > 1 else 0.0
        reporter.report(percent=fraction * 100, bytes_done=done, bytes_per_second=max(0.0, speed))
        if progress is not None:
            progress(fraction, message)

    def tracked_fetch(url: str, final: Path, **kwargs: Any) -> Path:
        name = Path(final).name
        index = names.index(name) + 1 if name in names else 0
        reporter.report(step="downloading", file_name=name, file_index=index)
        inner = kwargs.get("progress")

        def each(fraction: float, message: str) -> None:
            if inner is not None:
                inner(fraction, message)
            if fraction >= 1.0:
                reporter.report(step="verifying")

        kwargs["progress"] = each
        if fetch is not None:
            return fetch(url, final, **kwargs)
        from quill.core.release_assets import download_verified

        return download_verified(url, final, **kwargs)

    def cancelled() -> bool:
        return bool(should_cancel and should_cancel()) or reporter.should_stop(
            should_cancel or (lambda: False)
        )

    download = model_store.download
    # Only a downloader that takes ``fetch`` gets the per-file tracker; one that
    # does not (a test double, an older store) still reports overall progress.
    takes_fetch = "fetch" in inspect.signature(download).parameters
    extra: dict[str, Any] = {"fetch": tracked_fetch} if takes_fetch else {}
    try:
        folder = download(model, progress=overall, should_cancel=cancelled, **extra)
        if folder is None:  # a downloader that answers nothing put it in the usual place
            folder = model_store.model_folder(model)
    except DownloadCancelled:
        reporter.finish(STOPPED, message="Stopped. What arrived is kept, so Retry carries on.")
        raise
    except Exception as error:
        reason = download_failure(error, str(model.name))
        reporter.finish(FAILED, failure=reason, advice=_FAILED_ADVICE)
        raise
    reporter.finish(
        DONE,
        message=f"{model.name} is ready.",
        output_path=str(folder),
        bytes_done=total,
        step="installing",
    )
    return Path(folder)
