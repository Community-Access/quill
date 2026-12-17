"""Keep WordPress media local to the review task, including on cancellation."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from quill.core.windows_dictation.file_transcribe import FileJob


def select(host: Any, source: Path, *, cast: bool = False) -> FileJob | None:
    """Ask on the UI thread for this one file, never offer a cloud service."""
    import wx

    from quill.core.transcription import reader_store
    from quill.core.transcription.recording_output import RecordingOutput
    from quill.core.windows_dictation.preferences import DictationPreferences
    from quill.ui.dictation_transcribe_dialog import TranscribeFileDialog, job_for
    from quill.ui.transcribe_find_speakers import should_remember
    from quill.ui.transcribe_options import OutputChoice

    defaults = DictationPreferences(remove_fillers=True)
    find = cast and reader_store.cast_find_speakers()
    dialog = TranscribeFileDialog(
        host.parent,
        paths=[source],
        language=defaults.speech_language,
        find_speakers=find,
        load_openai=False,
        announce=host.announce,
        purpose="wordpress",
        result=OutputChoice("review", RecordingOutput(format="md")),
        sample_job=lambda choice, path: (job_for(choice, path, defaults), None),
    )
    try:
        if host.show_modal(dialog, "Transcribe a Recording") != wx.ID_OK:
            return None
        choice = dialog.choice()
        if not choice or choice.paths != (source,) or choice.model.cloud:
            host.announce("Choose an offline speech model for the selected recording.")
            return None
        if cast and should_remember(choice.find_speakers, find):
            try:
                reader_store.remember_cast_speakers(choice.find_speakers)
            except OSError:
                host.announce("Cast could not remember the Find speakers setting.")
        return job_for(choice, source, defaults)
    finally:
        dialog.Destroy()


def review_media(commands: Any, api: Any, media: Any, done: Any, *, making: str) -> None:
    """A downloaded library item lives only until review, never in a restartable queue."""
    from quill.core.safe_paths import safe_filename
    from quill.core.wordpress.listen_engines import download

    host = commands.host
    name = media.title or media.filename
    engines = commands.listen_engines()

    def fetch() -> tuple[tempfile.TemporaryDirectory[str], Path]:
        scratch = tempfile.TemporaryDirectory(prefix="quill-wp-media-")
        # A media label may be a URL or contain path components.
        name = str(media.filename or "").split("?", 1)[0].replace("\\", "/")
        source = Path(scratch.name) / safe_filename(name.rsplit("/", 1)[-1], fallback="recording")
        try:
            download(api, media.source_url, source)
        except BaseException:
            scratch.cleanup()
            raise
        return scratch, source

    def ready(pair: tuple[tempfile.TemporaryDirectory[str], Path]) -> None:
        scratch, source = pair
        try:
            selected = select(host, source)
            if selected is None:
                scratch.cleanup()
                return

            def work() -> Any:
                try:
                    return engines.transcribe(selected)
                finally:
                    scratch.cleanup()

            host.announce(
                f"Making {making} for {name} on this computer. Review will open when ready."
            )
            commands.background(f"transcribing {name}", work, done)
        except BaseException:
            scratch.cleanup()
            raise

    commands.background(f"getting {name}", fetch, ready)
