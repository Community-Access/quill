"""The Studio-specific Piper voice download flow."""

import threading
from typing import Any

import wx


def download_studio_piper_voice(host: Any, voice_id: str) -> None:
    """Download a Piper ONNX voice model in the background."""
    from quill.core.read_aloud import default_piper_model_dir
    from quill.core.voice_catalog import piper_voice_download_urls
    from quill.ui.ai_transcribe_dialog import AIProgressDialog

    piper_dir = default_piper_model_dir()
    urls = piper_voice_download_urls(voice_id)
    if urls is None:
        host._show_message_box(
            f"Cannot determine download URL for: {voice_id}",
            "Download Piper Voice",
            wx.ICON_WARNING | wx.OK,
        )
        return
    onnx_path = piper_dir / f"{voice_id}.onnx"
    json_path = piper_dir / f"{voice_id}.onnx.json"
    if onnx_path.exists() and json_path.exists():
        host._announce(f"Piper voice '{voice_id}' is already downloaded.")
        host.choose_read_aloud_configuration()
        return
    from quill.core.speech.piper_install import install_bundled_piper_voice

    if install_bundled_piper_voice(voice_id, dest_dir=piper_dir) is not None:
        host._announce(f"Piper voice '{voice_id}' installed from the offline bundle.")
        host.choose_read_aloud_configuration()
        return
    piper_dir.mkdir(parents=True, exist_ok=True)

    cancel = threading.Event()
    progress = AIProgressDialog(
        host.frame,
        f"Downloading Piper voice: {voice_id}",
        "Preparing download...",
        on_cancel=cancel.set,
    )
    progress.show()
    host._announce(f"Downloading Piper voice {voice_id}.")

    def _run() -> None:
        from quill.core.speech.piper_install import download_piper_voice

        try:
            # Mirror-first (assets-v1, SHA-verified), upstream files as fallback.
            download_piper_voice(
                voice_id,
                piper_dir,
                progress=lambda fr, msg: wx.CallAfter(progress.set_progress, int(fr * 100), msg),
                should_cancel=cancel.is_set,
            )
        except Exception as error:  # noqa: BLE001 - reported on the UI thread
            message = "Download cancelled." if cancel.is_set() else f"Download failed: {error}"
            wx.CallAfter(progress.close)
            wx.CallAfter(host._set_status, message)
            return
        wx.CallAfter(progress.close)
        wx.CallAfter(host._announce, f"Piper voice {voice_id} is ready.")
        wx.CallAfter(host.choose_read_aloud_configuration)

    threading.Thread(target=_run, daemon=True).start()  # GATE-40-OK: existing Studio Piper worker.
