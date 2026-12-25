"""Print pagination and page-set selection (#891): the pure logic behind
Print Studio's accessible preview and odd/even/reverse/skip-first-page
options.

QUILL's print pipeline draws plain text to a DC (``main_frame.py``'s
``_TextPrintout``); this module answers, without touching wx at all, how
many pages that produces and which lines land on which page, plus how to
turn a page count and a chosen page-set option into the concrete list of
page numbers to actually print, in print order.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

__all__ = [
    "LEGACY_MARGIN_UNITS",
    "PageSetOption",
    "PrintPreview",
    "TextArea",
    "text_area",
    "wrap_line",
    "wrap_lines",
    "describe_preview",
    "margins_text",
    "paginate_lines",
    "paper_name",
    "select_pages",
]

#: wx.PaperSize ids for the common sizes worth naming; anything else (or the
#: unset id 0 / PAPER_NONE) reports generically rather than guessing.
_PAPER_NAMES: dict[int, str] = {
    1: "Letter",
    2: "Legal",
    3: "A4",
    8: "Tabloid",
    12: "A3",
    14: "A5",
}


def paper_name(paper_id: int) -> str:
    """A human paper-size name for a ``wx.PaperSize`` id, or a safe fallback."""
    return _PAPER_NAMES.get(paper_id, "the selected paper size")


def margins_text(top_left_mm: tuple[int, int], bottom_right_mm: tuple[int, int]) -> str:
    """A human margins description from ``PageSetupDialogData``'s millimetre points."""
    if top_left_mm == (0, 0) and bottom_right_mm == (0, 0):
        return "default margins"
    left, top = top_left_mm
    right, bottom = bottom_right_mm
    if left == top == right == bottom:
        return f"{left}mm margins"
    return f"margins {left}/{top}/{right}/{bottom}mm (left/top/right/bottom)"


class PageSetOption:
    ALL = "all"
    ODD = "odd"
    EVEN = "even"


@dataclass(frozen=True, slots=True)
class PrintPreview:
    page_count: int
    paper_name: str
    margins_text: str


#: The margin both editors drew plain text at before Page Setup's margins were
#: honoured: fifty pixels a side, as a screen counts them (96 to the inch, so
#: about 13 mm). Still the answer when Page Setup holds no margins at all
#: ("default margins"), scaled to the printer so it is the same distance there.
LEGACY_MARGIN_UNITS = 50
_SCREEN_PPI = 96


@dataclass(frozen=True, slots=True)
class TextArea:
    """Where text may go on one printed page, in the printer's own units."""

    left: int
    top: int
    width: int
    height: int

    @property
    def right(self) -> int:
        return self.left + self.width

    @property
    def bottom(self) -> int:
        return self.top + self.height


def text_area(
    page_size: tuple[int, int],
    margins_mm: tuple[float, float, float, float],
    ppi: tuple[int, int],
    *,
    paper_rect: tuple[int, int, int, int] | None = None,
) -> TextArea:
    """The rectangle inside Page Setup's margins, for a plain-text printout.

    *margins_mm* is left, top, right, bottom, as Page Setup stores them: each a
    distance from the **edge of the paper**. *page_size* is the size of the
    printer's drawing surface and *ppi* its resolution, both from the DC, so a
    30 mm margin is 30 mm at 300 dots an inch and at 600 -- a constant number
    of device units is neither. *paper_rect* is the whole sheet in the same
    coordinates (x, y, width, height); a printer cannot reach the very edge, so
    its origin is usually a little negative. Without it the drawing surface is
    taken to be the sheet.

    Margins of all zero mean none were ever set, and give the
    :data:`LEGACY_MARGIN_UNITS` both editors used before, at this printer's
    resolution and from the edge of what it can reach. The area is never
    smaller than one unit each way, so margins wider than the paper produce a
    narrow column rather than an error in the middle of a print job.
    """
    page_width, page_height = (max(1, int(page_size[0])), max(1, int(page_size[1])))
    ppi_x, ppi_y = (max(1, int(ppi[0])), max(1, int(ppi[1])))
    if not any(margins_mm):
        left = round(LEGACY_MARGIN_UNITS * ppi_x / _SCREEN_PPI)
        top = round(LEGACY_MARGIN_UNITS * ppi_y / _SCREEN_PPI)
        right = page_width - left
        bottom = page_height - top
    else:
        paper_x, paper_y, paper_width, paper_height = (
            paper_rect
            if paper_rect is not None and paper_rect[2] > 0 and paper_rect[3] > 0
            else (0, 0, page_width, page_height)
        )
        left_mm, top_mm, right_mm, bottom_mm = (max(0.0, float(mm)) for mm in margins_mm)
        left = paper_x + round(left_mm * ppi_x / 25.4)
        top = paper_y + round(top_mm * ppi_y / 25.4)
        right = paper_x + paper_width - round(right_mm * ppi_x / 25.4)
        bottom = paper_y + paper_height - round(bottom_mm * ppi_y / 25.4)
    # Never outside what the printer can reach, and never inside out.
    left = max(0, min(left, page_width - 1))
    top = max(0, min(top, page_height - 1))
    right = max(left + 1, min(right, page_width))
    bottom = max(top + 1, min(bottom, page_height))
    return TextArea(left=left, top=top, width=right - left, height=bottom - top)


def wrap_line(line: str, max_width: int, measure: Callable[[str], int]) -> list[str]:
    """Break *line* into rows no wider than *max_width*, as *measure* sees them.

    A DC's ``DrawText`` never wraps, so a paragraph held as one long line is
    cut off at the page edge unless it is broken first. Breaks fall at spaces;
    a single word wider than the page is split by characters. Leading
    indentation stays on the first row. A blank line stays one blank row.
    """
    if not line.strip() or max_width < 1 or measure(line) <= max_width:
        return [line]
    rows: list[str] = []
    indent = line[: len(line) - len(line.lstrip(" \t"))]
    current = indent
    for word in line.strip(" \t").split(" "):
        candidate = f"{current} {word}" if current.strip() else f"{current}{word}"
        if measure(candidate) <= max_width:
            current = candidate
            continue
        if current.strip():
            rows.append(current)
            current = ""
        # The word starts a row of its own; split it by characters if it is still too wide.
        while word and measure(word) > max_width:
            cut = 1
            while cut < len(word) and measure(word[: cut + 1]) <= max_width:
                cut += 1
            rows.append(word[:cut])
            word = word[cut:]
        current = word
    if current.strip() or not rows:
        rows.append(current)
    return rows


def wrap_lines(lines: list[str], max_width: int, measure: Callable[[str], int]) -> list[str]:
    """:func:`wrap_line` over every line, flattened."""
    wrapped: list[str] = []
    for line in lines:
        wrapped.extend(wrap_line(line, max_width, measure))
    return wrapped


def paginate_lines(lines: list[str], lines_per_page: int) -> list[list[str]]:
    """Split *lines* into pages of at most *lines_per_page* lines each.

    An empty document is still one page (a blank sheet prints, matching
    what every other editor does with an empty file).
    """
    if lines_per_page < 1:
        raise ValueError(f"lines_per_page must be at least 1, got {lines_per_page!r}")
    if not lines:
        return [[]]
    return [lines[i : i + lines_per_page] for i in range(0, len(lines), lines_per_page)]


def select_pages(
    page_count: int,
    *,
    page_set: str = PageSetOption.ALL,
    reverse: bool = False,
    skip_first_page: bool = False,
) -> list[int]:
    """Return the 1-based page numbers to print, in the order to print them.

    *skip_first_page* is for letterhead paper already loaded for page 1 --
    it drops page 1 from the set before odd/even filtering or reversing,
    so "odd pages, skip first" means "3, 5, 7...", not "1, 3, 5...".
    """
    pages = list(range(1, page_count + 1))
    if skip_first_page and pages:
        pages = pages[1:]
    if page_set == PageSetOption.ODD:
        pages = [p for p in pages if p % 2 == 1]
    elif page_set == PageSetOption.EVEN:
        pages = [p for p in pages if p % 2 == 0]
    if reverse:
        pages = list(reversed(pages))
    return pages


def describe_preview(preview: PrintPreview) -> str:
    """The spoken/textual accessible print preview: "N pages, Letter, 1-inch margins"."""
    noun = "page" if preview.page_count == 1 else "pages"
    return f"{preview.page_count} {noun}, {preview.paper_name}, {preview.margins_text}"


#: How a heading is marked when it has to be printed as text. Ugly on purpose:
#: it is meant to be read as a marker rather than mistaken for the words.
HEADING_PRINT_MARKER = "[H{level}] "


def mark_headings_for_print(lines: list[str], levels: dict[int, int]) -> list[str]:
    """Write each heading's level in front of it, for a text-only printout.

    A heading printed at body weight and body size is indistinguishable from
    body text on paper, and that is the one piece of structure the document had.
    QUILL Lite has marked them since it shipped; QUILL printed ``GetValue()`` and
    nothing else, so the **small** product was ahead on paper (bad.md PR1).

    This is the honest stopgap and says so. The real answer is the control's own
    renderer (:mod:`quill.ui.richedit_printing`, ``EM_FORMATRANGE``), which
    prints the formatting rather than describing it; a printout that cannot
    reach it should still not silently lose the structure.

    *levels* maps a 0-based line index to a heading level.
    """
    if not levels:
        return list(lines)
    return [
        HEADING_PRINT_MARKER.format(level=levels[index]) + line if index in levels else line
        for index, line in enumerate(lines)
    ]
