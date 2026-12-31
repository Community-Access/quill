"""Full QUILL's account-authorized AI Voice preview and audio export."""

from __future__ import annotations

import tempfile
import threading
from pathlib import Path
from typing import Any

import wx

from quill.core.ai import cloud_tts
from quill.core.ai.tts import TTSAuthError, TTSCancelledError
from quill.core.speech.editor_audio_export import (
    document_preview_text,
    prepare_editor_text,
    prepare_spoken_text,
)
from quill.ui.agent_presenting_output import presenting
from quill.ui.dialog_contract import show_message_box, show_modal_dialog
from quill.ui.editor_audio_preview import choose_export_action, stop_other_speech
from quill.ui.editor_audio_progress import run_audio_job
from quill.ui.transcription_queue_host import safe_mode
from quill.ui.voice_preview_playback import play_file_preview

_TITLE = "Export Document as Audio"


def _approve(host: Any, provider: str, model: str, text: str, *, preview: bool) -> bool:
    if safe_mode(host) or presenting(host):
        return False
    action = "Preview" if preview else "Export"
    cost = cloud_tts.format_cost(cloud_tts.estimate_cost_usd(provider, model, len(text)))
    return (
        show_message_box(
            f"{action} will send {len(text):,} characters to {cloud_tts.provider_label(provider)} "
            f"using {model}. {cost} Your account may be charged. Continue?",
            _TITLE,
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            parent=host.frame,
        )
        == wx.YES
    )


def _failure(error: Exception) -> str:
    # Do not display arbitrary provider responses, which can echo submitted text.
    if isinstance(error, TTSAuthError):
        return "Authentication failed. Check your API key."
    if isinstance(error, OSError):
        return "The file could not be written; the disk is read-only or unavailable."
    if "could not reach the service" in str(error).lower():
        return "The voice could not reach the service."
    return "Check the provider, voice, account quota and destination."


def export_cloud_audio(host: Any) -> None:
    """A preview never saves a final file, and each cloud operation is approved separately."""
    if safe_mode(host) or presenting(host):
        host._set_status("Online audio export is unavailable in Safe Mode or Presenting.")
        return
    provider, model, voice, speed, api_key, key_hint = host._resolve_ai_tts_config()
    if not api_key:
        host._set_status(key_hint)
        return
    editor = host.editor
    get_selection = getattr(editor, "GetStringSelection", lambda: "")
    language = getattr(host, "_effective_markup_kind", lambda: "plain")()
    text = prepare_editor_text(str(get_selection()).strip() or str(editor.GetValue()), language)
    settings = getattr(host, "settings", None)
    text = prepare_spoken_text(
        text,
        provider,
        cleanup=bool(getattr(settings, "tts_normalization_enabled", True)),
        pronunciations=bool(getattr(settings, "pronunciation_enabled", True)),
        family_settings=settings,
    )
    if not text:
        host._set_status("Document is empty.")
        return
    suffix = ".wav" if provider == "gemini" else ".mp3"

    def render(passage: str, target: Path, cancel: Any, progress: Any) -> Path:
        if safe_mode(host) or presenting(host) or cancel.is_set():
            raise TTSCancelledError("Speech export cancelled.")
        return cloud_tts.export_audio(
            provider,
            passage,
            target,
            api_key,
            model=model,
            voice=voice,
            speed=speed,
            cancel_event=cancel,
            on_progress=progress,
        )

    while True:
        choice = choose_export_action(host)
        if choice == wx.ID_YES:
            break
        if choice != wx.ID_NO:
            return
        passage = document_preview_text(text)
        if not _approve(host, provider, model, passage, preview=True):
            continue
        stop_other_speech(host)

        def preview(cancel: Any, progress: Any, passage: str = passage) -> None:
            with tempfile.TemporaryDirectory(prefix="quill-cloud-document-preview-") as directory:
                path = render(passage, Path(directory) / ("preview" + suffix), cancel, progress)
                if not cancel.is_set():
                    play_file_preview(path, lambda: not cancel.is_set())

        try:
            run_audio_job(host.frame, "Preview document audio", preview)
        except TTSCancelledError:
            host._set_status("Audio preview cancelled.")
        except Exception as error:  # noqa: BLE001 - present safe terminal status
            host._set_status(f"Audio preview failed: {_failure(error)}")

    wildcard = "WAV files (*.wav)|*.wav" if provider == "gemini" else "MP3 files (*.mp3)|*.mp3"
    with wx.FileDialog(
        host.frame,
        message="Save audio",
        wildcard=wildcard,
        style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        defaultFile="document" + suffix,
    ) as dlg:
        if show_modal_dialog(dlg, "Save audio") != wx.ID_OK:
            return
        output_path = Path(dlg.GetPath())
    if not _approve(host, provider, model, text, preview=False):
        return
    cancel = threading.Event()
    cost = cloud_tts.estimate_cost_usd(provider, model, len(text))
    host._set_status(
        f"{host._ai_tts_notice}Exporting {len(text.split())} words with "
        f"{cloud_tts.provider_label(provider)} voice {voice}. {cloud_tts.format_cost(cost)}..."
    )

    def worker() -> None:
        try:
            written = render(text, output_path, cancel, None)
            wx.CallAfter(host._set_status, f"Audio exported: {written}")
        except TTSCancelledError:
            wx.CallAfter(host._set_status, "Audio export cancelled.")
        except Exception as error:  # noqa: BLE001 - every failure must be terminal
            wx.CallAfter(host._set_status, f"Audio export failed: {_failure(error)}")

    threading.Thread(target=worker, daemon=True).start()  # GATE-40-OK: AI bg thread
