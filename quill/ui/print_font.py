"""A font at its real size on paper, for both editors' plain-text printing.

wx sizes a font in *screen* pixels: eleven points is fifteen pixels at the
screen's 96 dots an inch, and a printer DC draws those fifteen pixels as
fifteen of its own dots. At 600 dots an inch that is text about two thirds of
a millimetre tall -- a real print job measured 1.8 points, with three hundred
lines on a sheet. Nothing raised and the page count was simply small, which is
why it went unseen: the people who would have caught it by looking are not the
people these editors are for.

:func:`font_for_dc` returns the font at the height its point size means on
*that* device. Measured, not assumed: if a later wx starts scaling by itself,
the font is already the right height and is handed back unchanged, rather
than scaled twice.
"""

from __future__ import annotations

from typing import Any

__all__ = ["font_for_dc", "printed_pixel_height"]

#: Points in an inch.
_POINTS_PER_INCH = 72.0


def printed_pixel_height(point_size: float, ppi_y: int) -> int:
    """How many device units tall *point_size* is at *ppi_y* dots an inch."""
    return max(1, round(float(point_size) * max(1, int(ppi_y)) / _POINTS_PER_INCH))


def font_for_dc(font: Any, dc: Any) -> Any:
    """*font* at its true size on *dc*: the same points on paper as on screen.

    Never raises. A DC that cannot say its resolution, or a font that cannot
    say its size, gets the font back as it came -- small text is a worse page,
    and a failed print job is no page.
    """
    try:
        import wx

        wanted = printed_pixel_height(font.GetFractionalPointSize(), int(dc.GetPPI()[1]))
        dc.SetFont(font)
        # The em height is a little under the line height; half is far outside
        # any face's own variation and far above the unscaled size on a printer.
        if dc.GetCharHeight() >= wanted // 2:
            return font
        scaled = wx.Font(font)
        scaled.SetPixelSize(wx.Size(0, wanted))
        return scaled if scaled.IsOk() else font
    except Exception:  # noqa: BLE001 - printing goes on with the font it has
        return font
