"""One confirmation and one background job for the English Phonon voices."""

from __future__ import annotations

import threading
from typing import Any

from quill.core.release_assets import DownloadCancelled
from quill.core.speech import phonon_language_packs as packs
from quill.core.speech import phonon_tts
from quill.core.work_progress import DONE, FAILED, KIND_MODEL_DOWNLOAD, STOPPED, WorkProgress
from quill.core.work_progress_store import WorkReporter, WorkStore


def handle_selection(host: Any, result: Any) -> bool:
    """A missing voice is an offer to download. Never save it as the default."""
    if result is None or result.engine != "phonon":
        return False
    if result.action != "download" and phonon_tts.phonon_engine_ready():
        return False
    import wx

    # Let the original Speech Hub modal finish before asking another question.
    wx.CallAfter(offer, host)
    return True


def offer(host: Any) -> None:
    """Called by explicit activation, never by browsing, a timer or app startup."""
    import wx

    from quill.core.net_metered import METERED, connection_cost
    from quill.ui.transcription_queue_host import safe_mode
    from quill.ui.work_progress_sources import say

    if phonon_tts.phonon_engine_ready():
        say(host, "Phonon is already on this computer. Choose a voice in Speech Settings.")
        return
    problem = packs.refusal()
    if safe_mode(host):
        problem = "Downloading Phonon is turned off in Safe Mode."
    if problem:
        say(host, problem)
        return
    if packs.downloading():
        say(host, phonon_tts.unavailable_message("downloading"))
        return
    metered = "This connection is metered. " if connection_cost() == METERED else ""
    question = (
        f"{metered}Download Phonon English now?\n\n"
        "This one-time download of about 75 MB includes the model and 37 English voices. "
        "Gradium provides them under the Apache 2.0 licence. QUILL checks every file.\n\n"
        "Source: huggingface.co/gradium. No account is needed. No text or recording is sent. "
        f"Afterwards the voices work offline.\n\nFolder: {packs.pack_dir()}\n\n"
        "Choose Yes to download. You can stop it in Progress. No keeps your current voice."
    )
    answer = host._show_message_box(
        question,
        "Download Phonon English",
        wx.YES_NO | wx.NO_DEFAULT | wx.CANCEL | wx.ICON_QUESTION,
    )
    if answer == wx.YES:
        _start(host)


def _start(host: Any) -> None:
    from quill.core.model_download_work import work_root
    from quill.ui.work_progress_commands import open_when_work_starts
    from quill.ui.work_progress_sources import app_name, say

    if packs.downloading():
        say(host, phonon_tts.unavailable_message("downloading"))
        return
    try:
        reporter = WorkStore(work_root()).begin(
            KIND_MODEL_DOWNLOAD,
            packs.PACK_NAME,
            app=app_name(host) or "QUILL",
            progress=WorkProgress(
                step="downloading",
                model=packs.PACK_NAME,
                engine="Phonon",
                file_count=43,
                percent=0.0,
            ),
            extra={"source": "Phonon", "model_id": packs.PACK_ID},
        )
    except OSError:
        say(host, "Could not start the Phonon download. Check free space and try again.")
        return
    open_when_work_starts(host, reporter.item_id)
    try:
        threading.Thread(  # GATE-40-OK: approved transfer, completion on wx thread
            target=_run, args=(host, reporter), name="quill-phonon-download", daemon=True
        ).start()
    except RuntimeError:
        reason = "Could not start the Phonon download. Choose Retry in Progress."
        reporter.finish(FAILED, failure=reason)
        _ended(host, reporter.item_id, reason)


def _run(host: Any, reporter: WorkReporter) -> None:
    import wx

    def progress(done: int, name: str, index: int) -> None:
        reporter.report(
            bytes_done=done,
            file_name=name,
            file_index=index,
            percent=min(99.0, done * 100 / packs.PACK_BYTES),
        )

    reason = ""
    try:
        path = packs.download_pack(progress=progress, cancelled=reporter.should_stop)
    except DownloadCancelled:
        from quill.ui.work_progress_sources import say

        message = "Phonon download stopped. Choose Retry in Progress to start again."
        reporter.finish(STOPPED, message=message)
        wx.CallAfter(say, host, message)
        return
    except packs.PackDownloadError as error:
        reason = str(error.args[0]) if error.args else "Phonon failed. Choose Retry in Progress."
    except Exception:  # noqa: BLE001 - give the user a safe retry without server details
        reason = "Phonon could not download. Check the connection and choose Retry in Progress."
    else:
        reporter.finish(DONE, message="Phonon English is ready.", output_path=str(path))
    if reason:
        reporter.finish(FAILED, failure=reason, advice="Choose Retry in Progress.")
    wx.CallAfter(_ended, host, reporter.item_id, reason)


def _ended(host: Any, item_id: str, failure: str) -> None:
    """One completion event, including the durable id used by the Progress row."""
    from quill.ui.transcription_notify import model_download_ended

    model_download_ended(
        packs.PACK_ID,
        packs.PACK_NAME,
        failure,
        host=host,
        item_id=item_id,
        said=failure or "Phonon English is ready. Choose your voice in Speech Settings.",
    )
