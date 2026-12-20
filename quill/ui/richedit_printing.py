"""Printing a rich document as it looks: ``EM_FORMATRANGE`` on the shared surface.

Neither editor printed formatting. QUILL printed ``editor.GetValue()`` -- flat
text with no structural marker at all -- and QUILL Lite at least prefixed a
heading line with its level, which meant the *small* product was ahead on paper
(bad.md PR1, PR3). Both are fixed here, in one place, because a second
implementation of this is a second set of pagination bugs.

``EM_FORMATRANGE`` is how WordPad prints, and the only way to get a Rich Edit
control's own rendering onto a printer DC: the control is handed a device
context and a rectangle in **twips**, lays out as much text as fits, draws it,
and answers with the character offset it reached. Print a page, feed that offset
back as the next page's start, repeat until the whole document is consumed.

Three things about it bite, and all three are in the code below:

* **Twips, not pixels.** The rectangle is in 1/1440ths of an inch and the DC
  reports pixels, so every measurement is converted through the DC's own
  logical-pixels-per-inch. Getting this wrong does not raise; it silently prints
  one line per sheet, or the top-left ninth of the page.
* **Measure before you draw.** The same call does both, chosen by a flag, and a
  page count has to be known before the first page is drawn -- so the document
  is laid out once with drawing off to count the pages, then again to print.
* **It allocates, and you have to say when you are done.** ``EM_FORMATRANGE``
  with a null range frees the cache the control built; skipping it leaks for the
  life of the process.

Off Windows, or with no native surface, :func:`format_range_available` answers
``False`` and the caller keeps its existing text printout. That is not a
fallback so much as the honest answer: there is no Rich Edit to ask.
"""

from __future__ import annotations

import sys
from typing import Any

__all__ = ["format_range_available", "print_rich_document", "print_rich_page"]

# richedit.h
_EM_FORMATRANGE = 0x0400 + 57
_EM_GETTEXTLENGTHEX = 0x0400 + 95
#: A twip is 1/1440 inch. The rectangle EM_FORMATRANGE takes is in twips while
#: every DC measurement is in pixels, and the conversion needs the DC's own DPI.
_TWIPS_PER_INCH = 1440
_GTL_PRECISE = 0x02
_GTL_NUMCHARS = 0x08
_CP_UNICODE = 1200

_AVAILABLE = False

if sys.platform == "win32":  # pragma: no cover - Windows + a real HWND only
    try:
        import ctypes
        from ctypes import wintypes

        class _RECT(ctypes.Structure):
            _fields_ = [
                ("left", ctypes.c_long),
                ("top", ctypes.c_long),
                ("right", ctypes.c_long),
                ("bottom", ctypes.c_long),
            ]

        class _CHARRANGE(ctypes.Structure):
            _fields_ = [("cpMin", ctypes.c_long), ("cpMax", ctypes.c_long)]

        class _FORMATRANGE(ctypes.Structure):
            _fields_ = [
                ("hdc", wintypes.HDC),
                ("hdcTarget", wintypes.HDC),
                ("rc", _RECT),
                ("rcPage", _RECT),
                ("chrg", _CHARRANGE),
            ]

        class _GetTextLengthEx(ctypes.Structure):
            _fields_ = [("flags", wintypes.DWORD), ("codepage", wintypes.UINT)]

        # A private prototype: windll.user32.SendMessageW is one object shared
        # by every module, so setting its argtypes here changed (or was changed
        # by) every other caller, depending on import order (#4698 row 3).
        _SendMessageW = ctypes.WINFUNCTYPE(
            ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p
        )(("SendMessageW", ctypes.windll.user32))
        _AVAILABLE = True
    except Exception:  # noqa: BLE001 - any setup failure disables formatted print
        _AVAILABLE = False


def format_range_available(hwnd: int) -> bool:
    """Whether this control can print its own rendering.

    ``False`` off Windows, without ctypes, or with no window handle -- and a
    caller that gets ``False`` should print its text version rather than
    printing nothing.
    """
    return bool(_AVAILABLE and hwnd)


def print_rich_document(
    hwnd: int,
    dc: Any,
    *,
    margins_twips: tuple[int, int, int, int],
    draw: bool = True,
) -> list[int]:
    """Lay the document out on *dc* and return each page's starting offset.

    With ``draw=False`` nothing is painted and the return value is just the
    pagination -- which is how a page count is known before the first page is
    printed, and how an accessible preview can say "eleven pages" without
    sending anything to a printer.

    *margins_twips* is ``(left, top, right, bottom)``. Returns ``[0]`` for a
    document that cannot be laid out, so a caller always has at least one page
    and never divides by zero.
    """
    if not format_range_available(hwnd):
        return [0]
    try:
        return _paginate(hwnd, dc, margins_twips, draw)
    except Exception:  # noqa: BLE001 - a printing failure is a message, not a crash
        return [0]


def print_rich_page(
    hwnd: int,
    dc: Any,
    *,
    margins_twips: tuple[int, int, int, int],
    start: int,
) -> bool:
    """Draw the one page that begins at character offset *start*.

    *start* is that page's entry in the list :func:`print_rich_document` returned
    from its measuring pass. Nothing survives between ``EM_FORMATRANGE`` calls
    here, so a printer may ask for pages in any order (reverse, odd or even
    only) and each still gets its own page, rather than the whole document laid
    out again from character 0 on every sheet.
    """
    if not format_range_available(hwnd):
        return False
    try:
        _paginate(hwnd, dc, margins_twips, True, start=max(0, int(start)), one_page=True)
    except Exception:  # noqa: BLE001 - a printing failure is a message, not a crash
        return False
    return True


def _document_length(hwnd: int) -> int | None:
    """Return the precise Unicode character length, when EM_FORMATRANGE is live."""
    if not format_range_available(hwnd):
        return None
    try:
        request = _GetTextLengthEx(_GTL_NUMCHARS | _GTL_PRECISE, _CP_UNICODE)
        length = int(
            _SendMessageW(
                hwnd,
                _EM_GETTEXTLENGTHEX,
                ctypes.addressof(request),
                0,
            )
        )
    except Exception:  # noqa: BLE001 - fall back to the format-range-only loop
        return None
    return length if length >= 0 else None


def _offset_is_document_end(next_offset: int, document_length: int | None) -> bool:
    """EM_FORMATRANGE answers the document end even when that is not a new page."""
    return document_length is not None and next_offset >= document_length


def _paginate(  # pragma: no cover - needs a live HWND and a printer DC
    hwnd: int,
    dc: Any,
    margins: tuple[int, int, int, int],
    draw: bool,
    *,
    start: int = 0,
    one_page: bool = False,
) -> list[int]:
    hdc = int(dc.GetHandle())
    pixels_x = int(dc.GetPPI().width) or 96
    pixels_y = int(dc.GetPPI().height) or 96
    width_px, height_px = (int(value) for value in dc.GetSize())

    def x_twips(pixels: int) -> int:
        return int(pixels * _TWIPS_PER_INCH / pixels_x)

    def y_twips(pixels: int) -> int:
        return int(pixels * _TWIPS_PER_INCH / pixels_y)

    left, top, right, bottom = margins
    page = _RECT(0, 0, x_twips(width_px), y_twips(height_px))
    body = _RECT(left, top, page.right - right, page.bottom - bottom)

    fr = _FORMATRANGE()
    fr.hdc = hdc
    fr.hdcTarget = hdc
    fr.rc = body
    fr.rcPage = page
    fr.chrg.cpMin = start
    fr.chrg.cpMax = -1  # to the end of the document

    if one_page:
        # One call formats and draws exactly the page that fits from *start*.
        try:
            _SendMessageW(hwnd, _EM_FORMATRANGE, 1 if draw else 0, ctypes.byref(fr))
        finally:
            _SendMessageW(hwnd, _EM_FORMATRANGE, 0, None)
        return [start]

    starts: list[int] = [start]
    document_length = _document_length(hwnd)
    try:
        while True:
            next_offset = int(
                _SendMessageW(hwnd, _EM_FORMATRANGE, 1 if draw else 0, ctypes.byref(fr))
            )
            # The control answers with the offset it reached. Not advancing
            # means it cannot fit anything more -- a rectangle too small for one
            # line -- and looping on that is an infinite loop on somebody's
            # printer, so it stops.
            if (
                next_offset <= fr.chrg.cpMin
                or next_offset < 0
                or _offset_is_document_end(next_offset, document_length)
            ):
                break
            fr.chrg.cpMin = next_offset
            if fr.chrg.cpMax != -1 and next_offset >= fr.chrg.cpMax:
                break
            starts.append(next_offset)
            if len(starts) > 10_000:
                break  # a runaway backstop; no real document is 10,000 pages
    finally:
        # Free the layout cache the control built. Skipping this leaks for the
        # life of the process, and nothing complains.
        _SendMessageW(hwnd, _EM_FORMATRANGE, 0, None)
    return starts
