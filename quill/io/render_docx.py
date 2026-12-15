"""Word transcript with styled turns, linked contents, and document language."""

from __future__ import annotations

from io import BytesIO
from typing import Any

from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

from quill.core.transcription.document import Section, TranscriptDocument
from quill.core.transcription.options import TranscriptRenderOptions
from quill.core.transcription.render_common import (
    AUTOMATIC_NOTICE,
    EMPTY_TRANSCRIPT,
    extra_groups,
    extras_position,
    layout,
    speaker_entries,
    stamp,
    subtitle,
)
from quill.io.docx_properties import DocxProperties
from quill.io.docx_writer import rich_to_docx
from quill.io.rtf_model import RichDocument
from quill.io.xml_text import strip_xml_incompatible


def _clean(text: str) -> str:
    return strip_xml_incompatible(text)[0]


def _element(tag: str, **attrs: str) -> Any:
    element = OxmlElement("w:" + tag)
    for key, value in attrs.items():
        element.set(qn("w:" + key), value)
    return element


def _heading(section: Section, options: TranscriptRenderOptions) -> str:
    title = _clean(section.title) or "Section"
    return f"{title} ({stamp(section.start_ms)})" if options.show_heading_times else title


def _contents(built: Any, doc: TranscriptDocument, options: TranscriptRenderOptions) -> None:
    built.add_heading("Contents", 1)
    built.add_paragraph("Press F9 in the table of contents to update it.")
    for index, section in enumerate(doc.sections, 1):
        paragraph = built.add_paragraph()
        if index == 1:
            paragraph.add_run()._r.append(_element("fldChar", fldCharType="begin"))
            code = _element("instrText")
            code.set(qn("xml:space"), "preserve")
            code.text = r' TOC \o "1-2" \h \z \u \n '
            paragraph.add_run()._r.append(code)
            paragraph.add_run()._r.append(_element("fldChar", fldCharType="separate"))
        link = _element("hyperlink", anchor=f"section{index}")
        link.append(paragraph.add_run(_heading(section, options))._r)
        paragraph._p.append(link)
        if index == len(doc.sections):
            paragraph.add_run()._r.append(_element("fldChar", fldCharType="end"))


def _extras(built: Any, doc: TranscriptDocument, options: TranscriptRenderOptions) -> None:
    for heading, values, listed in extra_groups(doc, options):
        built.add_heading(heading, 1)
        for item in values:
            if text := _clean(item).strip():
                built.add_paragraph(text, style="List Bullet" if listed else "Normal")


def render_docx(doc: TranscriptDocument, options: TranscriptRenderOptions) -> bytes:
    meta = doc.meta
    title = _clean(meta.title).strip() or "Transcript"
    comments = (
        _clean(f"Automatic transcript made by QUILL with {meta.engine}".removesuffix(" with "))
        if meta.automatic
        else ""
    )
    built = rich_to_docx(
        RichDocument(), DocxProperties(title=title, language=meta.language, comments=comments)
    )
    built.core_properties.subject = _clean(meta.show)[:255]
    built.core_properties.keywords = _clean(", ".join(doc.extras.keywords))[:255]
    turn = built.styles.add_style("Transcript Turn", WD_STYLE_TYPE.PARAGRAPH)
    turn.base_style = built.styles["Normal"]
    turn.paragraph_format.space_after = Pt(8)
    continuation = built.styles.add_style("Transcript Continuation", WD_STYLE_TYPE.PARAGRAPH)
    continuation.base_style = turn
    continuation.paragraph_format.left_indent = Inches(0.25)
    built.styles.add_style("Speaker", WD_STYLE_TYPE.CHARACTER).font.bold = True
    built.styles.add_style("Timestamp", WD_STYLE_TYPE.CHARACTER)
    built.add_paragraph(title, "Title")
    if sub := _clean(subtitle(doc)):
        built.add_paragraph(sub, "Subtitle")
    if meta.automatic:
        built.add_paragraph(AUTOMATIC_NOTICE)
    if speakers := speaker_entries(doc, options):
        built.add_heading("Speakers", 1)
        for speaker in speakers:
            if name := _clean(speaker).strip():
                built.add_paragraph(name, "List Bullet")
    bottom = extras_position(options) == "bottom"
    if not bottom:
        _extras(built, doc, options)
    if options.wants_contents(len(doc.sections)):
        _contents(built, doc, options)
    built.add_heading("Transcript", 1)
    if not doc.turns:
        built.add_paragraph(EMPTY_TRANSCRIPT)
    index = 0
    for block in layout(doc, options):
        if block.section:
            index += 1
            heading = built.add_heading(_heading(block.section, options), 2)
            heading.runs[0]._r.addprevious(
                _element("bookmarkStart", id=str(index), name=f"section{index}")
            )
            heading._p.append(_element("bookmarkEnd", id=str(index)))
        for line in block.lines:
            text, label = _clean(line.text), _clean(line.label)
            if not (text.strip() or label or line.time):
                continue
            paragraph = built.add_paragraph(style=continuation if line.continuation else turn)
            if label:
                paragraph.add_run(
                    label + ("" if line.time else ":"),
                    style="Speaker" if options.label_style == "bold" else None,
                )
                paragraph.add_run(" ")
            if line.time:
                paragraph.add_run(f"({line.time})", style="Timestamp")
                paragraph.add_run(": " if label else " ")
            paragraph.add_run(text)
    if bottom:
        _extras(built, doc, options)
    output = BytesIO()
    built.save(output)
    return output.getvalue()
