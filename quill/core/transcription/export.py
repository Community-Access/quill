"""One entry point for writing a transcript out: ``render(doc, fmt, options)``.

Every app calls this, so a transcript saved from Cast, Radio, Transcribe,
QUILL or QUILL Lite comes out the same shape (plan appendix C.5).

Pure and wx-free.
"""

from __future__ import annotations

from typing import Literal, overload

from quill.core.transcription.document import TranscriptDocument
from quill.core.transcription.options import DEFAULT_OPTIONS, TranscriptRenderOptions
from quill.core.transcription.render_captions import render_captions
from quill.core.transcription.render_markdown import render_markdown
from quill.core.transcription.render_text import render_text

__all__ = ["FORMATS", "PENDING_FORMATS", "normalise_format", "render"]

#: Formats :func:`render` writes today.
FORMATS: tuple[str, ...] = ("md", "txt", "docx", "html", "vtt", "srt", "json")
#: Formats the exporter step of phase 1 adds.
PENDING_FORMATS: tuple[str, ...] = ()

_ALIASES = {
    "vtt": "vtt",
    ".vtt": "vtt",
    "webvtt": "vtt",
    "srt": "srt",
    ".srt": "srt",
    "subrip": "srt",
    "json": "json",
    ".json": "json",
    "podcast": "json",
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


@overload
def render(
    doc: TranscriptDocument,
    fmt: Literal["md", "markdown", "txt", "text", "html", "htm", "vtt", "srt", "json"],
    options: TranscriptRenderOptions | None = None,
) -> str: ...


@overload
def render(
    doc: TranscriptDocument,
    fmt: Literal["docx", "word"],
    options: TranscriptRenderOptions | None = None,
) -> bytes: ...


@overload
def render(
    doc: TranscriptDocument, fmt: str, options: TranscriptRenderOptions | None = None
) -> str | bytes: ...


def render(
    doc: TranscriptDocument,
    fmt: str,
    options: TranscriptRenderOptions | None = None,
) -> str | bytes:
    """Return the exported document. Word is binary and plain text uses CRLF."""
    wanted = normalise_format(fmt)
    chosen = options or DEFAULT_OPTIONS
    if wanted in ("vtt", "srt", "json"):
        return render_captions(doc, wanted, chosen)
    if wanted == "md":
        return render_markdown(doc, chosen)
    if wanted == "txt":
        return render_text(doc, chosen)
    if wanted == "html":
        from quill.io.render_html import render_html

        return render_html(doc, chosen)
    from quill.io.render_docx import render_docx

    return render_docx(doc, chosen)
