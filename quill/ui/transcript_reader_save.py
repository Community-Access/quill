"""A single export path for the reader, Cast's Save command and Transcribe."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

from quill.core.atomic_io import atomic_output
from quill.core.podcasts.transcript_export import safe_filename
from quill.core.transcription.options import TIMESTAMP_CHOICES, TranscriptRenderOptions
from quill.core.transcription.reader_session import ReaderSession
from quill.ui.dialog_contract import show_message_box, show_modal_dialog
from quill.ui.transcript_reader_commands import TIME_NAMES, choose, with_time

FORMATS = {
    "md": "Markdown",
    "txt": "Plain text",
    "docx": "Word document",
    "html": "Web page",
    "vtt": "WebVTT",
    "srt": "SubRip",
    "json": "Podcast transcript JSON",
}
CAPTIONS = {"srt", "vtt", "json"}


def export_options(
    parent: Any, session: ReaderSession, fmt: str, modal: Any
) -> TranscriptRenderOptions | None:
    """The remembered settings are the preselection. This choice applies to one file."""
    chosen = session.shown_options
    if not session.timed and not session.doc.speakers:
        return chosen
    names = ("Show speakers", "Hide speakers")
    title = "Save Transcript As"
    if fmt in CAPTIONS or not session.timed:
        prompt = (
            "Captions always keep their times. Include speakers in this file?"
            if fmt in CAPTIONS
            else "This transcript has no timings. Include speakers in this file?"
        )
        answer = choose(
            parent, title, prompt, list(names), int(not chosen.show_speakers), modal=modal
        )
        return None if answer is None else replace(chosen, show_speakers=answer == 0)
    choices = [(show, mode) for show in (True, False) for mode in TIMESTAMP_CHOICES]
    labels = [
        f"{names[int(not show)]}, timestamps: {TIME_NAMES[TIMESTAMP_CHOICES.index(mode)]}"
        for show, mode in choices
    ]
    index = choices.index((chosen.show_speakers, chosen.timestamps))
    pick = choose(
        parent,
        title,
        "Speakers and timestamps for this file only. All turns will be saved.",
        labels,
        index,
        modal=modal,
    )
    if pick is None:
        return None
    speakers, timestamps = choices[pick]
    return with_time(parent, replace(chosen, show_speakers=speakers), timestamps, modal=modal)


def save_as(
    parent: Any,
    session: ReaderSession,
    announce: Any,
    *,
    modal: Any = show_modal_dialog,
    default: str = "md",
    app: str = "",
) -> str:
    import wx

    extensions = [ext for ext in FORMATS if session.timed or ext not in CAPTIONS]
    if default not in extensions:
        default = "docx" if app == "QUILL Transcribe" else "md"
    wildcard = "|".join(f"{FORMATS[ext]} (*.{ext})|*.{ext}" for ext in extensions)
    meta = session.doc.meta
    title = "Save Transcript As"
    with wx.FileDialog(
        parent,
        title,
        defaultFile=safe_filename(meta.show, meta.title, extension=default),
        wildcard=wildcard,
        style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
    ) as dialog:
        dialog.SetFilterIndex(extensions.index(default))
        if modal(dialog, title) != wx.ID_OK:
            return ""
        path = Path(dialog.GetPath())
        ext = extensions[max(0, dialog.GetFilterIndex())]
    if path.suffix.lower() != f".{ext}":
        path = (
            path.with_suffix("." + ext)
            if path.suffix[1:].lower() in FORMATS
            else Path(str(path) + "." + ext)
        )
        if (
            path.exists()
            and show_message_box(
                f"Replace {path}?", title, wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, parent
            )
            != wx.YES
        ):
            return ""
    if session.store and path.resolve() == session.store.path.resolve():
        announce("Choose a different file. This one holds your speaker edits.")
        return ""
    options = export_options(parent, session, ext, modal)
    if options is None:
        return ""
    try:
        result = session.export(ext, options)
        with atomic_output(path, require_nonempty=True) as temp:
            temp.write_bytes(result if isinstance(result, bytes) else result.encode("utf-8"))
    except (OSError, ImportError, ValueError, RuntimeError) as error:
        announce(f"The transcript could not be saved. {error}")
        return ""
    from quill.core.action_feedback import saved_result
    from quill.ui.outcome_report import keep_outcome

    said = saved_result(path)
    if app:
        from quill.core.transcription.reader_store import remember_format

        if not remember_format(app, ext):
            said += " The format could not be remembered."
    announce(said)
    keep_outcome("Save Transcript As", said, object_name=path.name, path=path)
    return str(path)
