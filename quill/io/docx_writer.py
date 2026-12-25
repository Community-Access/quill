"""Native Word (.docx) writer built on python-docx.

The legacy export path runs Markdown through Pandoc, whose docx writer silently
drops the per-run font family, point size, color, highlight and per-paragraph
alignment that QUILL's hidden-codes feature
(``the QUILL PRD hidden-codes appendix``) materializes. This module
consumes the shared :class:`~quill.io.rtf_model.RichDocument` and writes those
attributes onto real Word runs and paragraphs, so a styled QUILL document opens in
Word with its formatting intact and its structure screen-reader navigable.

python-docx is an optional dependency. :func:`python_docx_available` reports
whether it is importable; callers (``quill.io.export.write_docx_document``) fall
back to the Pandoc path when it is not, so docx export never hard-fails.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

from quill.core.highlights import docx_highlight_member
from quill.io.docx_math import convert_equations, omml_fragment_for_latex, split_math_segments
from quill.io.docx_properties import (
    DocxProperties,
    apply_properties,
    docx_language,
    metadata_language,
    title_from_rich,
)
from quill.io.rtf_model import RichDocument, RichParagraph, markdown_to_rich
from quill.io.text import _emit_save_warning
from quill.io.xml_text import count_xml_incompatible, strip_xml_incompatible

if TYPE_CHECKING:
    from quill.core.document import Document

__all__ = [
    "DocxProperties",
    "drop_spacing_blank_lines",
    "python_docx_available",
    "rich_to_docx",
    "rich_to_docx_bytes",
    "write_docx",
]

_LOG = logging.getLogger(__name__)

_NAMED_COLORS: dict[str, tuple[int, int, int]] = {
    "red": (255, 0, 0),
    "green": (0, 128, 0),
    "blue": (0, 0, 255),
    "black": (0, 0, 0),
    "white": (255, 255, 255),
    "yellow": (255, 255, 0),
    "orange": (255, 165, 0),
    "purple": (128, 0, 128),
    "gray": (128, 128, 128),
    "grey": (128, 128, 128),
}

#: python-docx highlight is an enum of named indices, not arbitrary RGB. The
#: mapping is Word's whole palette (quill.core.highlights), which also reads the
#: ``#RRGGBB`` values a Rich Edit control writes back -- the old six-name table
#: did not, so every highlight in a Word document saved from rich mode came out
#: yellow. A value that names no colour at all still falls back to yellow.


def python_docx_available() -> bool:
    """Return ``True`` when python-docx can be imported."""
    try:
        import docx  # noqa: F401
    except ImportError:
        return False
    return True


def _parse_rgb(value: str) -> tuple[int, int, int] | None:
    text = value.strip()
    if text.startswith("#"):
        digits = text[1:]
        if len(digits) == 3:
            digits = "".join(char * 2 for char in digits)
        if len(digits) == 6:
            try:
                return (int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16))
            except ValueError:
                return None
        return None
    return _NAMED_COLORS.get(text.lower())


#: Named paragraph styles -> Word built-in style names.
_NAMED_STYLES = {
    "quote": "Quote",
    "title": "Title",
    "subtitle": "Subtitle",
    "caption": "Caption",
}
#: line-spacing attribute value -> python-docx multiple.
_LINE_SPACING = {"1": 1.0, "1.5": 1.5, "2": 2.0}


def _paragraph_style(paragraph: RichParagraph) -> str | None:
    if paragraph.style == "heading":
        level = min(max(paragraph.level, 1), 6)
        return f"Heading {level}"
    if paragraph.style == "bullet":
        return "List Bullet"
    if paragraph.style == "numbered":
        return "List Number"
    if paragraph.named_style in _NAMED_STYLES:
        return _NAMED_STYLES[paragraph.named_style]
    return None


def rich_to_docx(document: RichDocument, properties: DocxProperties | None = None) -> Any:
    """Build a python-docx ``Document`` from a :class:`RichDocument`.

    *properties* are what the file says about itself (title, author, dates,
    language; :mod:`quill.io.docx_properties`). Without them the title is the
    document's own Title paragraph or first heading and the language en-US --
    never python-docx's template values, which every QUILL .docx carried until
    2026-12-15.

    An empty paragraph here is kept: a :class:`RichDocument` comes from a rich
    editor, Word or RTF, where an empty paragraph is one somebody made, and
    dropping it would rewrite their document. Markdown's blank lines, which are
    only separators, are removed before they get this far
    (:func:`drop_spacing_blank_lines`).

    Raises ``ModuleNotFoundError`` (via the import) when python-docx is absent;
    callers should gate on :func:`python_docx_available` first.

    Every piece of text goes in through :func:`_add_run`, which drops the
    control characters XML cannot hold. Before that, one of them anywhere in a
    document made Save raise out of lxml (#1500) -- a crash at the one moment an
    editor must not have one. :func:`write_docx` counts them from the source
    text and says how many went, rather than threading a counter through every
    paragraph, table cell and run on the way down.
    """
    import docx
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
    from docx.shared import Pt, RGBColor

    align_map = {
        "left": WD_ALIGN_PARAGRAPH.LEFT,
        "right": WD_ALIGN_PARAGRAPH.RIGHT,
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
    }

    out = docx.Document()
    keys = list(
        dict.fromkeys(
            (part.content, part.display)
            for para in document.paragraphs
            for span in para.spans
            if "$$" in span.text or "\\(" in span.text
            for part in split_math_segments(span.text)
            if part.is_math
        )
    )
    batch = convert_equations(keys) if len(keys) > 1 else None
    # One formula, however often it repeats, is asked for once per save: a
    # conversion that fails is no longer remembered between saves (#2866), so
    # without this a document repeating it would start Pandoc for every copy.
    single: dict[tuple[str, bool], str | None] = {}

    def add_paragraph(paragraph: RichParagraph) -> None:
        para = out.add_paragraph()
        style = _paragraph_style(paragraph)
        if style is not None:
            try:
                para.style = style
            except KeyError:  # pragma: no cover - template without the named style
                pass
        if paragraph.align in align_map:
            para.alignment = align_map[paragraph.align]
        fmt = para.paragraph_format
        if paragraph.line_spacing in _LINE_SPACING:
            fmt.line_spacing = _LINE_SPACING[paragraph.line_spacing]
        if paragraph.space_before:
            fmt.space_before = Pt(paragraph.space_before)
        if paragraph.space_after:
            fmt.space_after = Pt(paragraph.space_after)
        if paragraph.indent:
            fmt.left_indent = Pt(paragraph.indent)
        if paragraph.first_line_indent:
            fmt.first_line_indent = Pt(paragraph.first_line_indent)
        for span in paragraph.spans:
            span_runs = []
            for segment in split_math_segments(span.text):
                if segment.is_math:
                    math_key = (segment.content, segment.display)
                    if batch is not None:
                        fragment = batch.get(math_key)
                    else:
                        if math_key not in single:
                            single[math_key] = omml_fragment_for_latex(
                                segment.content, display=segment.display
                            )
                        fragment = single[math_key]
                    if fragment is not None:
                        from docx.oxml import parse_xml

                        para._p.append(parse_xml(fragment))
                        continue
                    # Pandoc unavailable or conversion failed: keep the literal text
                    # rather than silently dropping the equation.
                    delimited = (
                        f"$${segment.content}$$" if segment.display else f"\\({segment.content}\\)"
                    )
                    run = _add_run(para, delimited)
                else:
                    run = _add_run(para, segment.content)
                span_runs.append(run)
                run.bold = span.bold or None
                run.italic = span.italic or None
                run.underline = span.underline or None
                if span.strike:
                    run.font.strike = True
                # superscript and subscript share one w:vertAlign element, so set only
                # the active one; assigning the other (even None) would clear it.
                if span.superscript:
                    run.font.superscript = True
                elif span.subscript:
                    run.font.subscript = True
                font_family, _removed = strip_xml_incompatible(span.font_family or "")
                if font_family:
                    run.font.name = font_family
                if span.font_size_pt:
                    run.font.size = Pt(span.font_size_pt)
                if span.color:
                    rgb = _parse_rgb(span.color)
                    if rgb is not None:
                        run.font.color.rgb = RGBColor(*rgb)
                if span.highlight:
                    name = docx_highlight_member(span.highlight) or "YELLOW"
                    run.font.highlight_color = getattr(WD_COLOR_INDEX, name)
            # The relationship target is XML too: a control character in it
            # would make python-docx refuse the whole save (#3642).
            href, _removed = strip_xml_incompatible(span.href or "")
            if href and span_runs:
                _wrap_runs_in_hyperlink(para, href, span_runs)

    paras = document.paragraphs
    index = 0
    total = len(paras)
    while index < total:
        block = _table_block_length(paras, index)
        if block:
            _emit_table(out, paras[index : index + block])
            index += block
            # Two adjacent tables would merge into one in Word; separate them.
            if index < total and _table_block_length(paras, index):
                out.add_paragraph()
            continue
        paragraph = paras[index]
        index += 1
        if paragraph.style == "pagebreak":
            out.add_page_break()
            continue
        add_paragraph(paragraph)
    apply_properties(out, properties or DocxProperties(title=title_from_rich(document)))
    return out


def _add_run(paragraph: Any, text: str) -> Any:
    """Add a run carrying *text*, minus anything XML cannot hold (#1500).

    The one seam every piece of body text passes through. A single control
    character anywhere -- pasted from a terminal, returned by a dictation
    bridge, recovered off a damaged disk -- used to raise out of lxml at the
    moment of saving, which is the moment an editor is least allowed to fail.
    There is no way to keep such a character in a Word file, so the only
    question was whether losing it costs the character or the whole save.
    """
    safe, _removed = strip_xml_incompatible(text)
    return paragraph.add_run(safe)


_SEPARATOR_CELL_RE = re.compile(r"^:?-+:?$")


def _split_table_cells(line: str) -> list[str]:
    """Split a GFM table row (``| a | b |``) into unescaped cell strings.

    Mirrors :func:`quill.io.docx_reader._cell_text`'s escaping: cells escape a
    literal pipe as ``\\|`` and a backslash as ``\\\\``, so we split on pipes not
    preceded by a backslash and then unescape.
    """
    inner = line.strip()
    if inner.startswith("|"):
        inner = inner[1:]
    if inner.endswith("|"):
        inner = inner[:-1]
    cells = re.split(r"(?<!\\)\|", inner)
    return [c.strip().replace("\\|", "|").replace("\\\\", "\\") for c in cells]


def _is_plain_body(paragraph: RichParagraph) -> bool:
    """A default body paragraph (no heading/list/pagebreak style), the only kind
    a GFM table row is ever represented as."""
    return paragraph.style in ("", "paragraph", None)


def _is_table_row(text: str) -> bool:
    stripped = text.strip()
    return stripped.startswith("|") and stripped.endswith("|") and len(stripped) >= 2


def _is_separator_row(text: str) -> bool:
    if not _is_table_row(text):
        return False
    cells = _split_table_cells(text)
    return bool(cells) and all(_SEPARATOR_CELL_RE.match(c) for c in cells)


def _table_block_length(paras: list[RichParagraph], start: int) -> int:
    """Number of paragraphs forming a GFM table starting at ``start`` (0 if none).

    A table is a header row, a ``---`` separator row, then zero or more body
    rows -- exactly the shape :func:`docx_reader._table_to_rich_paragraphs`
    emits and that ``markdown_to_rich`` produces from a Markdown/HTML table.
    """
    if start + 1 >= len(paras):
        return 0
    if not _is_plain_body(paras[start]) or not _is_table_row(paras[start].text()):
        return 0
    if not _is_separator_row(paras[start + 1].text()):
        return 0
    length = 2
    while start + length < len(paras):
        row = paras[start + length]
        if not _is_plain_body(row) or not _is_table_row(row.text()):
            break
        if _is_separator_row(row.text()):
            break
        # A body row that is itself immediately followed by a separator is the
        # header of the *next* table -- stop so the tables stay distinct.
        following = paras[start + length + 1] if start + length + 1 < len(paras) else None
        if following is not None and _is_separator_row(following.text()):
            break
        length += 1
    return length


def _emit_table(out: Any, block: list[RichParagraph]) -> None:
    """Emit ``block`` (header, separator, body rows) as a real Word table.

    Reconstructs an editable ``w:tbl`` -- with a bold, repeated header row
    marked ``<w:tblHeader>`` so assistive technology announces column headers --
    instead of leaving the Markdown pipe-text as literal paragraphs.
    """
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    header = _split_table_cells(block[0].text())
    body = [_split_table_cells(p.text()) for p in block[2:]]
    columns = max([len(header)] + [len(r) for r in body] + [1])

    table = out.add_table(rows=1 + len(body), cols=columns)
    try:
        table.style = "Table Grid"
    except KeyError:  # pragma: no cover - template without the built-in style
        pass

    def _fill(cells: Any, values: list[str], *, bold: bool) -> None:
        for col, value in enumerate(values[:columns]):
            paragraph = cells[col].paragraphs[0]
            run = _add_run(paragraph, value)
            run.bold = bold or None

    header_row = table.rows[0]
    _fill(header_row.cells, header, bold=True)
    # Mark the first row as a repeating header (accessibility + long tables).
    trPr = header_row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    trPr.append(tbl_header)

    for offset, values in enumerate(body, start=1):
        _fill(table.rows[offset].cells, values, bold=False)


def _wrap_runs_in_hyperlink(paragraph: Any, url: str, runs: list) -> None:
    """Move ``runs`` into a real ``<w:hyperlink>`` with an external relationship.

    python-docx has no high-level hyperlink writer, so this is the OPC recipe:
    relate the URL, create the ``w:hyperlink`` element in the run's place, and
    reparent the run(s) into it -- so the href round-trips (read back via
    ``iter_inner_content``) instead of a link degrading to plain text.
    """
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    r_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    runs[0]._r.addprevious(hyperlink)
    for run in runs:
        hyperlink.append(run._r)


def rich_to_docx_bytes(document: RichDocument, properties: DocxProperties | None = None) -> bytes:
    """Serialize a :class:`RichDocument` to in-memory ``.docx`` bytes."""
    import io

    buffer = io.BytesIO()
    rich_to_docx(document, properties).save(buffer)
    return buffer.getvalue()


_CODE_FENCE_RE = re.compile(r"^\s*(```|~~~)")


def drop_spacing_blank_lines(markdown: str) -> str:
    """*markdown* without the blank lines that separate its blocks.

    In Markdown a blank line is not a paragraph; it only ends the one before
    it. The writer turns each line into a Word paragraph, so every blank line
    used to arrive in Word as an empty paragraph -- spacing made of nothing,
    which Word's Accessibility Checker flags and a screen reader announces as
    "blank" between every pair of paragraphs. The space between paragraphs
    comes from the paragraph styles instead (the template's Normal has space
    after, and each heading space before).

    Blank lines inside a fenced code block are kept: there they are part of
    the code, which is meant exactly as written. Markdown has no way to ask for
    an empty paragraph elsewhere; somebody who wants a visible gap writes a
    page break or a line with a non-breaking space, and both are kept.
    """
    kept: list[str] = []
    in_code = False
    for line in markdown.split("\n"):
        if _CODE_FENCE_RE.match(line):
            in_code = not in_code
        elif not in_code and not line.strip():
            continue
        kept.append(line)
    return "\n".join(kept)


def write_docx(
    document: Document, target: Path, *, language: str | None = None, title: str | None = None
) -> Path:
    """Write ``document``'s canonical markup to ``target`` as a native ``.docx``.

    The markup is converted to the shared :class:`RichDocument` first, so headings,
    bullets, emphasis, and all hidden-codes attributes (font, size, color,
    highlight, alignment) are carried onto Word runs and paragraphs. When the
    document has a Header/Footer Builder spec (#892), it is written as real
    Word header/footer parts with a live PAGE field.

    The file is titled *title*, else the title its source declared (an EPUB's,
    a Kindle book's), else its own Title paragraph or first heading, else the
    file name. Its language is the one its source declared, else *language*
    (the caller's spelling language), else en-US.
    """
    from quill.core.storage import write_bytes_atomic

    # Counted here rather than threaded down through every run: one pass over
    # the source text answers the only question a caller has, which is whether
    # anything was lost and how much (#1500).
    removed = count_xml_incompatible(document.text)
    if removed:
        _LOG.warning(
            "Removed %d character(s) Word cannot store while writing %s "
            "(control characters are not representable in .docx)",
            removed,
            target.name,
        )
    rich = markdown_to_rich(drop_spacing_blank_lines(document.text))
    metadata = document.source_metadata
    declared_title = str(metadata.get("title") or "").strip()
    properties = DocxProperties(
        title=title or declared_title or title_from_rich(rich) or Path(target).stem,
        language=metadata_language(metadata) or docx_language(language),
    )
    built = rich_to_docx(rich, properties)
    # Atomic write: serialize to memory, then write the bytes via temp +
    # os.replace so a failure mid-serialize never destroys the previous file at
    # ``target``.
    write_bytes_atomic(target, _docx_bytes_with_header_footer(built, document, target))
    return target


def _saved_header_footer_spec(document: Document, target: Path) -> Any:
    """The document's saved Header/Footer spec when it has content, else None."""
    try:
        from quill.core.header_footer_store import HeaderFooterStore, key_for
        from quill.io.header_footer_export import spec_has_content

        spec = HeaderFooterStore.load().get(key_for(document.path or target))
        return spec if spec is not None and spec_has_content(spec) else None
    except Exception:  # noqa: BLE001 - never fail the save over a header
        return None


def _docx_bytes_with_header_footer(built: Any, document: Document, target: Path) -> bytes:
    """*built* as ``.docx`` bytes, with the saved Header/Footer spec when it applies.

    The header and footer are presentation, and their export must never be the
    reason a save fails. It must not be the reason a save lies, either: when
    writing them fails part-way, the file is saved from the copy made before
    they were touched -- no half-written header -- and the person is told the
    headers and footers are missing (#2866).
    """
    import io

    def serialise() -> bytes:
        buffer = io.BytesIO()
        built.save(buffer)
        return buffer.getvalue()

    spec = _saved_header_footer_spec(document, target)
    if spec is None:
        return serialise()
    plain = serialise()
    try:
        import datetime

        from quill.io.header_footer_export import docx_apply_header_footer

        name = Path(target).name
        docx_apply_header_footer(
            built,
            spec,
            title=name.rsplit(".", 1)[0] if "." in name else name,
            filename=name,
            date=datetime.date.today().isoformat(),
        )
        return serialise()
    except Exception:  # noqa: BLE001 - never fail the save over a header
        _LOG.warning("Header/footer export failed for %s", Path(target).name, exc_info=True)
        _emit_save_warning(
            f"{Path(target).name} was saved without its headers and footers, "
            "because they could not be written. The text of the document is complete."
        )
        return plain
