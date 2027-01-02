"""Publish corrected page text atomically, in document order, to a new UTF-8 file."""

import os
import re
import textwrap
import zipfile
from collections.abc import Callable, Sequence
from html import escape
from pathlib import Path
from tempfile import NamedTemporaryFile

from quill.io.picture_clean_copy import publish_new_file
from quill.io.scanning.document import ScanPage
from quill.io.scanning.table_layout import TableGrid

_EXPORT_NOTE = (
    "This export contains corrected text and any tables reviewed in Scan. It preserves selected "
    "page order and blank pages; Scan does not guess headings or other tables."
)
_MARKDOWN_PUNCTUATION = re.compile(r"([!\"#$%&'()*+,\-./:;<=>?@\[\\\]^_`{|}~])")


def write_document_text(target: Path, texts: tuple[str, ...], *, overwrite: bool = False) -> None:
    """Write *texts* to *target*; *overwrite* replaces a file the person agreed to replace."""
    if not texts or target.suffix.casefold() != ".txt":
        raise ValueError("Choose pages and a file name ending in .txt.")
    if target.exists() and not overwrite:
        raise FileExistsError("Choose a new filename. That file already exists.")
    with NamedTemporaryFile(dir=target.parent, delete=False) as stream:
        staged = Path(stream.name)
    try:
        with staged.open("w", encoding="utf-8", newline="") as output:
            for index, text in enumerate(texts):
                if index:
                    output.write("\n\f\n")
                output.write(text)
        if overwrite:
            os.replace(staged, target)
        else:
            publish_new_file(staged, target)
    finally:
        staged.unlink(missing_ok=True)


def render_document_markdown(
    texts: tuple[str, ...],
    page_numbers: tuple[int, ...],
    *,
    tables: tuple[dict | None, ...] = (),
) -> str:
    """Render corrected text as ordinary Markdown text without inferred structure."""
    _validate_pages(texts, page_numbers)
    pages = []
    reviewed = _table_grid_values(tables, len(texts))
    for number, text, grid in zip(page_numbers, texts, reviewed, strict=True):
        raw_lines = re.split(r"\r\n|\r|\n", text) if text else []
        lines = [_escape_markdown_line(line) for line in raw_lines]
        content = "\n".join(f"{line}  " for line in lines)
        table = ""
        if grid is not None:
            rows = [
                [grid.cell(row, column) for column in range(grid.columns)]
                for row in range(grid.rows)
            ]
            if rows:
                table = (
                    "| "
                    + " | ".join(cell.replace("|", "\\|") for cell in rows[0])
                    + " |\n|"
                    + "---|" * grid.columns
                    + "\n"
                    + "\n".join(
                        "| " + " | ".join(cell.replace("|", "\\|") for cell in row) + " |"
                        for row in rows[1:]
                    )
                    + "\n\n"
                )
        pages.append(f"Page {number}\n\n{table}{content}")
    return _EXPORT_NOTE + "\n\n" + "\n\n".join(pages) + "\n"


def render_document_html(
    texts: tuple[str, ...],
    page_numbers: tuple[int, ...],
    *,
    tables: tuple[dict | None, ...] = (),
) -> str:
    """Render corrected text as a self-contained, no-network accessible HTML document."""
    _validate_pages(texts, page_numbers)
    pages = []
    reviewed = _table_grid_values(tables, len(texts))
    for number, text, grid in zip(page_numbers, texts, reviewed, strict=True):
        label = f"Page {number}"
        table_markup = ""
        if grid is not None:
            table_rows = []
            for row in range(grid.rows):
                tag = "th" if row < grid.header_rows else "td"
                cells = "".join(
                    _html_cell(grid, row, column, tag) for column in range(grid.columns)
                )
                table_rows.append(f"<tr>{cells}</tr>")
            table_markup = (
                f'<table aria-label="Reviewed table on page {number}">'
                + "".join(table_rows)
                + "</table>"
            )
        pages.append(
            f'<section class="page" aria-label="{label}">\n'
            f'  <p class="page-label">{label}</p>\n'
            f"  {table_markup}\n"
            f'  <pre class="page-text">{escape(text, quote=False)}</pre>\n'
            "</section>"
        )
    content = "\n".join(pages)
    note = escape(_EXPORT_NOTE)
    return (
        "<!doctype html>\n"
        "<html>\n<head>\n"
        '  <meta charset="utf-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "  <title>Scan text export</title>\n"
        "  <style>\n"
        "    body { max-width: 70ch; margin: 2rem auto; padding: 0 1rem; "
        "font-family: system-ui, sans-serif; line-height: 1.5; }\n"
        "    .page + .page { margin-top: 1.5rem; padding-top: 1rem; "
        "border-top: 1px solid currentColor; }\n"
        "    .page-label { font-weight: 600; }\n"
        "    .page-text { margin: 0; font: inherit; white-space: pre-wrap; "
        "overflow-wrap: anywhere; }\n"
        "  </style>\n"
        "</head>\n<body>\n"
        "<main>\n"
        f"  <p>{note}</p>\n"
        f"{content}\n"
        "</main>\n</body>\n</html>\n"
    )


def write_document_export(
    target: Path,
    texts: tuple[str, ...],
    page_numbers: tuple[int, ...],
    *,
    overwrite: bool = False,
    tables: tuple[dict | None, ...] = (),
    brf_table: str = "en-ueb-g2.ctb",
    brf_cells: int = 40,
    brf_lines: int = 25,
) -> None:
    """Write corrected text as TXT, Markdown or HTML without partial output."""
    _validate_pages(texts, page_numbers)
    suffix = target.suffix.casefold()
    if suffix == ".txt":
        write_document_text(target, texts, overwrite=overwrite)
        return
    if suffix == ".docx":
        write_docx_export(target, texts, page_numbers, overwrite=overwrite, tables=tables)
        return
    if suffix == ".epub":
        write_epub_export(target, texts, page_numbers, overwrite=overwrite, tables=tables)
        return
    if suffix == ".brf":
        write_brf_export(
            target,
            texts,
            page_numbers,
            overwrite=overwrite,
            table=brf_table,
            cells=brf_cells,
            lines=brf_lines,
            tables=tables,
        )
        return
    if suffix == ".md":
        rendered = render_document_markdown(texts, page_numbers, tables=tables)
    elif suffix == ".html":
        rendered = render_document_html(texts, page_numbers, tables=tables)
    else:
        raise ValueError("Choose a .txt, .md, .html, .docx, .epub, or .brf filename.")
    if target.exists() and not overwrite:
        raise FileExistsError("Choose a new filename. That file already exists.")
    with NamedTemporaryFile(dir=target.parent, delete=False) as stream:
        staged = Path(stream.name)
    try:
        with staged.open("w", encoding="utf-8", newline="") as output:
            output.write(rendered)
        if overwrite:
            os.replace(staged, target)
        else:
            publish_new_file(staged, target)
    finally:
        staged.unlink(missing_ok=True)


def _validate_pages(texts: tuple[str, ...], page_numbers: tuple[int, ...]) -> None:
    if not texts or len(texts) != len(page_numbers):
        raise ValueError("Choose at least one page to export.")
    if any(not isinstance(text, str) for text in texts):
        raise ValueError("Page text must be text.")
    if any(
        not isinstance(number, int) or isinstance(number, bool) or number < 1
        for number in page_numbers
    ):
        raise ValueError("Page numbers must be positive whole numbers.")


def _table_grid_values(
    tables: tuple[dict | None, ...],
    count: int,
) -> tuple[TableGrid | None, ...]:
    if not tables:
        return (None,) * count
    if len(tables) != count:
        raise ValueError("Table review data must match the selected pages.")
    return tuple(TableGrid.from_json(value) if value is not None else None for value in tables)


def _html_cell(grid: TableGrid, row: int, column: int, tag: str) -> str:
    block = grid.block_at(row, column)
    if block is None or block.row != row + 1 or block.column != column + 1:
        return ""
    attrs = []
    if block.row_span > 1:
        attrs.append(f'rowspan="{block.row_span}"')
    if block.col_span > 1:
        attrs.append(f'colspan="{block.col_span}"')
    attributes = (" " + " ".join(attrs)) if attrs else ""
    return f"<{tag}{attributes}>{escape(block.text)}</{tag}>"


def linear_table_lines(grid: TableGrid) -> list[str]:
    """A reviewed table as print lines for braille: one row a line, cells by heading.

    A linear (listed) table, the braille layout for a table too wide for the
    line: an opening line with its size, then each body row on its own line with
    every cell named by its column heading ("Amount: $5"), or "Column N" when no
    header row was confirmed, and a closing line. A merged cell is given once, at
    the first position it covers, and an empty cell is said to be blank, so a
    reader never counts separators to learn which column a value is in.
    """
    headings = []
    for column in range(grid.columns):
        heading = " ".join(grid.cell(row, column).strip() for row in range(grid.header_rows))
        headings.append(heading.strip() or f"Column {column + 1}")
    body = range(grid.header_rows, grid.rows)
    lines = [
        f"Table, {len(body)} row{'s' if len(body) != 1 else ''} "
        f"by {grid.columns} column{'s' if grid.columns != 1 else ''}."
    ]
    for number, row in enumerate(body, start=1):
        entries = []
        for column in range(grid.columns):
            block = grid.block_at(row, column)
            if block is not None and (block.row != row + 1 or block.column != column + 1):
                continue  # covered by a merged cell already given
            value = block.text.strip() if block is not None else ""
            entries.append(f"{headings[column]}: {value or 'blank'}")
        lines.append(f"Row {number}. " + "; ".join(entries) + ".")
    lines.append("End of table.")
    return lines


def _escape_markdown_line(line: str) -> str:
    indent = len(line) - len(line.lstrip(" \t"))
    escaped_indent = "".join("&#32;" if char == " " else "&#9;" for char in line[:indent])
    escaped_line = _MARKDOWN_PUNCTUATION.sub(r"\\\1", line[indent:])
    return escaped_indent + escaped_line


def numbered_text(texts: tuple[str, ...], *, first: int = 1) -> str:
    """*texts* as one plain document: a "Page N" line before each page's text.

    For text read somewhere other than a text editor (a web page, an email),
    where Save all text's form feed between pages shows as nothing at all:
    each page starts with its own "Page N" line and pages are separated by a
    blank line, so a reader can find a page by its number.
    """
    parts = [f"Page {number}\n\n{text.strip()}" for number, text in enumerate(texts, start=first)]
    return "\n\n".join(parts) + "\n" if parts else ""


def export_page_images(
    folder: Path,
    pages: Sequence[ScanPage],
    *,
    kind: str = "png",
    prefix: str = "scan-page",
    original: bool = False,
    overwrite: bool = False,
) -> tuple[Path, ...]:
    """Export selected page images without changing or exposing hidden source paths."""
    from PIL import Image

    from quill.io.scanning.working_page import working_image

    if kind not in ("png", "jpeg"):
        raise ValueError("Page images must be PNG or JPEG.")
    selected = list(pages)
    if not selected:
        raise ValueError("Choose at least one page to export.")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    extension = ".png" if kind == "png" else ".jpg"
    destinations = [
        folder / f"{prefix}-{index:03d}{extension}" for index in range(1, len(selected) + 1)
    ]
    if not overwrite and any(destination.exists() for destination in destinations):
        raise FileExistsError("One or more page-image names already exist in that folder.")
    staged: list[tuple[Path, Path]] = []
    complete: list[Path] = []
    try:
        for page, destination in zip(selected, destinations, strict=True):
            source = page.image if original else page.working_source
            with NamedTemporaryFile(
                dir=folder,
                suffix=extension,
                delete=False,
            ) as stream:
                temporary = Path(stream.name)
            with working_image(source, 0 if original else page.turns) as current:
                with Image.open(current) as image:
                    converted = image.convert("RGB") if kind == "jpeg" else image
                    converted.save(temporary, format="PNG" if kind == "png" else "JPEG", quality=95)
            staged.append((temporary, destination))
        for temporary, destination in staged:
            if overwrite and destination.exists():
                destination.unlink()
            temporary.replace(destination)
            complete.append(destination)
        return tuple(complete)
    except (OSError, ValueError, RuntimeError):
        for temporary, _destination in staged:
            temporary.unlink(missing_ok=True)
        for destination in complete:
            destination.unlink(missing_ok=True)
        raise


def write_docx_export(
    target: Path,
    texts: tuple[str, ...],
    page_numbers: tuple[int, ...],
    *,
    overwrite: bool = False,
    tables: tuple[dict | None, ...] = (),
) -> None:
    _validate_pages(texts, page_numbers)
    try:
        import docx
    except ImportError as error:
        raise ValueError(
            "DOCX export needs python-docx. Install the optional Python package."
        ) from error
    if target.exists() and not overwrite:
        raise FileExistsError("Choose a new filename. That file already exists.")
    document = docx.Document()
    document.core_properties.title = "QUILL Scan document"
    reviewed = _table_grid_values(tables, len(texts))
    for number, text, grid in zip(page_numbers, texts, reviewed, strict=True):
        document.add_heading(f"Page {number}", level=1)
        if grid is not None:
            table = document.add_table(rows=grid.rows, cols=grid.columns)
            table.style = "Table Grid"
            for block in grid.blocks:
                cell_target = table.cell(block.row - 1, block.column - 1)
                if block.row_span > 1 or block.col_span > 1:
                    cell_target = cell_target.merge(
                        table.cell(
                            block.row + block.row_span - 2,
                            block.column + block.col_span - 2,
                        )
                    )
                cell_target.text = block.text
            for column in range(grid.columns):
                runs = table.cell(0, column).paragraphs[0].runs
                if runs:
                    runs[0].bold = grid.header_rows > 0
        document.add_paragraph(text)
    with NamedTemporaryFile(dir=target.parent, suffix=".docx", delete=False) as stream:
        staged = Path(stream.name)
    try:
        document.save(str(staged))
        if overwrite:
            os.replace(staged, target)
        else:
            publish_new_file(staged, target)
    finally:
        staged.unlink(missing_ok=True)


def write_epub_export(
    target: Path,
    texts: tuple[str, ...],
    page_numbers: tuple[int, ...],
    *,
    overwrite: bool = False,
    tables: tuple[dict | None, ...] = (),
) -> None:
    _validate_pages(texts, page_numbers)
    if target.exists() and not overwrite:
        raise FileExistsError("Choose a new filename. That file already exists.")
    chapters = []
    reviewed = _table_grid_values(tables, len(texts))
    for number, text, grid in zip(page_numbers, texts, reviewed, strict=True):
        table_markup = ""
        if grid is not None:
            table_rows = []
            for row in range(grid.rows):
                tag = "th" if row < grid.header_rows else "td"
                table_rows.append(
                    "<tr>"
                    + "".join(_html_cell(grid, row, column, tag) for column in range(grid.columns))
                    + "</tr>"
                )
            table_markup = "<table>" + "".join(table_rows) + "</table>"
        chapter = (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="en">'
            "<head><title>Page " + str(number) + '</title><meta charset="utf-8"/></head>'
            "<body><h1>Page "
            + str(number)
            + "</h1>"
            + table_markup
            + "<p>"
            + escape(text).replace("\n", "</p><p>")
            + "</p></body></html>"
        )
        chapters.append((f"OEBPS/page-{number}.xhtml", chapter))
    manifest = (
        "".join(
            f'<item id="page-{number}" href="page-{number}.xhtml" '
            'media-type="application/xhtml+xml"/>\n'
            for number in page_numbers
        )
        + '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>\n'
    )
    spine = "".join(f'<itemref idref="page-{number}"/>\n' for number in page_numbers)
    nav_items = "".join(
        f'<li><a href="page-{number}.xhtml">Page {number}</a></li>\n' for number in page_numbers
    )
    opf = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="uid" version="3.0">'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
        '<dc:identifier id="uid">urn:quill-scan-export</dc:identifier>'
        "<dc:title>QUILL Scan document</dc:title><dc:language>en</dc:language>"
        "</metadata><manifest>" + manifest + "</manifest><spine>" + spine + "</spine></package>"
    )
    nav = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
        '<head><title>Contents</title></head><body><nav epub:type="toc"><ol>'
        + nav_items
        + "</ol></nav></body></html>"
    )
    container = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">'
        '<rootfiles><rootfile full-path="OEBPS/content.opf" '
        'media-type="application/oebps-package+xml"/></rootfiles></container>'
    )
    with NamedTemporaryFile(dir=target.parent, suffix=".epub", delete=False) as stream:
        staged = Path(stream.name)
    try:
        with zipfile.ZipFile(staged, "w") as archive:
            archive.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
            archive.writestr("META-INF/container.xml", container)
            archive.writestr("OEBPS/content.opf", opf)
            archive.writestr("OEBPS/nav.xhtml", nav)
            for name, chapter in chapters:
                archive.writestr(name, chapter)
        if overwrite:
            os.replace(staged, target)
        else:
            publish_new_file(staged, target)
    finally:
        staged.unlink(missing_ok=True)


def write_brf_export(
    target: Path,
    texts: tuple[str, ...],
    page_numbers: tuple[int, ...],
    *,
    overwrite: bool = False,
    cells: int = 40,
    lines: int = 25,
    table: str = "en-ueb-g2.ctb",
    translate: Callable[[str], str] | None = None,
    tables: tuple[dict | None, ...] = (),
) -> None:
    """Write braille-ready BRF; a reviewed table comes first, in linear form.

    Like Markdown, a page's reviewed table goes before its text. A grid of cells
    cannot sit side by side in a 40-cell line, so each row becomes its own line
    that names every cell by its column heading (``linear_table_lines``).
    """
    _validate_pages(texts, page_numbers)
    if cells < 1 or lines < 1:
        raise ValueError("BRAILLE page geometry must be positive.")
    reviewed = _table_grid_values(tables, len(texts))
    if target.exists() and not overwrite:
        raise FileExistsError("Choose a new filename. That file already exists.")
    translator = translate
    if translator is None:
        try:
            from quill.core.braille_worker_client import forward_translate
        except ImportError as error:
            raise ValueError("BRF export needs the Liblouis translation worker.") from error

        def translate_braille(text: str) -> str:
            return forward_translate(text, table)

        translator = translate_braille
    output = []
    for number, text, grid in zip(page_numbers, texts, reviewed, strict=True):
        page_lines = list(
            textwrap.wrap(
                translator(f"Page {number}"),
                width=cells,
                replace_whitespace=False,
                drop_whitespace=True,
            )
            or [""]
        )
        if grid is not None:
            for line in linear_table_lines(grid):
                # A row that runs over continues two cells in, so every row starts
                # at the margin, where a reader's hand finds it.
                page_lines.extend(
                    textwrap.wrap(
                        translator(line),
                        width=cells,
                        subsequent_indent="  ",
                        replace_whitespace=False,
                        drop_whitespace=True,
                    )
                    or [""]
                )
        for line in text.splitlines() or [""]:
            braille = translator(line)
            page_lines.extend(
                textwrap.wrap(
                    braille,
                    width=cells,
                    replace_whitespace=False,
                    drop_whitespace=True,
                )
                or [""]
            )
        for start in range(0, len(page_lines), lines):
            for page_line in page_lines[start : start + lines]:
                output.append(page_line[:cells])
            output.append("\f")
    rendered = ("\r\n".join(output)).encode("ascii", "replace")
    with NamedTemporaryFile(dir=target.parent, suffix=".brf", delete=False) as stream:
        staged = Path(stream.name)
    try:
        staged.write_bytes(rendered)
        if overwrite:
            os.replace(staged, target)
        else:
            publish_new_file(staged, target)
    finally:
        staged.unlink(missing_ok=True)
