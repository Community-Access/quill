"""The offline caption command shared by QUILL and Audio Studio."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.speech.provider import SpeechError, TranscriptionRequest
from quill.core.transcription.service import select_local, transcribe_provider
from quill.core.windows_dictation.speech_language import coerce_speech_language


def generate(
    host: Any,
    wildcard: Callable[[], str],
    finish: Callable[[object, Path], None],
    source: Path | None = None,
) -> None:
    """Find the local model in the background, pick a file and return timed speech."""
    if bool(getattr(host, "_safe_mode", False)):
        host._announce("Generating captions is disabled in Safe Mode.")
        return
    settings = host.settings
    language = coerce_speech_language(getattr(settings, "windows_dictation_speech_language", ""))
    engine = str(getattr(settings, "speech_provider", "") or "")
    model = str(getattr(settings, "speech_default_model_id", "") or "")
    title = "Generate Captions"

    def find(_progress: Any) -> tuple[object, str] | None:
        registry = host._speech_registry()
        chosen = registry.get(engine) if engine else None
        # Vosk remains chapter-only. A saved online engine never makes this a cloud job.
        use = (
            engine
            if chosen and engine != "vosk" and not getattr(chosen, "requires_network", False)
            else None
        )
        try:
            return select_local(registry, model or None, use, language)
        except SpeechError:
            return None

    def ready(selection: tuple[object, str] | None) -> None:
        wx = host._wx
        if selection is None:
            if (
                host._show_message_box(
                    "No matching offline speech model is installed. Open Manage Speech Models?",
                    title,
                    wx.ICON_INFORMATION | wx.YES_NO,
                )
                == wx.YES
            ):
                host.open_speech_models()
            return
        selected, model_id = selection
        path = source
        if path is None:
            with wx.FileDialog(
                host.frame,
                "Choose an audio or video file to caption",
                wildcard=wildcard(),
                style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
            ) as dialog:
                if host._show_modal_dialog(dialog, title) != wx.ID_OK:
                    return
                path = Path(dialog.GetPath())
        request = TranscriptionRequest(path, model_id, language=language, output_timestamps=True)

        def work(progress: Any) -> object:
            def report(fraction: float, message: str) -> None:
                progress(message, int(fraction * 100), 100)

            return transcribe_provider(selected, request, report)

        host._run_background_task(
            f"Captioning {path.name}", work, lambda result: finish(result, request.source_path)
        )

    host._run_background_task(f"Checking speech models for {title}", find, ready)
