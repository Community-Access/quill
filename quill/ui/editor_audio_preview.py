"""Optional, single-passage preview before saving speech audio."""

from __future__ import annotations

import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.speech.editor_audio_export import document_preview_text
from quill.ui.editor_audio_progress import run_audio_job


def choose_export_action(host: Any) -> int:
    """The common native, keyboard-accessible preview-or-save prompt."""
    wx = host._wx
    from quill.ui.dialog_contract import show_modal_dialog

    with wx.MessageDialog(
        host.frame,
        "Save the complete speech audio, or first listen to a short document sample.",
        "Generate Speech Audio",
        wx.YES_NO | wx.CANCEL | wx.ICON_QUESTION,
    ) as dlg:
        dlg.SetYesNoCancelLabels("Save audio", "Preview document", "Cancel")
        return show_modal_dialog(dlg, "Generate Speech Audio")


def stop_other_speech(host: Any) -> None:
    """Retire both local and AI voice playback before a temporary sample."""
    host._stop_active_voice_preview()
    if (event := getattr(host, "_ai_tts_stop_event", None)) is not None:
        event.set()


def offer_export_preview(
    host: Any,
    text: str,
    render: Callable[[str, Path, Callable[..., None]], None],
) -> bool:
    """Review the same immutable text and exact render callback as the full export."""
    wx = host._wx
    passage = document_preview_text(text)
    while True:
        choice = choose_export_action(host)
        if choice == wx.ID_YES:
            return True
        if choice != wx.ID_NO:
            return False
        # The existing live voice and voice previews must not talk over the
        # temporary recording. This does not start or change Read Aloud.
        stop_other_speech(host)

        def work(cancel: Any, progress: Any) -> None:
            from quill.ui.voice_preview_playback import play_file_preview

            with tempfile.TemporaryDirectory(prefix="quill-document-preview-") as directory:
                sample = Path(directory) / "preview.wav"
                render(passage, sample, lambda _label, done, total: progress(done, total))
                if cancel.is_set():
                    return
                play_file_preview(sample, lambda: not cancel.is_set())

        try:
            run_audio_job(host.frame, "Preview document audio", work)
        except Exception:  # noqa: BLE001 - no private document or synth response in error dialog
            host._show_message_box(
                "Couldn't preview the speech. Check the selected voice and try again.",
                "Generate Speech Audio",
                wx.OK | wx.ICON_INFORMATION,
            )
