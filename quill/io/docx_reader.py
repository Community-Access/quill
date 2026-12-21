"""Native Word (.docx) reader into :class:`RichDocument` (Phase 7, docx rich mode).

The exact inverse of :mod:`quill.io.docx_writer`: it reads the same vocabulary
that writer emits — Heading 1-6 / List Bullet / Quote-Title-Subtitle-Caption
paragraph styles, per-run bold/italic/underline/strike/super/subscript, font
family and point size, text color, highlight, and paragraph alignment — into
the shared :class:`RichDocument` model. Reader and writer sharing one model is
what makes the docx rich round trip symmetric by construction.

Editable Word documents are *reconstructive*: no editor control hosts .docx
natively, so a rich edit session is docx -> RichDocument -> RTF -> the native
rich control, and save reverses it through ``rich_to_docx_bytes``. Anything
outside the vocabulary is therefore lost on save — which is why
:func:`scan_docx_features` inventories those features honestly *before* the
user commits, and why the UI backs up a flagged original before the first
overwrite. QUILL never silently rewrites someone's Word file.

python-docx is optional (as in the writer): :func:`python_docx_available`
gates; absent, callers stay on the classic read-extract path.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

from quill.core.highlights import HIGHLIGHT_COLOURS
from quill.io.docx_writer import python_docx_available
from quill.io.rtf_model import InlineSpan, RichDocument, RichParagraph

__all__ = ["python_docx_available", "read_docx_rich", "scan_docx_features"]

#: Word built-in style names -> RichDocument named styles (writer table, inverted).
_NAMED_STYLES = {
    "Quote": "quote",
    "Title": "title",
    "Subtitle": "subtitle",
    "Caption": "caption",
}

#: WD_COLOR_INDEX member names -> the hidden-codes highlight vocabulary, all
#: fifteen of Word's colours (quill.core.highlights). The seven-name table this
#: replaced read Word's darker eight -- teal, violet, dark red and the rest -- as
#: no highlight at all, so those passages vanished on open.
_HIGHLIGHT_VALUES = {colour.docx_member: colour.name for colour in HIGHLIGHT_COLOURS}

_ALIGNMENTS = {"LEFT": "left", "RIGHT": "right", "CENTER": "center", "JUSTIFY": "justify"}


def _paragraph_shape(style_name: str) -> tuple[str, int, str | None]:
    """Map a Word style name to (style, heading level, named_style)."""
    name = (style_name or "").strip()
    if name.startswith("Heading "):
        try:
            level = int(name.removeprefix("Heading ").strip())
        except ValueError:
            level = 0
        if 1 <= level <= 6:
            return "heading", level, None
    if name.startswith("List Bullet"):
        return "bullet", 0, None
    if name.startswith("List Number"):
        return "numbered", 0, None
    if name in _NAMED_STYLES:
        return "paragraph", 0, _NAMED_STYLES[name]
    return "paragraph", 0, None


def _span_from_run(run: Any, *, href: str | None = None) -> InlineSpan:
    font = run.font
    color = None
    rgb = getattr(getattr(font, "color", None), "rgb", None)
    if rgb is not None:
        color = f"#{rgb!s}".lower() if not str(rgb).startswith("#") else str(rgb).lower()
    highlight = None
    highlight_value = getattr(font, "highlight_color", None)
    if highlight_value is not None:
        highlight = _HIGHLIGHT_VALUES.get(getattr(highlight_value, "name", str(highlight_value)))
    size = getattr(font, "size", None)
    return InlineSpan(
        text=str(run.text),
        bold=bool(run.bold),
        italic=bool(run.italic),
        underline=bool(run.underline),
        strike=bool(getattr(font, "strike", False)),
        superscript=bool(getattr(font, "superscript", False)),
        subscript=bool(getattr(font, "subscript", False)),
        font_family=getattr(font, "name", None),
        font_size_pt=int(size.pt) if size is not None else None,
        color=color,
        highlight=highlight,
        href=href,
    )


def _iter_body_blocks(source: Any) -> Any:
    """Yield the document body's paragraphs and tables in reading order.

    python-docx exposes ``source.paragraphs`` and ``source.tables`` as separate
    flat lists, losing their interleaving. Walking the body XML preserves order,
    so a table lands where it actually sits between paragraphs.
    """
    from docx.oxml.table import CT_Tbl
    from docx.oxml.text.paragraph import CT_P
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    def walk(container: Any) -> Any:
        for child in container.iterchildren():
            if isinstance(child, CT_P):
                yield Paragraph(child, source)
            elif isinstance(child, CT_Tbl):
                yield Table(child, source)
            elif child.tag == f"{_W_NS}sdt":
                # A block content control (cover page, form, TOC) holds its
                # paragraphs in w:sdtContent; skipping it dropped them (#2855).
                content = child.find(f"{_W_NS}sdtContent")
                if content is not None:
                    yield from walk(content)

    yield from walk(source.element.body)


def _cell_paragraphs(cell: Any) -> list[Any]:
    """A cell's paragraphs, including those inside a content control."""
    from docx.text.paragraph import Paragraph

    found: list[Any] = []

    def walk(container: Any) -> None:
        for child in container.iterchildren():
            if child.tag == f"{_W_NS}p":
                found.append(Paragraph(child, cell))
            elif child.tag == f"{_W_NS}sdt":
                content = child.find(f"{_W_NS}sdtContent")
                if content is not None:
                    walk(content)

    walk(cell._tc)
    return found


def _cell_text(cell: Any) -> str:
    """Flatten a table cell to a single line, escaped for a Markdown table."""
    paragraphs = _cell_paragraphs(cell)
    text = " ".join("".join(run.text for run, _ in _inner_runs(p)) for p in paragraphs).strip()
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def _table_to_rich_paragraphs(table: Any) -> list[RichParagraph]:
    """Render a Word table as GFM Markdown-table paragraphs.

    Rich edit has no native table vocabulary, so tables were previously dropped
    entirely -- their content vanished on open. Representing them as a Markdown
    table preserves the content, keeps it readable, and makes it reachable by
    single-key table navigation (the ``T`` quick-nav), while ``scan_docx_features``
    still flags the format change honestly.
    """
    rows: list[list[str]] = []
    for row in table.rows:
        rows.append([_cell_text(cell) for cell in row.cells])
    if not rows:
        return []
    columns = max(len(row) for row in rows)

    def _md_row(cells: list[str]) -> str:
        padded = cells + [""] * (columns - len(cells))
        return "| " + " | ".join(padded) + " |"

    lines = [_md_row(rows[0]), "| " + " | ".join(["---"] * columns) + " |"]
    lines.extend(_md_row(row) for row in rows[1:])
    return [RichParagraph(spans=[InlineSpan(text=line)]) for line in lines]


def _paragraph_spans(paragraph: Any) -> list[InlineSpan]:
    """Runs of a paragraph in reading order, carrying hyperlink hrefs.

    Walks ``iter_inner_content`` (Runs and Hyperlinks in document order) so a
    hyperlink's runs recover their target URL onto the span -- ``paragraph.runs``
    alone omits runs nested inside ``<w:hyperlink>``, which is why link hrefs
    were previously lost on a docx read.
    """
    return [_span_from_run(run, href=href) for run, href in _inner_runs(paragraph) if run.text]


#: Inline wrappers whose runs are the paragraph's own words: a tracked
#: insertion, an inline content control and its content, a smart tag, a simple
#: field. ``iter_inner_content`` yields only top-level runs and hyperlinks, so
#: these used to vanish (#2855). A tracked deletion (``w:del``) stays out.
_RUN_WRAPPERS = frozenset(
    f"{{http://schemas.openxmlformats.org/wordprocessingml/2006/main}}{name}"
    for name in ("ins", "sdt", "sdtContent", "smartTag", "fldSimple")
)


def _inner_runs(paragraph: Any) -> list[tuple[Any, str | None]]:
    """``(Run, href)`` for every run the paragraph shows, in reading order."""
    from docx.text.hyperlink import Hyperlink
    from docx.text.run import Run

    found: list[tuple[Any, str | None]] = []

    def walk(node: Any, href: str | None) -> None:
        for child in node.iterchildren():
            if child.tag == f"{_W_NS}r":
                found.append((Run(child, paragraph), href))
            elif child.tag == f"{_W_NS}hyperlink":
                walk(child, Hyperlink(child, paragraph).address or None)
            elif child.tag in _RUN_WRAPPERS:
                walk(child, href)

    walk(paragraph._p, None)
    return found


def _paragraph_to_rich(paragraph: Any) -> RichParagraph:
    style, level, named_style = _paragraph_shape(getattr(paragraph.style, "name", ""))
    alignment = paragraph.alignment
    align = _ALIGNMENTS.get(getattr(alignment, "name", str(alignment))) if alignment else None
    spans = _paragraph_spans(paragraph)
    if not spans and paragraph.text:
        spans = [InlineSpan(text=str(paragraph.text))]
    return RichParagraph(
        spans=spans, style=style, level=level, align=align, named_style=named_style
    )


_W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _is_page_break(element: Any) -> bool:
    return bool(element.tag == f"{_W_NS}br" and element.get(f"{_W_NS}type") == "page")


def _has_page_break_before(paragraph: Any) -> bool:
    """``w:pageBreakBefore`` on the paragraph itself (not inherited from a style)."""
    p_pr = paragraph._p.pPr
    if p_pr is None:
        return False
    flag = p_pr.find(f"{_W_NS}pageBreakBefore")
    if flag is None:
        return False
    return flag.get(f"{_W_NS}val") not in ("0", "false", "off")


def _split_at_page_breaks(paragraph: Any) -> list[RichParagraph]:
    """One Word paragraph as rich paragraphs, a hard page break between pieces.

    Word stores Ctrl+Enter as ``<w:br w:type="page"/>`` inside a run, and
    python-docx gives that run no text at all -- so every page break used to
    open as an empty line and the next save erased it. A break splits the
    paragraph; an empty piece on either side of it is dropped, because a break
    standing alone (which is what Word and our own writer make) is not a blank
    paragraph plus a break.
    """

    shape = _paragraph_to_rich(paragraph)
    pieces: list[list[InlineSpan]] = [[]]

    def add_run(run: Any, href: str | None) -> None:
        template = _span_from_run(run, href=href)
        text: list[str] = []

        def flush() -> None:
            if text:
                template_text = "".join(text)
                pieces[-1].append(replace(template, text=template_text))
                text.clear()

        for child in run._r.iterchildren():
            if _is_page_break(child):
                flush()
                pieces.append([])
            elif child.tag == f"{_W_NS}t":
                text.append(child.text or "")
            elif child.tag == f"{_W_NS}tab":
                text.append("\t")
            elif child.tag in (f"{_W_NS}br", f"{_W_NS}cr"):
                text.append("\n")
        flush()

    for run, href in _inner_runs(paragraph):
        add_run(run, href)

    out: list[RichParagraph] = []
    for index, spans in enumerate(pieces):
        if index:
            out.append(RichParagraph(style="pagebreak"))
        if spans or len(pieces) == 1:
            out.append(replace(shape, spans=spans))
    return out


def _paragraph_parts(paragraph: Any) -> list[RichParagraph]:
    """A Word paragraph as rich paragraphs, page breaks made explicit."""
    before = [RichParagraph(style="pagebreak")] if _has_page_break_before(paragraph) else []
    if not any(_is_page_break(el) for el in paragraph._p.iter(f"{_W_NS}br")):
        return [*before, _paragraph_to_rich(paragraph)]
    return [*before, *_split_at_page_breaks(paragraph)]


def read_docx_rich(path: Path) -> RichDocument:
    """Read ``path`` into a :class:`RichDocument` (the writer's vocabulary only).

    Raises ``ModuleNotFoundError`` when python-docx is absent (gate on
    :func:`python_docx_available` first) and ``OSError``/``ValueError`` for an
    unreadable file, matching the io-layer contract.

    Tables are rendered inline as Markdown-table paragraphs so their content is
    preserved and navigable (they were previously dropped entirely).
    """
    import docx
    from docx.table import Table

    from quill.core.safe_archive import check_zip_file_safety

    # python-docx has no decompression-bomb guard of its own (#4699 D123).
    check_zip_file_safety(path)
    source = docx.Document(str(path))
    rich = RichDocument()
    # Word's List Number style auto-numbers; the per-item number is not stored,
    # so assign 1, 2, 3... to each run of consecutive numbered paragraphs (the
    # count resets on any non-numbered paragraph) so the ordered list survives.
    numbered_counter = 0
    for block in _iter_body_blocks(source):
        if isinstance(block, Table):
            rich.paragraphs.extend(_table_to_rich_paragraphs(block))
            numbered_counter = 0
            continue
        for para in _paragraph_parts(block):
            if para.style == "numbered":
                numbered_counter += 1
                para.list_number = numbered_counter
            elif para.style != "pagebreak":
                numbered_counter = 0
            rich.paragraphs.append(para)
    return rich


def _has_text(part: Any, *, follow_links: bool = False) -> bool:
    """True when a header/footer part holds any text.

    An ordinary header that is linked to the previous section repeats one
    already checked, so it is skipped. A first-page or even-page header is
    checked with *follow_links*: a section can switch on its title page while
    inheriting the first-page header an earlier section defined but never
    showed, and python-docx resolves a linked part to that inherited
    definition (in memory only; the scan never saves).
    """
    if part is None:
        return False
    if part.is_linked_to_previous and not follow_links:
        return False
    return any(p.text.strip() for p in part.paragraphs)


def scan_docx_features(path: Path) -> list[str]:
    """Inventory the out-of-vocabulary features a rich edit would drop on save.

    The honest-fidelity gate for docx rich mode (the docx mirror of
    ``scan_rtf_features``): tables, images, comments, tracked changes,
    headers/footers, footnotes/endnotes, and extra sections are named up
    front so the user chooses — rich edit with these listed losses, the
    classic read-extract, or editing a copy. Best-effort and read-only: an
    unreadable package returns an empty list (the open path will surface the
    real error).
    """
    findings: list[str] = []
    try:
        import docx

        from quill.core.safe_archive import check_zip_file_safety

        check_zip_file_safety(path)  # a bomb is refused here, not expanded (#4699 D123)
        source = docx.Document(str(path))
    except Exception:  # noqa: BLE001 - the scan must never block the open path
        return findings
    try:
        if source.tables:
            findings.append(f"tables ({len(source.tables)})")
        if source.inline_shapes:
            findings.append(f"images ({len(source.inline_shapes)})")
        if len(source.sections) > 1:
            findings.append(f"multiple sections ({len(source.sections)})")
        # Word shows a section's first-page header/footer only when the
        # section sets w:titlePg, and its even-page ones only when settings.xml
        # sets w:evenAndOddHeaders. Content in either is dropped by the rich
        # bridge just like an ordinary header, so it must be flagged too
        # (issue #1756).
        try:
            even_pages = bool(source.settings.odd_and_even_pages_header_footer)
        except Exception:  # noqa: BLE001 - a missing settings part means "off"
            even_pages = False
        for kind, attr in (("headers", "header"), ("footers", "footer")):
            for section in source.sections:
                alternates = []
                if section.different_first_page_header_footer:
                    alternates.append(getattr(section, f"first_page_{attr}"))
                if even_pages:
                    alternates.append(getattr(section, f"even_page_{attr}"))
                if _has_text(getattr(section, attr)) or any(
                    _has_text(part, follow_links=True) for part in alternates
                ):
                    findings.append(kind)
                    break
        body_xml = source.element.body.xml
        if "<w:ins " in body_xml or "<w:del " in body_xml:
            findings.append("tracked changes")
        if "<w:sdt>" in body_xml or "<w:sdt " in body_xml:
            # The words are kept; the control around them is not written back.
            findings.append("content controls")
        if "<w:commentReference" in body_xml:
            findings.append("comments")
        if "<w:footnoteReference" in body_xml:
            findings.append("footnotes")
        if "<w:endnoteReference" in body_xml:
            findings.append("endnotes")
    except Exception:  # noqa: BLE001 - partial inventory beats a blocked open
        pass
    return findings
