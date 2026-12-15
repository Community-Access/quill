"""Interactive, explicit download of a public Phonon voice."""

import threading
import webbrowser
from typing import Any


def download_phonon_voice(host: Any, voice_id: str) -> None:
    import wx

    from quill.core.speech.phonon_extra_voices import LICENSE, PREFIX, SOURCE, VOICES, download
    from quill.ui.ai_transcribe_dialog import AIProgressDialog

    name = voice_id.removeprefix(PREFIX)
    if voice_id == name or name not in VOICES:
        host._announce("Choose an optional Phonon voice to download.")
        return
    confirm = wx.MessageDialog(
        host.frame,
        f"Download {name} from Gradium’s public voice catalogue? "
        "The voice uses the Apache 2.0 license and runs offline after download. "
        "Your current default voice will not change.",
        "Download Phonon voice",
        wx.YES_NO | wx.CANCEL | wx.NO_DEFAULT | wx.ICON_QUESTION,
    )
    confirm.SetYesNoCancelLabels("Download", "Read terms", "Cancel")
    try:
        choice = confirm.ShowModal()
    finally:
        confirm.Destroy()
    if choice == wx.ID_NO:
        webbrowser.open(SOURCE)
        webbrowser.open(LICENSE)
        return
    if choice != wx.ID_YES:
        return
    cancel = threading.Event()
    progress = AIProgressDialog(
        host.frame, f"Downloading Phonon voice: {name}", "Downloading…", on_cancel=cancel.set
    )
    progress.show()
    host._announce(f"Downloading {name}.")

    def worker() -> None:
        try:
            download(voice_id, should_cancel=cancel.is_set)
        except Exception as exc:  # noqa: BLE001
            report = (
                "Phonon voice download cancelled."
                if cancel.is_set()
                else f"Phonon voice download failed: {exc}"
            )
            wx.CallAfter(progress.close)
            wx.CallAfter(host._announce, report)
            return
        message = f"{name} is ready. Choose OK to return to Speech Hub."
        wx.CallAfter(host._announce, message)
        wx.CallAfter(
            lambda: progress.switch_to_ok(message, on_ok=host.choose_read_aloud_configuration)
        )

    threading.Thread(target=worker, daemon=True).start()  # GATE-40-OK: voice asset download.
