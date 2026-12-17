"""Open a recording only on an explicit activation of its result or notification.

No editor, selection or native window handle survives a background job.
A cursor destination is local to the app where it was requested.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.transcription import reader_store
from quill.core.transcription.document import TranscriptFormatError
from quill.core.transcription.reader_session import ReaderSession
from quill.core.transcription.recording_output import RecordingOutput
from quill.core.windows_dictation.file_queue import DONE, TranscriptionJob


def _matching(host: Any, path: Path, job_id: str) -> TranscriptionJob | None:
    from quill.ui.transcription_queue_repository import repository_for

    try:
        queue = repository_for(host)
        rows = [queue.get(job_id)] if job_id else queue.jobs()
        return next(
            (
                job
                for job in rows
                if job
                and job.state == DONE
                and job.output_id == path.stem
                and Path(job.output_path) == path
            ),
            None,
        )
    except (OSError, ValueError, TypeError):
        return None


def _wrapper(host: Any) -> Any:
    current = getattr(host, "_host_rich_wrapper", None)
    if callable(current):
        return current()
    editor = getattr(host, "editor", None)
    return editor if getattr(editor, "mode", None) == "rich" else None


def _document(session: ReaderSession, *, rich: bool) -> tuple[str, list[tuple[int, int]]]:
    """Real outline levels or the editors' native Markdown headings. One paragraph per turn."""
    from quill.core.transcription.render_common import (
        AUTOMATIC_NOTICE,
        extra_groups,
        extras_position,
        layout,
        stamp,
    )

    lines: list[str] = []
    headings: list[tuple[int, int]] = []
    doc, options = session.doc, session.shown_options

    def heading(value: str, level: int) -> None:
        headings.append((len(lines), level))
        lines.append(("" if rich else "#" * level + " ") + " ".join(value.splitlines()))
        if not rich:
            lines.append("")

    heading(doc.meta.title or "Transcript", 1)
    if doc.meta.automatic:
        lines.append(AUTOMATIC_NOTICE)
        if not rich:
            lines.append("")

    def extras(where: str) -> None:
        if extras_position(options) != where:
            return
        for title, items, bulleted in extra_groups(doc, options):
            heading(title, 2)
            for item in items:
                lines.append(("- " if bulleted else "") + " ".join(item.splitlines()))
                if not rich and not bulleted:
                    lines.append("")
            if bulleted and not rich:
                lines.append("")

    extras("top")
    for block in layout(doc, options):
        if block.section:
            title = block.section.title
            if options.show_heading_times:
                title += f" ({stamp(block.section.start_ms)})"
            heading(title, 2)
        for line in block.lines:
            label = f"{line.label}: " if line.label else ""
            when = f"({line.time}) " if line.time else ""
            text = label + when + " ".join(line.text.splitlines())
            if line.continuation and lines:
                lines[-1] += " " + text
            else:
                if not rich and lines and lines[-1]:
                    lines.append("")
                lines.append(text)
        if not rich:
            lines.append("")
    extras("bottom")
    body = "\n".join(lines).rstrip() + "\n"
    # Windows Rich Edit TOM counts CR as one unit and astral characters as
    # two. Wrapped visual lines are not document paragraphs.
    offsets = []
    position = 0
    for line in lines:
        offsets.append(position)
        position += len(line.encode("utf-16-le")) // 2 + 1
    return body, [(offsets[row], level) for row, level in headings]


def _insert(host: Any, session: ReaderSession, cursor: bool) -> bool:
    control = host._dictation_control() if cursor else None
    if cursor and (
        control is None
        or not control.IsEditable()
        or getattr(host, "_document_is_read_only", lambda: False)()
    ):
        host._dictation_say("The document is read-only. Open a writable document and try again.")
        return False
    owner = host
    if control is None:
        owner, control = host._dictation_open_transcript_document()
    wrapper = _wrapper(owner)
    body, headings = _document(session, rich=wrapper is not None)
    start = 0
    if cursor:
        # Collapse to the end of the selection. WriteText would otherwise delete it.
        end = max(control.GetSelection())
        control.SetInsertionPoint(end)
        if end and not control.GetRange(end - 1, end).endswith(("\r", "\n")):
            body = "\n" + body
            end += 1
        start = end
    control.WriteText(body)
    warning = ""
    if wrapper:
        try:
            for offset, level in headings:
                wrapper.set_heading_at(start + offset, level)
        except RuntimeError:
            warning = " Some headings could not be styled."
    if not cursor:
        control.SetInsertionPoint(0)
    message = (
        "Transcript inserted at the cursor." if cursor else "Transcript opened in a new document."
    )
    host._dictation_say(message + warning)
    return True


def _export(host: Any, session: ReaderSession, output: RecordingOutput) -> None:
    from quill.ui.transcript_reader_save import save_as

    save_as(
        host._dictation_parent(),
        session,
        host._dictation_say,
        modal=host._dictation_run_modal,
        default=output.format,
        app=host._dictation_app_name(),
    )


def _current_session(session: ReaderSession, output: RecordingOutput) -> ReaderSession:
    """Share Cast edits across entry points, but only for this exact recording."""
    episode = output.episode
    if episode is None or not session.cues:
        return session
    from quill.core.podcasts import transcripts
    from quill.core.transcription.recording_result import cast_recording

    vtt = transcripts.cues_to_vtt(session.cues)
    doc, cues, store = cast_recording(episode.show_id, episode.key, vtt)
    if doc is None or cues != session.cues:
        return session
    current = ReaderSession.open(doc, cues=cues, options=session.options)
    current.store = store
    return current


def read_result(host: Any, path: Path, session: ReaderSession) -> ReaderSession:
    """Read Transcript stays read-only, including jobs configured for the cursor."""
    if not callable(getattr(host, "_dictation_data_dir", None)):
        return session
    job = _matching(host, path, "")
    if job is not None and job.output:
        try:
            output = job.file_job().output
            if output:
                return _current_session(session, output)
        except (OSError, ValueError):
            pass
    return session


def transcript_problem(error: TranscriptFormatError) -> str:
    """The reader already gives a next step. Keep the support code out of speech."""
    return str(error.args[0]) if error.args else "Choose a readable UTF-8 transcript."


def read_saved_text(path: Path, say: Callable[[str], None]) -> str | None:
    """Give one safe explanation before opening a window or changing an editor."""
    from quill.core.transcription.reader_source import read_source_text

    try:
        return read_source_text(path)
    except TranscriptFormatError as error:
        say(transcript_problem(error))
        return None


def open_result(host: Any, path: Path, *, job_id: str = "") -> bool:
    """Keep each host's fallback for jobs without recording options."""
    job = _matching(host, path, job_id)
    if job is None:
        return False
    from quill.core.transcription.reader_source import from_text

    plain = not job.output and job.destination != "cursor"
    if plain and not callable(getattr(host, "_dictation_open_transcript_document", None)):
        # Cast and Transcribe already have their own read-only routes for older results.
        return False
    text = read_saved_text(path, host._dictation_say)
    if text is None:
        return True
    if plain:
        # Never open the private file for editing. Match the notification's untitled copy.
        host._dictation_new_document(text, job.name)
        return True
    try:
        output = job.file_job().output or RecordingOutput()
        session = from_text(
            text,
            job.name,
            path,
            automatic=True,
            options=output.render_options(reader_store.load_options()),
        )
        session = _current_session(session, output)
    except (OSError, ValueError, TranscriptFormatError):
        host._dictation_say("This transcript could not be opened. Try Read Transcript in Progress.")
        return True
    app = host._dictation_app_name()
    if app == "QUILL Transcribe":
        host._review_transcript(
            text,
            Path(job.name),
            from_notice=True,
            source=path,
            session=session,
            default=output.format,
        )
    elif callable(getattr(host, "_dictation_open_transcript_document", None)):
        inserted = _insert(host, session, job.destination == "cursor" and job.app == app)
        if inserted and output.format != "document" and job.app == app:
            _export(host, session, output)
    else:
        from quill.ui.transcript_reader_open import read_file

        read_file(host, path, parent=host._dictation_parent(), session=session)
    return True
