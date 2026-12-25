"""Where QUILL Lite puts plain text on a printed page, and what Preview counts.

Three faults, one place (``quill/apps/lite_printing.py``):

* Page Setup's margins were stored, saved and read out by Print Preview, and
  the page was drawn fifty device units in whatever they said (#3173).
* A rich document's preview said "1 page" however long it was, because the
  control lays it out and the preview counted the text path's pages (#4714
  row 11).
* A word wider than the page ran off the right edge (#4714 row 12).

The shipped methods run here on a stand-in printout and a DC that records what
is drawn: a real printer DC is not something a test may assume.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from quill.apps import lite_printing  # noqa: E402
from quill.apps.lite_printing import _LitePrintout, _pages_at  # noqa: E402

_MM = 1440 / 25.4  # twips in a millimetre, as Page Setup's margins are handed over


class _DC:
    """A 300 dpi sheet, 2400 x 3000 units; every character 20 wide, 48 tall."""

    def __init__(self, *, ppi: int = 300, size=(2400, 3000), paper=None) -> None:
        self._ppi = ppi
        self._size = size
        self._paper = paper
        self.drawn: list[tuple[str, int, int]] = []

    def SetFont(self, _font) -> None:  # noqa: N802
        pass

    def GetSize(self):  # noqa: N802
        return self._size

    def GetPPI(self):  # noqa: N802
        return (self._ppi, self._ppi)

    def GetPaperRect(self):  # noqa: N802
        x, y, width, height = self._paper or (0, 0, 0, 0)
        return SimpleNamespace(x=x, y=y, width=width, height=height)

    def GetTextExtent(self, text: str):  # noqa: N802
        return (len(text) * 20, 48)

    def DrawText(self, text: str, x: int, y: int) -> None:  # noqa: N802
        self.drawn.append((text, x, y))


class _Printout:
    """The shipped printout's own methods, without a wx.Printout under them."""

    OnPreparePrinting = _LitePrintout.OnPreparePrinting
    measure = _LitePrintout.measure
    OnPrintPage = _LitePrintout.OnPrintPage
    HasPage = _LitePrintout.HasPage
    _page_total = _LitePrintout._page_total
    _text_layout = _LitePrintout._text_layout
    _paper_rect = _LitePrintout._paper_rect
    preview_pages = _LitePrintout.preview_pages

    def __init__(self, dc, lines, margins_mm, *, rich_hwnd: int = 0) -> None:
        self._dc = dc
        self._title = "notes.txt"
        self._lines = lines
        self._font = None
        self._pages = [lines]
        self._rich_hwnd = rich_hwnd
        self._rich_page_starts: list[int] = []
        self._margins_twips = tuple(int(mm * _MM) for mm in margins_mm)

    def GetDC(self):  # noqa: N802
        return self._dc


def _mm(dc: _DC, millimetres: float) -> int:
    return round(millimetres * dc.GetPPI()[0] / 25.4)


def test_plain_text_is_drawn_inside_page_setups_margins() -> None:
    dc = _DC()
    printout = _Printout(dc, ["first line", "second"], (30, 20, 10, 15))
    printout.OnPreparePrinting()
    assert printout.OnPrintPage(1)

    text, x, y = dc.drawn[0]
    assert (text, x, y) == ("first line", _mm(dc, 30), _mm(dc, 20))
    assert x != 50 and y != 50  # the fixed fifty units it used to be


def test_the_same_margin_is_the_same_distance_at_any_resolution() -> None:
    for ppi in (300, 600):
        dc = _DC(ppi=ppi, size=(8 * ppi, 10 * ppi))
        printout = _Printout(dc, ["line"], (25.4, 25.4, 25.4, 25.4))
        printout.OnPreparePrinting()
        printout.OnPrintPage(1)
        assert dc.drawn[0][1:] == (ppi, ppi)  # one inch in, one inch down


def test_margins_are_measured_from_the_edge_of_the_paper() -> None:
    """The DC starts where the printer can reach, a little inside the sheet."""
    dc = _DC(paper=(-60, -40, 2520, 3080))
    printout = _Printout(dc, ["line"], (30, 20, 10, 15))
    printout.OnPreparePrinting()
    printout.OnPrintPage(1)
    assert dc.drawn[0][1:] == (_mm(dc, 30) - 60, _mm(dc, 20) - 40)


def test_wider_margins_put_fewer_lines_on_a_page_and_narrower_rows() -> None:
    lines = [("word " * 60).strip()] * 40
    narrow = _Printout(_DC(), list(lines), (10, 10, 10, 10))
    wide = _Printout(_DC(), list(lines), (60, 60, 60, 60))
    narrow.OnPreparePrinting()
    wide.OnPreparePrinting()

    assert len(wide._pages) > len(narrow._pages)
    assert max(len(row) for page in wide._pages for row in page) < max(
        len(row) for page in narrow._pages for row in page
    )


def test_every_row_and_the_page_number_stay_inside_the_margins() -> None:
    dc = _DC()
    printout = _Printout(dc, [f"line {n}" for n in range(200)], (30, 20, 10, 15))
    printout.OnPreparePrinting()
    assert len(printout._pages) > 1
    for page in range(1, len(printout._pages) + 1):
        dc.drawn.clear()
        assert printout.OnPrintPage(page)
        bottom = 3000 - _mm(dc, 15)
        right = 2400 - _mm(dc, 10)
        for text, x, y in dc.drawn:
            assert x >= _mm(dc, 30) and x + len(text) * 20 <= right
            assert y >= _mm(dc, 20) and y + 48 <= bottom
        assert dc.drawn[-1][0] == f"notes.txt    Page {page} of {len(printout._pages)}"


def test_a_word_wider_than_the_page_is_cut_to_fit_and_loses_nothing() -> None:
    dc = _DC()
    word = "x" * 500  # 10,000 units on a page with about 2,000 to give
    printout = _Printout(dc, ["before", word, "after"], (15, 15, 15, 15))
    printout.OnPreparePrinting()

    width = 2400 - 2 * _mm(dc, 15)
    rows = [row for page in printout._pages for row in page]
    assert all(len(row) * 20 <= width for row in rows)
    assert "".join(rows) == f"before{word}after"
    assert len(rows) > 3


def test_a_rich_preview_counts_the_pages_the_control_laid_out(monkeypatch) -> None:
    """Three pages from the control is three pages in the preview, not one."""
    monkeypatch.setattr(lite_printing, "format_range_available", lambda hwnd: bool(hwnd))
    monkeypatch.setattr(
        lite_printing, "print_rich_document", lambda _h, _dc, *, margins_twips, draw: [0, 12, 28]
    )
    text = "Chapter one\nmore text here\n\nChapter two\nand the end"
    printout = _Printout(_DC(), text.splitlines(), (15, 15, 15, 15), rich_hwnd=7)
    printout.OnPreparePrinting()

    pages = printout.preview_pages(text)
    assert len(pages) == 3 == printout._page_total()
    assert pages[0] == ["Chapter one"]
    assert pages[2][0] == "Chapter two"


def test_rich_pages_are_cut_in_the_controls_units_so_emoji_do_not_shift_them() -> None:
    text = "\U0001f600 one\ntwo\nthree"  # the emoji is two of the control's units
    start_of_two = len("\U0001f600 one\n".encode("utf-16-le")) // 2
    assert _pages_at(text, [0, start_of_two]) == [["\U0001f600 one"], ["two", "three"]]


def test_a_plain_preview_still_reports_the_text_paths_pages() -> None:
    printout = _Printout(_DC(), [f"line {n}" for n in range(200)], (15, 15, 15, 15))
    printout.OnPreparePrinting()
    assert printout.preview_pages("ignored") == printout._pages
    assert len(printout._pages) > 1


def test_print_preview_measures_without_a_print_job(wx_session_app, monkeypatch) -> None:
    """Preview has a printer DC and no job. ``wx.Printout`` has no ``SetDC`` in
    wxPython, so handing it one raised and every preview said "No printer"."""
    from quill.apps.lite_printing import DocumentPrintMixin

    dc = _DC()
    dc.IsOk = lambda: True
    monkeypatch.setattr(lite_printing.wx, "PrinterDC", lambda _data: dc)
    text = "\n".join(f"line {n}" for n in range(200))
    window = SimpleNamespace(
        document_name=lambda: "notes.txt",
        _printable_lines=lambda: text.splitlines(),
        _print_font=lambda: wx.Font(wx.FontInfo(11)),
        _print_rich_hwnd=lambda: 0,
        _print_margins_twips=lambda: (850, 850, 850, 850),
        _shared_print_settings=lambda: SimpleNamespace(print_data=None),
        control=SimpleNamespace(GetValue=lambda: text),
    )
    pages = DocumentPrintMixin._preview_pages(window)
    assert pages is not None and len(pages) > 1
    assert sum(len(page) for page in pages) == 200


def test_print_preview_says_no_printer_only_when_the_dc_is_not_ok(
    wx_session_app, monkeypatch
) -> None:
    from quill.apps.lite_printing import DocumentPrintMixin

    dc = _DC()
    dc.IsOk = lambda: False
    monkeypatch.setattr(lite_printing.wx, "PrinterDC", lambda _data: dc)
    window = SimpleNamespace(
        document_name=lambda: "notes.txt",
        _printable_lines=lambda: ["one"],
        _print_font=lambda: wx.Font(wx.FontInfo(11)),
        _print_rich_hwnd=lambda: 0,
        _print_margins_twips=lambda: (850, 850, 850, 850),
        _shared_print_settings=lambda: SimpleNamespace(print_data=None),
        control=SimpleNamespace(GetValue=lambda: "one"),
    )
    assert DocumentPrintMixin._preview_pages(window) is None
