"""Local, read-only transcript entry points. No queue, remote URL or audio access."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.transcription.document import TranscriptFormatError
from quill.core.transcription.reader_source import from_file
from quill.ui.dialog_contract import show_modal_dialog
from quill.ui.transcript_reader import TranscriptReader

_TITLE = "Read Transcript"
_FILES = (
    "Transcripts (*.vtt, *.webvtt, *.srt, *.json, *.txt)|*.vtt;*.webvtt;*.srt;*.json;*.txt|"
    "WebVTT (*.vtt, *.webvtt)|*.vtt;*.webvtt|SubRip (*.srt)|*.srt|"
    "QUILL or podcast JSON (*.json)|*.json|UTF-8 text (*.txt)|*.txt"
)


def choose_file(host: Any) -> None:
    import wx

    parent = host._dictation_parent()
    with wx.FileDialog(
        parent, _TITLE, wildcard=_FILES, style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST
    ) as picker:
        if host._dictation_run_modal(picker, _TITLE) != wx.ID_OK:
            return
        path = Path(picker.GetPath())
    read_file(host, path, parent=parent)


def read_file(host: Any, path: Path, *, parent: Any, session: Any = None) -> None:
    """Selecting a file never silently opens an editable copy."""
    from quill.ui.work_progress_sources import app_name, say

    def announce(message: str) -> None:
        say(host, message)

    try:
        if session is None:
            from quill.ui.recording_delivery import read_result

            session = read_result(host, path, from_file(path))
    except TranscriptFormatError as exc:
        from quill.ui.recording_delivery import transcript_problem

        announce(transcript_problem(exc))
        return
    except (OSError, ValueError):
        announce("Could not open this transcript. Check that you can read the file.")
        return

    def send(document: str, **kwargs: Any) -> None:
        host._dictation_new_document(document, kwargs["title"])

    modal = (
        getattr(host, "_dictation_run_modal", None)
        or getattr(host, "_show_modal_dialog", None)
        or show_modal_dialog
    )
    in_editor = callable(getattr(host, "_dictation_open_transcript_document", None))
    reader = TranscriptReader(
        parent,
        title=session.doc.meta.title or path.stem,
        cues=session.cues,
        session=session,
        announce=announce,
        show_modal_dialog=modal,
        on_send_to_quill=send if in_editor else None,
        source_app="" if in_editor else (app_name(host) or "QUILL"),
    )
    reader.show()
