"""Retry for a speech-model download, from the Progress window.

A download that stopped or failed keeps what arrived (``.part`` files beside
the model), so Retry starts :func:`quill.core.model_download_work.download_with_progress`
again for the same model and it carries on where it stopped. It runs on its own
thread, as the Speech Models window's Download does, and its new job opens in
the Progress window like any work that starts (unless that is turned off).

The shared completion route tells the result once and selects the retry's
own row when the user activates its notification.
"""

from __future__ import annotations

import os
import threading
from typing import Any

from quill.core.work_progress import WorkItem

__all__ = ["retry_download"]


def _refusal(model: Any) -> str:
    """The Speech Models window's checks, as a sentence: "" when Retry may go.

    Already downloading (here or in another app), not enough free space, or a
    metered connection. Speech Models asks before a metered download; Retry
    has no one to ask from a list row, so it sends the person there instead.
    """
    from quill.core.model_download_work import downloading
    from quill.core.net_metered import METERED, connection_cost
    from quill.core.windows_dictation import model_store

    if downloading(str(model.id)):
        return f"{model.name} is already downloading."
    problem = model_store.free_space_problem(model)
    if problem:
        return str(problem)
    try:
        metered = connection_cost() == METERED
    except Exception:  # noqa: BLE001 - an unknown connection is not metered
        metered = False
    if metered:
        return (
            f"This connection is metered, so {model.name} was not downloaded again. "
            "Download it from Speech Models, which asks first."
        )
    return ""


def retry_download(host: Any, item: WorkItem, extra: dict[str, Any]) -> str:
    """Start *item*'s model downloading again; the sentence to say, or ``""``."""
    from quill.core.windows_dictation.model_catalog import downloadable
    from quill.core.windows_dictation.model_catalog_speakers import speaker_model

    model_id = str(extra.get("model_id") or "")
    model = downloadable(model_id) or speaker_model(model_id)
    if model is None:
        return ""
    if os.environ.get("QUILL_SAFE_MODE") == "1":
        return "Downloading speech models is turned off in Safe Mode."
    refused = _refusal(model)
    if refused:
        return refused
    import wx

    from quill.core.model_download_work import download_with_progress
    from quill.ui.work_progress_commands import open_when_work_starts
    from quill.ui.work_progress_sources import say

    def work() -> None:
        from quill.core.model_download_work import download_failure
        from quill.core.release_assets import DownloadCancelled
        from quill.ui.transcription_notify import model_download_ended

        item_id = ""

        def started(reporter: Any) -> None:
            nonlocal item_id
            item_id = reporter.item_id
            wx.CallAfter(open_when_work_starts, host, item_id)

        failure = ""
        try:
            download_with_progress(model, on_start=started)
        except DownloadCancelled:
            wx.CallAfter(say, host, f"Download of {model.name} stopped. What arrived is kept.")
            return
        except Exception as error:  # noqa: BLE001 - never include a server response
            failure = download_failure(error, model.name)
        wx.CallAfter(
            model_download_ended, model.id, model.name, failure, host=host, item_id=item_id
        )

    threading.Thread(  # GATE-40-OK: user-started model download, results marshalled back
        target=work, name="quill-model-download-retry", daemon=True
    ).start()
    return f"Downloading {model.name} again."
