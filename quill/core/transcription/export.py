"""One entry point for writing a transcript out: ``render(doc, fmt, options)``.

Every app calls this, so a transcript saved from Cast, Radio, Transcribe,
QUILL or QUILL Lite comes out the same shape (plan appendix C.5).

Today it writes Markdown (the canonical form) and plain text. Word and HTML
follow once the Word writer fixes land (C.5.1 (a) to (c), in
``quill/io/docx_writer.py``):

TODO(transcription plan phase 1, exporter step): render "docx" as Markdown
-> rich document -> Title/Subtitle/Speaker styles -> ``rich_to_docx`` with
properties, language and a pre-filled contents field (C.5.2), and "html" as
``html_page.standalone_html`` plus the header, nav and labelled-section
landmarks (C.5.4). Both belong in ``quill/io`` (Word needs python-docx);
this function will dispatch to them.

Pure and wx-free.
"""

from __future__ import annotations

from quill.core.transcription.document import TranscriptDocument
from quill.core.transcription.options import DEFAULT_OPTIONS, TranscriptRenderOptions
from quill.core.transcription.render_markdown import render_markdown
from quill.core.transcription.render_text import render_text

__all__ = ["FORMATS", "PENDING_FORMATS", "normalise_format", "render"]

#: Formats :func:`render` writes today.
FORMATS: tuple[str, ...] = ("md", "txt")
#: Formats the exporter step of phase 1 adds.
PENDING_FORMATS: tuple[str, ...] = ("docx", "html")

_ALIASES = {
    "md": "md",
    "markdown": "md",
    ".md": "md",
    "txt": "txt",
    "text": "txt",
    ".txt": "txt",
    "docx": "docx",
    "word": "docx",
    ".docx": "docx",
    "html": "html",
    "htm": "html",
    ".html": "html",
    ".htm": "html",
}


def normalise_format(fmt: str) -> str:
    """``"Markdown"``, ``".md"`` and ``"md"`` all as ``"md"``.

    Raises :class:`ValueError` for a format no transcript can be written as.
    """
    found = _ALIASES.get(fmt.strip().lower())
    if found is None:
        raise ValueError(f"A transcript cannot be written as {fmt!r}.")
    return found


def render(
    doc: TranscriptDocument,
    fmt: str,
    options: TranscriptRenderOptions | None = None,
) -> str:
    """*doc* written as *fmt* ("md" or "txt"; "docx" and "html" to come).

    Plain text comes back with CRLF line endings, Markdown with LF; write
    either as UTF-8 without newline translation.
    """
    wanted = normalise_format(fmt)
    chosen = options or DEFAULT_OPTIONS
    if wanted == "md":
        return render_markdown(doc, chosen)
    if wanted == "txt":
        return render_text(doc, chosen)
    # TODO(transcription plan phase 1, exporter step): Word and HTML.
    raise NotImplementedError(
        f"Writing a transcript as {wanted} is not built yet: it is the exporter "
        "step of transcription phase 1, after the Word writer fixes. "
        "Use md or txt for now."
    )
