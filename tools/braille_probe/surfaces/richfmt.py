"""Real structure in a RichEdit control, set with window messages only.

A heading that is only bold and large is not a heading to a screen reader.
These helpers set the built-in paragraph heading styles, list numbering, link
and character attributes on any RichEdit window (RichEdit20W or RICHEDIT50W)
by its handle, so the same code serves a wx text control and a raw child
window. No COM, no stream callback (a Python stream callback has crashed the
control before): every call is one SendMessage with a structure.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

EM_EXGETSEL = 0x0434
EM_EXSETSEL = 0x0437
EM_GETPARAFORMAT = 0x043D
EM_SETCHARFORMAT = 0x0444
EM_SETEVENTMASK = 0x0445
EM_GETEVENTMASK = 0x043B
EM_SETPARAFORMAT = 0x0447
EM_AUTOURLDETECT = 0x045B
EM_SETTEXTEX = 0x0461
EM_SETEDITSTYLE = 0x04CC
EM_SETREADONLY = 0x00CF
EM_EXLIMITTEXT = 0x0435

SCF_SELECTION = 0x0001
PFM_OFFSET = 0x0004
PFM_NUMBERING = 0x0020
PFM_STYLE = 0x0400
PFN_BULLET = 1
PFN_ARABIC = 2
CFM_BOLD, CFM_ITALIC, CFM_UNDERLINE, CFM_LINK = 0x1, 0x2, 0x4, 0x20
CFM_SIZE = 0x80000000
ENM_SELCHANGE = 0x00080000
ENM_LINK = 0x04000000
ST_SELECTION = 0x0002

#: sStyle for "Heading 1"; Heading 2 is one less, and so on to Heading 9.
STYLE_HEADING_1 = -2


class CHARRANGE(ctypes.Structure):
    _fields_ = [("cpMin", wintypes.LONG), ("cpMax", wintypes.LONG)]


class PARAFORMAT2(ctypes.Structure):
    _pack_ = 4
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("dwMask", wintypes.DWORD),
        ("wNumbering", wintypes.WORD),
        ("wEffects", wintypes.WORD),
        ("dxStartIndent", wintypes.LONG),
        ("dxRightIndent", wintypes.LONG),
        ("dxOffset", wintypes.LONG),
        ("wAlignment", wintypes.WORD),
        ("cTabCount", wintypes.SHORT),
        ("rgxTabs", wintypes.LONG * 32),
        ("dySpaceBefore", wintypes.LONG),
        ("dySpaceAfter", wintypes.LONG),
        ("dyLineSpacing", wintypes.LONG),
        ("sStyle", wintypes.SHORT),
        ("bLineSpacingRule", ctypes.c_ubyte),
        ("bOutlineLevel", ctypes.c_ubyte),
        ("wShadingWeight", wintypes.WORD),
        ("wShadingStyle", wintypes.WORD),
        ("wNumberingStart", wintypes.WORD),
        ("wNumberingStyle", wintypes.WORD),
        ("wNumberingTab", wintypes.WORD),
        ("wBorderSpace", wintypes.WORD),
        ("wBorderWidth", wintypes.WORD),
        ("wBorders", wintypes.WORD),
    ]


class CHARFORMAT2W(ctypes.Structure):
    _pack_ = 4
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("dwMask", wintypes.DWORD),
        ("dwEffects", wintypes.DWORD),
        ("yHeight", wintypes.LONG),
        ("yOffset", wintypes.LONG),
        ("crTextColor", wintypes.DWORD),
        ("bCharSet", ctypes.c_ubyte),
        ("bPitchAndFamily", ctypes.c_ubyte),
        ("szFaceName", ctypes.c_wchar * 32),
        ("wWeight", wintypes.WORD),
        ("sSpacing", wintypes.SHORT),
        ("crBackColor", wintypes.DWORD),
        ("lcid", wintypes.DWORD),
        ("dwReserved", wintypes.DWORD),
        ("sStyle", wintypes.SHORT),
        ("wKerning", wintypes.WORD),
        ("bUnderlineType", ctypes.c_ubyte),
        ("bAnimation", ctypes.c_ubyte),
        ("bRevAuthor", ctypes.c_ubyte),
        ("bUnderlineColor", ctypes.c_ubyte),
    ]


class SETTEXTEX(ctypes.Structure):
    _fields_ = [("flags", wintypes.DWORD), ("codepage", wintypes.UINT)]


def _send(hwnd: int, message: int, wparam: int = 0, lparam: object = 0) -> int:
    send = ctypes.windll.user32.SendMessageW
    send.restype = ctypes.c_ssize_t
    send.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_void_p]
    if isinstance(lparam, ctypes.Structure):
        lparam = ctypes.addressof(lparam)
    return int(send(hwnd, message, wparam, lparam))


def select(hwnd: int, start: int, end: int) -> None:
    _send(hwnd, EM_EXSETSEL, 0, CHARRANGE(start, end))


def selection(hwnd: int) -> tuple[int, int]:
    found = CHARRANGE()
    _send(hwnd, EM_EXGETSEL, 0, found)
    return int(found.cpMin), int(found.cpMax)


def set_heading(hwnd: int, start: int, end: int, level: int) -> None:
    """Give the paragraphs in the range the built-in style Heading *level*."""
    select(hwnd, start, end)
    para = PARAFORMAT2()
    para.cbSize = ctypes.sizeof(PARAFORMAT2)
    para.dwMask = PFM_STYLE
    para.sStyle = STYLE_HEADING_1 - (level - 1)
    _send(hwnd, EM_SETPARAFORMAT, 0, para)


def paragraph_style(hwnd: int, position: int) -> int:
    """The sStyle the control reports at a position (0 is Normal, -2 Heading 1)."""
    select(hwnd, position, position)
    para = PARAFORMAT2()
    para.cbSize = ctypes.sizeof(PARAFORMAT2)
    _send(hwnd, EM_GETPARAFORMAT, 0, para)
    return int(para.sStyle)


def set_list(hwnd: int, start: int, end: int, *, numbered: bool) -> None:
    select(hwnd, start, end)
    para = PARAFORMAT2()
    para.cbSize = ctypes.sizeof(PARAFORMAT2)
    para.dwMask = PFM_NUMBERING | PFM_OFFSET
    para.wNumbering = PFN_ARABIC if numbered else PFN_BULLET
    para.dxOffset = 360
    _send(hwnd, EM_SETPARAFORMAT, 0, para)


def set_chars(
    hwnd: int,
    start: int,
    end: int,
    *,
    bold: bool = False,
    italic: bool = False,
    underline: bool = False,
    link: bool = False,
    points: int = 0,
) -> None:
    select(hwnd, start, end)
    chars = CHARFORMAT2W()
    chars.cbSize = ctypes.sizeof(CHARFORMAT2W)
    for wanted, flag in (
        (bold, CFM_BOLD),
        (italic, CFM_ITALIC),
        (underline, CFM_UNDERLINE),
        (link, CFM_LINK),
    ):
        if wanted:
            chars.dwMask |= flag
            chars.dwEffects |= flag
    if points:
        chars.dwMask |= CFM_SIZE
        chars.yHeight = points * 20
    _send(hwnd, EM_SETCHARFORMAT, SCF_SELECTION, chars)


def insert_rtf(hwnd: int, rtf: str) -> int:
    """Insert RTF at the selection. Returns what the control answered."""
    data = ctypes.create_string_buffer(rtf.encode("ascii", "replace"))
    options = SETTEXTEX(ST_SELECTION, 1252)
    send = ctypes.windll.user32.SendMessageW
    send.restype = ctypes.c_ssize_t
    send.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
    return int(send(hwnd, EM_SETTEXTEX, ctypes.addressof(options), ctypes.addressof(data)))


assert ctypes.sizeof(PARAFORMAT2) == 188, ctypes.sizeof(PARAFORMAT2)
assert ctypes.sizeof(CHARFORMAT2W) == 116, ctypes.sizeof(CHARFORMAT2W)
