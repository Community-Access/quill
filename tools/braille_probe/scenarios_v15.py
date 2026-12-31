"""Version 1.5: the steps that decide braille.md.

Rule 7 of braille.md: every candidate surface and every new braille behaviour
is built here, in the probe, before anything under ``quill/`` changes.

Step letters (never renumbered, only added to):

B  finding the cause: a bare RICHEDIT50W box, then one ingredient at a time
K  the four candidate editor surfaces, each asked the same questions
X  messages: flash, short braille form, bursts, repeat, speech only
H  structure: real headings, lists, links, a table, attribute marks
R  read-only boxes that keep structure        (scenarios_v15b.py)
P  places that speak for themselves, two ways (scenarios_v15b.py)
Z  smaller faults, each beside a candidate fix (scenarios_v15b.py)
"""

from __future__ import annotations

import ctypes
import time
from collections.abc import Callable
from typing import Any

import wx
from braille_probe import BuildContext, Scenario, sample_lines, sample_text
from checks import EDITOR_CHECKS, READING_CHECKS
from scenarios_standard import MESSAGE, READ_LINE_TIP, ROWS
from surfaces import TITLES, richfmt

G_BISECT = "1.5 Finding the cause: a bare rich edit box"
G_EDIT = "1.5 Candidate editors"
G_MSG = "1.5 Messages"
G_STRUCT = "1.5 Structure: headings, lists, links, tables"

NATIVE_NOTE = "Tab and F6 both leave this box; Shift+F6 comes back.\n"

ROUTING_TIP = (
    "\nLast: press a cursor routing key above a letter in the middle of the line, "
    "then press Right Arrow once. Did the caret go to that letter? Is the braille "
    "cursor under the character the caret is on?"
)

#: Earlier steps gain these fixed questions; see braille_probe.load_scenarios.
EXTRA_CHECKS: dict[str, tuple[str, ...]] = {
    "M02": READING_CHECKS,
    "Q01": EDITOR_CHECKS,
    "Q07": EDITOR_CHECKS,
    "Q08": READING_CHECKS,
    "Q10": READING_CHECKS,
    "T10": ("home_cursor",),
    "M19": ("say_all",),
}
EXTRA_STEPS: dict[str, str] = {
    "M02": "\n\nAlso press Page Down once and check the display moved." + ROUTING_TIP,
    "Q01": ROUTING_TIP,
    "Q07": ROUTING_TIP,
    "Q08": "\n\nAlso press Page Down once and check the display moved." + ROUTING_TIP,
    "Q10": "\n\nAlso press Page Down once and check the display moved." + ROUTING_TIP,
}

BISECT_STEPS = (
    "A quick one. This is a rich edit box with one thing changed, named in the title.\n"
    "1. Press Tab to move to the sample text.\n"
    "2. Press Down Arrow three times. You are on line 4.\n"
    "3. Press Right Arrow twice.\n"
    "Is line 4 on the display, with the cursor on its third character? If speech and "
    "braille were both right, press Alt+G. If not, press F6 and choose what happened."
)
BISECT_EXPECT = "the display shows line 4 with its cursor on the third character."

EDITOR_STEPS = (
    "1. Press Tab to move to the sample text.\n"
    "2. Press Down Arrow five times, then Up Arrow twice. You are on line 4.\n"
    "3. Press Right Arrow a few times. Watch the braille cursor move with the caret.\n"
    "4. Type the word test, then press Backspace four times.\n"
    "5. Go to line 3, hold Shift and press Right Arrow five times. Is the selection "
    "marked on the display (dots 7 and 8)?\n"
    "6. Press Ctrl+End. The last line is empty on purpose. Is the display blank?\n"
    "7. Press Ctrl+Home. Where does line 1 start on the display: the first cell?"
    + ROUTING_TIP
)
EDITOR_EXPECT = (
    "every line you move to is on the display from the first cell, the cursor is under "
    "the caret's character, a routing key moves the caret, the selection is marked and "
    "the empty last line is blank."
)


def editor_surface(
    context: BuildContext, kind: str, *, read_only: bool = False, lines: int = 8, **options: Any
) -> Any:
    """One of the four candidates. ``rich50`` editable is QUILL's real editor."""
    if kind == "rich50" and not read_only and not options:
        import surfaces
        from quill.ui.richedit_rtf_surface import create_richedit_rtf

        editor = create_richedit_rtf(
            wx, context.parent, wx.TE_MULTILINE | wx.BORDER_NONE, emulate_system_edit=True
        )
        editor.SetName("Document")
        context.facts["built_by"] = "quill.ui.richedit_rtf_surface.create_richedit_rtf"
        return context.adopt(surfaces.WxSurface(context.parent, kind, control=editor), lines=lines)
    return context.make(kind, read_only=read_only, lines=lines, **options)


def _note(kind: str) -> str:
    return NATIVE_NOTE if kind in ("rich20", "rawedit") else ""


# ------------------------------------------------------------------- bisect


class _NameOnly(wx.Accessible):
    """Answers its name and nothing else: what another wxPython project found
    makes a rich edit box report the role "client" and no value."""

    def GetName(self, childId: int) -> tuple[int, str]:  # noqa: N802, N803
        return (wx.ACC_OK, "Document")


class _TextBox(wx.Accessible):
    """Answers name, role, state and value: that project's cure."""

    def GetName(self, childId: int) -> tuple[int, str]:  # noqa: N802, N803
        return (wx.ACC_OK, "Document")

    def GetRole(self, childId: int) -> tuple[int, int]:  # noqa: N802, N803
        return (wx.ACC_OK, wx.ROLE_SYSTEM_TEXT)

    def GetState(self, childId: int) -> tuple[int, int]:  # noqa: N802, N803
        window = self.GetWindow()
        state = wx.ACC_STATE_SYSTEM_FOCUSABLE
        if window and window.HasFocus():
            state |= wx.ACC_STATE_SYSTEM_FOCUSED
        if window and not window.IsEditable():
            state |= wx.ACC_STATE_SYSTEM_READONLY
        return (wx.ACC_OK, state)

    def GetValue(self, childId: int) -> tuple[int, str]:  # noqa: N802, N803
        window = self.GetWindow()
        return (wx.ACC_OK, window.GetValue().replace("\n", "\r") if window else "")


def bare(
    *,
    accessible: str = "",
    nest: bool = False,
    quill_style: bool = False,
    wrap: bool = True,
    at_construction: bool = False,
    emulate: bool = False,
    events: bool = False,
    read_only: bool = False,
    named: bool = False,
) -> Callable[[BuildContext], Any]:
    """A RICHEDIT50W box with exactly the ingredients asked for."""

    def build(context: BuildContext) -> wx.Window:
        context.label("Sample &text:")
        parent = context.parent
        book = None
        if nest:
            # QUILL's editor sits in notebook > panel > splitter (main_frame.py,
            # _create_document_tab). The panels' silent accessible is a
            # MainFrame method and is not reproduced here.
            book = wx.Notebook(context.parent)
            panel = wx.Panel(book)
            panel.SetName("Editor panel")
            splitter = wx.SplitterWindow(panel, style=wx.SP_LIVE_UPDATE | wx.SP_3DSASH)
            splitter.SetName("Editor area")
            parent = splitter
        style = wx.TE_MULTILINE | wx.TE_RICH2
        style |= wx.TE_WORDWRAP if wrap else wx.TE_DONTWRAP | wx.HSCROLL
        if quill_style:
            style |= wx.TE_NOHIDESEL | wx.BORDER_NONE
        if read_only:
            style |= wx.TE_READONLY
        text = sample_text() + "\n"
        box = wx.TextCtrl(parent, value=text if at_construction else "", style=style)
        if not at_construction:
            box.SetValue(text)
        box.SetInsertionPoint(0)
        hwnd = box.GetHandle()
        if named:
            box.SetName("Document")
        if accessible:
            helper = _NameOnly(box) if accessible == "name" else _TextBox(box)
            box.SetAccessible(helper)
            box._probe_accessible = helper  # wx does not keep the Python object alive
        if emulate:
            richfmt._send(hwnd, richfmt.EM_SETEDITSTYLE, 1, 1)  # SES_EMULATESYSEDIT
        if events:
            mask = richfmt._send(hwnd, richfmt.EM_GETEVENTMASK)
            richfmt._send(hwnd, richfmt.EM_SETEVENTMASK, 0, mask | richfmt.ENM_SELCHANGE)

            def announce_focus(event: wx.Event) -> None:
                event.Skip()
                # EVENT_OBJECT_FOCUS on the client object, as Paperback sends.
                ctypes.windll.user32.NotifyWinEvent(0x8005, ctypes.c_void_p(hwnd), -4, 0)

            box.Bind(wx.EVT_SET_FOCUS, announce_focus)
        if book is not None:
            splitter.Initialize(box)
            inner = wx.BoxSizer(wx.VERTICAL)
            inner.Add(splitter, 1, wx.EXPAND)
            panel.SetSizer(inner)
            book.AddPage(panel, "Document 1")
            book.SetMinSize((-1, box.GetCharHeight() * 10 + 40))
            context.sizer.Add(book, 1, wx.EXPAND | wx.ALL, 8)
            context.focus_target = box
            context.watch(box)
        else:
            box.SetMinSize((-1, box.GetCharHeight() * 8 + 12))
            context.add(box, grow=True)
        context.facts.update(
            accessible=accessible or "none", nested=nest, quill_style=quill_style, wrap=wrap,
            text_at_construction=at_construction, emulate_system_edit=emulate,
            selection_events=events, read_only=read_only, named=named,
        )  # fmt: skip
        return box

    return build


# --------------------------------------------------------------- candidates


def candidate(kind: str, *, border: bool = True) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        context.label("Sample &text:")
        surface = context.make(kind, border=border)
        surface.set_text(sample_text() + "\n")
        context.facts["border"] = border
        return surface.window

    return build


def message_over(kind: str, method: str) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        context.label("Sample &text:")
        surface = editor_surface(context, kind)
        surface.set_text(sample_text() + "\n")

        def start() -> None:
            context.refocus()
            context.later(5000, lambda: context.send(method, MESSAGE))

        context.action("Send the &message in 5 seconds", start)
        return surface.window

    return build


def message_steps(kind: str) -> str:
    return (
        _note(kind) + "1. Press Tab to move to the sample text and press Down Arrow five "
        "times. You are on line 6.\n"
        "2. Press Alt+M (Send the message in 5 seconds). Focus goes back by itself.\n"
        "3. Keep your hands still for 15 seconds. Listen, and watch the display.\n"
        "4. If the display still shows the message after 15 seconds, press Down Arrow. "
        "Does line 7 come back?\n"
        "If the display is blank in this box anyway, judge only whether the message "
        "appeared and whether it left. The message is: " + MESSAGE
    )


_BRF = [
    ",! QUICK BR[N FOX JUMPS OV] ! LAZY DOG4",
    ",! WE,!R = ,PHOENIX 0 UPDAT$4",
    "#AB DEGREES & SUNNY1 ) LI<T W9D4",
    ",A W9T] /ORM W>N+ REMA9S 9 E6ECT",
    "F SIX ? EV5+ UNTIL NOON TOMORR[4",
    ",L9E SIX3 #A1 #B1 #C & #D4",
    ",L9E SEV53 8,QUOT$10 & A QUE/ION80",
    "  ,AN 9D5T$ L9E /><TS 9 CELL ?REE4",
]


def brf_file(kind: str) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        context.label("Sample &text, a braille file:")
        if kind == "rich50":
            surface = editor_surface(context, kind)
        else:
            surface = context.make(kind, wrap=False)
        surface.set_text("\n".join(_BRF * 3) + "\n")
        context.facts["content"] = "braille file (.brf), 24 lines of up to 40 cells"
        return surface.window

    return build


BRF_STEPS = (
    "This is a braille file: each character stands for exactly one braille cell. To "
    "proofread it, the display must show each character as its own cell, untranslated. "
    "Set your display to computer braille for this step if you can.\n"
    "1. Press Tab to move to the sample text. Line 1 is: " + _BRF[0] + "\n"
    "2. Press Down Arrow seven times, reading each line on the display.\n"
    "3. On line 8, which starts with two spaces, check the text starts in the third cell.\n"
    "4. Press Right Arrow ten times and check the cursor moves one cell each time."
)


def large_file(kind: str) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        context.label("Sample &text:")
        surface = editor_surface(context, kind)
        surface.set_text(sample_text() + "\n")

        def load(megabytes: int) -> None:
            line = "Line {n} of the large file. Phoenix: sunny, 72 degrees, light wind.\n"
            count = megabytes * 1_000_000 // (len(line) + 2)
            text = "".join(line.format(n=n) for n in range(1, count + 1))
            started = time.perf_counter()
            surface.set_text(text)
            loaded = time.perf_counter() - started
            started = time.perf_counter()
            middle = len(text) // 2
            surface.set_selection(middle, middle)
            line_no = surface.line_column()[0] + 1
            moved = time.perf_counter() - started
            context.facts[f"load_{megabytes}mb_seconds"] = round(loaded, 3)
            context.facts[f"jump_{megabytes}mb_seconds"] = round(moved, 3)
            context.note(
                f"loaded {len(text):,} characters ({count:,} lines) in {loaded:.3f} s; "
                f"jumped to the middle (line {line_no:,}) in {moved:.3f} s"
            )
            context.refocus()

        context.action("&Load 1 megabyte", lambda: load(1))
        context.action("Load 10 megab&ytes", lambda: load(10))
        return surface.window

    return build


def large_steps(kind: str) -> str:
    return (
        _note(kind) + "This step loads a very large document to see whether the display "
        "keeps up.\n"
        "1. Press Alt+L (Load 1 megabyte). Focus goes to the sample text, in the middle "
        "of the file. Loading can take a few seconds.\n"
        "2. Press Down Arrow five times, then Up Arrow twice. Every line has its number. "
        "Does the display follow each time, without delay?\n"
        "3. Type a word. Do the letters appear on the display as you type?\n"
        "4. Press Alt+Y (Load 10 megabytes) and do steps 2 and 3 again.\n"
        "The tool records how long each load took."
    )


# ----------------------------------------------------------------- messages


def plain_reading(context: BuildContext) -> wx.TextCtrl:
    context.label("Sample &text:")
    box = wx.TextCtrl(context.parent, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP)
    box.SetValue(sample_text())
    box.SetInsertionPoint(0)
    box.SetMinSize((-1, box.GetCharHeight() * 8 + 12))
    context.add(box, grow=True)
    return box


def message_plain(
    method: str, texts: list[str], *, gap: int = 300, label: str = "Send the &message in 5 seconds"
) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        box = plain_reading(context)

        def start() -> None:
            context.refocus()
            for number, text in enumerate(texts):
                context.later(5000 + number * gap, lambda t=text: context.send(method, t))

        context.action(label, start)
        return box

    return build


def message_list(method: str) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        context.label("Sample &list:")
        box = wx.ListBox(context.parent, choices=ROWS, style=wx.LB_SINGLE)
        box.SetSelection(0)
        box.SetMinSize((-1, box.GetCharHeight() * 9))
        context.add(box, grow=True)

        def start() -> None:
            context.refocus()
            context.later(5000, lambda: context.send(method, MESSAGE))

        context.action("Send the &message in 5 seconds", start)
        return box

    return build


WAIT_STEPS = (
    "1. Press Tab to move to the sample and press Down Arrow five times.\n"
    "2. Press Alt+M. Focus goes back to the sample by itself.\n"
    "3. Keep your hands still for 15 seconds. Listen, and watch the display.\n"
)


# ---------------------------------------------------------------- structure

_DOC = [
    ("h1", "Weather report"),
    ("h2", "Today"),
    ("p", "Sunny with light wind in the valleys and a clear night."),
    ("h2", "Places"),
    ("li", "Phoenix, sunny, 72 degrees"),
    ("li", "Tucson, sunny, 70 degrees"),
    ("li", "Flagstaff, snow showers, 30 degrees"),
    ("link", "The full forecast is at https://example.com/forecast today."),
    ("attr", "This line has a bold word, an italic word and an underlined word."),
    ("h2", "Tomorrow"),
    ("p", "Cloudy, with rain after noon."),
]
_URL = "https://example.com/forecast"


def format_rich(hwnd: int, *, real_headings: bool = True) -> dict[str, Any]:
    """Apply the sample document's structure to a RichEdit window already
    holding its text. Returns what the control reports back, for the report."""
    facts: dict[str, Any] = {}
    position = 0
    list_start = list_end = -1
    for kind, text in _DOC:
        end = position + len(text)
        if kind in ("h1", "h2"):
            level = 1 if kind == "h1" else 2
            if real_headings:
                richfmt.set_heading(hwnd, position, end, level)
            richfmt.set_chars(hwnd, position, end, bold=True, points=18 if level == 1 else 14)
            facts.setdefault("heading_style_read_back", []).append(
                richfmt.paragraph_style(hwnd, position)
            )
        elif kind == "li":
            list_start = position if list_start < 0 else list_start
            list_end = end
        elif kind == "link":
            start = position + text.index(_URL)
            richfmt.set_chars(hwnd, start, start + len(_URL), link=True, underline=True)
        elif kind == "attr":
            for word, options in (
                ("bold", {"bold": True}),
                ("italic", {"italic": True}),
                ("underlined", {"underline": True}),
            ):
                start = position + text.index(word)
                richfmt.set_chars(hwnd, start, start + len(word), **options)
        position = end + 1
    if list_start >= 0:
        richfmt.set_list(hwnd, list_start, list_end, numbered=False)
    richfmt.select(hwnd, 0, 0)
    facts["real_heading_styles"] = real_headings
    return facts


def rich_document(
    kind: str, *, real_headings: bool = True, read_only: bool = False
) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        context.label("Sample &text:")
        # Formatted while editable, then made read-only: a read-only rich box
        # refuses some formatting messages.
        surface = context.make(kind)
        surface.set_text("\n".join(text for _, text in _DOC) + "\n")
        context.facts.update(format_rich(surface.hwnd, real_headings=real_headings))
        if read_only:
            surface.set_read_only(True)
        context.facts["read_only"] = read_only
        return surface.window

    return build


def _doc_steps(kind: str, what: str) -> str:
    return (
        _note(kind) + "This is a short formatted document: a title, three headings, a "
        "list of three places, a line with a link and a line with bold, italic and "
        "underlined words.\n"
        "1. Press Tab to move to the sample text.\n"
        "2. Press Down Arrow slowly through all eleven lines, listening and reading the "
        "display on each one.\n" + what
    )


HEADING_ASK = (
    "3. Lines 1, 2, 4 and 10 are headings (level 1, then level 2). Did your screen "
    "reader say heading and the level by itself? Does the display mark them?\n"
    "Nothing in this tool announces the headings: anything you hear is the screen reader."
)
LIST_LINK_ASK = (
    "3. Lines 5 to 7 are a bulleted list. Did speech say bullet for each?\n"
    "4. Line 8 has a link. Move through it with Right Arrow. Did speech say link? "
    "Does the display mark it?"
)
ATTR_ASK = (
    "3. Go to line 9. Move by word with Ctrl+Right Arrow to bold, italic and underlined.\n"
    "4. On each, ask for the font: JAWS is Insert+F, NVDA is NVDA+F.\n"
    "Does speech report bold, italic and underline? Does the display mark those words?"
)

_TABLE = [
    ["Place", "Sky", "Temperature"],
    ["Austin", "clear", "61 degrees"],
    ["Boston", "snow showers", "28 degrees"],
    ["Chicago", "windy", "35 degrees"],
]

_MARKDOWN = (
    "# Weather report\n\n## Today\n\nSunny with light wind in the valleys.\n\n"
    "## Places\n\n- Phoenix, sunny, 72 degrees\n- Tucson, sunny, 70 degrees\n"
    "- Flagstaff, snow showers, 30 degrees\n\n"
    "The full [forecast](https://example.com/forecast) is online.\n\n"
    "| Place | Sky | Temperature |\n| --- | --- | --- |\n"
    "| Austin | clear | 61 degrees |\n| Boston | snow showers | 28 degrees |\n"
    "| Chicago | windy | 35 degrees |\n\nEnd of the report.\n"
)


def _cell_keys(context: BuildContext, surface: Any, find: Callable[[str, int], Any]) -> None:
    """F7 and Shift+F7 put the real caret at the start of the next or previous
    cell. The position is spoken only: the display is left to show the cell."""
    from quill.core import table_nav

    def step(forward: bool) -> None:
        if surface.kind == "rich50":
            # QUILL's editor gives text aligned with its caret positions, table
            # marks included; the offsets below are the control's own.
            text = surface.window.GetValue()
            caret = surface.window.GetInsertionPoint()
        else:
            text = surface.get_text()
            caret = surface.get_selection()[1]
        grid = find(text, caret)
        if grid is None:
            context.send("speak_only", "Not in a table")
            return
        cells = [cell for row in grid.rows for cell in row]
        row, column = table_nav.locate_cell(grid, caret)
        index = next(
            (i for i, cell in enumerate(cells) if (cell.row, cell.col) == (row, column)), 0
        )
        index += 1 if forward else -1
        if not 0 <= index < len(cells):
            context.send("speak_only", "No more cells")
            return
        target = cells[index]
        if surface.kind == "rich50":
            surface.window.SetInsertionPoint(target.offset)
            surface.window.ShowPosition(target.offset)
        else:
            surface.set_selection(target.offset, target.offset)
        context.note(f"caret moved to row {target.row + 1}, column {target.col + 1}: {target.text!r}")
        context.send("speak_only", f"{target.text}, row {target.row + 1}, column {target.col + 1}")

    context.on_key("F7", lambda: step(True))
    context.on_key("F7", lambda: step(False), shift=True)


def rich_table(context: BuildContext) -> wx.Window:
    """A real table in QUILL's own editor control, built with QUILL's helper."""
    import surfaces
    from quill.core import native_tables
    from quill.ui import richedit_tables
    from quill.ui.richedit_rtf_surface import create_richedit_rtf

    context.label("Sample &text:")
    # No system-edit emulation here: with it the control is plain text and
    # takes the table's RTF as literal characters (measured 2026-12-07).
    editor = create_richedit_rtf(
        wx, context.parent, wx.TE_MULTILINE | wx.BORDER_NONE, emulate_system_edit=False
    )
    editor.SetName("Document")
    editor.SetValue("Weather by city\n")
    editor.SetInsertionPointEnd()
    richedit_tables.insert_rtf(
        editor, richedit_tables.table_fragment(_TABLE, header=True, lead_break=False)
    )
    editor.SetInsertionPoint(0)
    surface = context.adopt(surfaces.WxSurface(context.parent, "rich50", control=editor))
    context.facts["real_table"] = native_tables.has_native_table(editor.GetValue())
    if not context.facts["real_table"]:
        raise RuntimeError("the rich edit box did not make a real table from the sample")
    _cell_keys(context, surface, native_tables.find_native_table_at)
    return editor


def markdown_document(kind: str, *, edges: bool = False) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        from quill.core import table_nav

        context.label("Sample &text:")
        surface = context.make(kind, lines=10)
        surface.set_text(_MARKDOWN)
        _cell_keys(context, surface, table_nav.find_table_at)
        if edges:
            state = {"inside": False}

            def check() -> None:
                if not surface.window:
                    return
                line = surface.line_text(surface.line_column()[0])
                inside = table_nav.is_table_row(line)
                if inside != state["inside"]:
                    state["inside"] = inside
                    context.send("speak_only", "Entering table" if inside else "Out of table")

            surface.window.Bind(
                wx.EVT_KEY_UP, lambda event: (event.Skip(), wx.CallAfter(check))
            )
        return surface.window

    return build


TABLE_STEPS = (
    "The table has four rows and three columns: Place, Sky, Temperature.\n"
    "1. Press Tab to move to the sample text, then Down Arrow until you are in the table.\n"
    "2. Press F7 to move to the next cell and Shift+F7 for the previous one. This "
    "tool puts the real caret in the cell and speaks the cell and its position. It "
    "sends nothing to the display.\n"
    "3. After each F7, read the display. Does it show that cell's text with the "
    "cursor on it?\n"
    "4. Did your screen reader itself say anything about a table, a row or a column?"
)


# ---------------------------------------------------------------- scenarios


def v15_scenarios() -> list[Scenario]:
    s: list[Scenario] = []

    def bisect(id_: str, title: str, what: str, **ingredients: Any) -> None:
        s.append(
            Scenario(
                id=id_, group=G_BISECT, title=title, what=what, steps=BISECT_STEPS,
                expect=BISECT_EXPECT, build=bare(**ingredients),
            )  # fmt: skip
        )

    bisect("B01", "A bare rich edit box", "wx.TextCtrl TE_MULTILINE|TE_RICH2, text set after")
    bisect("B02", "Bare, plus an accessibility object that gives only a name",
           "B01 + wx.Accessible answering GetName only", accessible="name")  # fmt: skip
    bisect("B03", "Bare, plus an accessibility object that gives role, state and value",
           "B01 + wx.Accessible answering name, role, state, value", accessible="full")  # fmt: skip
    bisect("B04", "Bare, inside QUILL's window nesting",
           "B01 inside Notebook > Panel > SplitterWindow", nest=True)  # fmt: skip
    bisect("B05", "Bare, with QUILL's styles, wrapped",
           "B01 + TE_NOHIDESEL|BORDER_NONE, word wrap on", quill_style=True)  # fmt: skip
    bisect("B06", "Bare, with QUILL's styles, not wrapped",
           "B01 + TE_NOHIDESEL|BORDER_NONE, TE_DONTWRAP", quill_style=True, wrap=False)  # fmt: skip
    bisect("B07", "Bare, with its text given when it is created",
           "B01 with value= at construction", at_construction=True)  # fmt: skip
    bisect("B08", "Bare, with system-edit emulation",
           "B01 + EM_SETEDITSTYLE SES_EMULATESYSEDIT", emulate=True)  # fmt: skip
    bisect("B09", "Bare, with selection events and a focus event sent by hand",
           "B01 + ENM_SELCHANGE + NotifyWinEvent(EVENT_OBJECT_FOCUS) on focus", events=True)  # fmt: skip
    bisect("B10", "Bare, read-only", "B01 + TE_READONLY", read_only=True)
    bisect("B11", "Bare, with a name set for screen readers", "B01 + SetName", named=True)

    for id_, kind, border in (
        ("K01", "wxplain", True),
        ("K02", "rawedit", True),
        ("K03", "wxplain", False),
        ("K04", "rawedit", False),
    ):
        edge = "" if border else ", no border"
        s.append(
            Scenario(
                id=id_, group=G_EDIT, title=f"Editor candidate: {TITLES[kind]}{edge}",
                what=f"surfaces.{kind}, border={border}, text set after creation",
                steps=_note(kind) + EDITOR_STEPS, expect=EDITOR_EXPECT,
                checks=EDITOR_CHECKS, build=candidate(kind, border=border),
            )  # fmt: skip
        )

    kinds = ("rich50", "rich20", "wxplain", "rawedit")
    for number, kind in enumerate(kinds, start=1):
        s.append(
            Scenario(
                id=f"K1{number}", group=G_EDIT,
                title=f"A QUILL message while editing in {TITLES[kind]}",
                what=f"AnnouncementService over surfaces.{kind}",
                steps=message_steps(kind), after_message=True,
                expect="the message is spoken once, shows on the display, and the display "
                "returns to your line by itself.",
                build=message_over(kind, "quill_service"),
            )  # fmt: skip
        )
    for number, kind in enumerate(kinds, start=5):
        s.append(
            Scenario(
                id=f"K1{number}", group=G_EDIT,
                title=f"A JAWS flash message while editing in {TITLES[kind]}",
                what=f"JAWS COM RunFunction BrailleMessage over surfaces.{kind}",
                steps=message_steps(kind), after_message=True, readers=("JAWS",),
                expect="the message flashes on the display for your flash time and the "
                "display returns to your line by itself. Nothing is spoken.",
                build=message_over(kind, "jaws_braille_message"),
            )  # fmt: skip
        )
    for number, kind in enumerate(kinds, start=1):
        s.append(
            Scenario(
                id=f"K2{number}", group=G_EDIT, title=f"A braille file in {TITLES[kind]}",
                what=f"surfaces.{kind} holding .brf text, no wrapping",
                steps=_note(kind) + BRF_STEPS, checks=("proofread", "cell_start"),
                expect="every character is one cell, in the same place as in the file.",
                build=brf_file(kind),
            )  # fmt: skip
        )
    for number, kind in enumerate(kinds, start=1):
        s.append(
            Scenario(
                id=f"K3{number}", group=G_EDIT, title=f"A very large file in {TITLES[kind]}",
                what=f"surfaces.{kind}, 1 MB then 10 MB set after creation, load time recorded",
                steps=large_steps(kind), checks=("large_1mb", "large_10mb"),
                expect="the display follows the caret at once, at both sizes.",
                build=large_file(kind),
            )  # fmt: skip
        )

    def message(id_: str, title: str, what: str, steps: str, build: Any, **kw: Any) -> None:
        s.append(Scenario(id=id_, group=G_MSG, title=title, what=what, steps=steps,
                          build=build, **kw))  # fmt: skip

    message(
        "X01", "A message with a short braille form",
        "speech 'row 2, column 3', flash 'r2 c3', over a plain read-only box",
        WAIT_STEPS + "Speech should say row 2, column 3. The display should show only r2 c3, "
        "briefly, and then your line again.",
        message_plain("short_form", ["row 2, column 3|r2 c3"]),
        checks=("short_form",), after_message=True,
    )  # fmt: skip
    message(
        "X02", "Four messages in a quarter of a second each",
        "AnnouncementService, four messages 300 ms apart (the burst coalescer)",
        WAIT_STEPS + "Four different messages arrive almost together: Probe message one "
        "of four, two of four, and so on. How many did you hear, and what reached the display?",
        message_plain("quill_service", [f"Probe message {n} of four." for n in
                                        ("one", "two", "three", "four")]),
        checks=("burst",), after_message=True,
    )  # fmt: skip
    message(
        "X03", "A warning message",
        "AnnouncementService, Severity.WARNING, over a plain read-only box",
        WAIT_STEPS + "The message is a warning: Probe warning: the connection was lost.",
        message_plain("service_warning", ["Probe warning: the connection was lost."]),
        after_message=True,
    )  # fmt: skip
    message(
        "X04", "Repeat Last Message",
        "flash by the best route for the reader, then File > Repeat Last Message",
        WAIT_STEPS + "4. When the display is back on your line, press Ctrl+Shift+R "
        "(Repeat Last Message, in the File menu).\n"
        "Is the message spoken again and shown on the display again? Does it leave by "
        "itself? The message is: " + MESSAGE,
        message_plain("flash", [MESSAGE]),
        checks=("repeat_shown",), after_message=True,
    )  # fmt: skip
    message(
        "X05", "A spoken message that should leave the display alone",
        "speech only (JAWS SayString or Prism speak), nothing sent to braille",
        WAIT_STEPS + "The message Bold on is spoken. It is about your text, so it is "
        "sent to speech only. Did the display stay on line 6 the whole time?",
        message_plain("speak_only", ["Bold on"]),
        checks=("stays_on_line",),
    )  # fmt: skip
    message(
        "X06", "A JAWS flash message while you are in a list",
        "JAWS COM RunFunction BrailleMessage over wx.ListBox",
        WAIT_STEPS + "You are on Fresno. Does the message flash and Fresno come back by "
        "itself? The message is: " + MESSAGE,
        message_list("jaws_braille_message"),
        after_message=True, readers=("JAWS",),
    )  # fmt: skip

    def structure(id_: str, title: str, what: str, steps: str, build: Any, **kw: Any) -> None:
        s.append(Scenario(id=id_, group=G_STRUCT, title=title, what=what, steps=steps,
                          build=build, **kw))  # fmt: skip

    heads = ("heading_spoken", "heading_braille")
    structure("H01", "Real headings in today's rich edit box",
              "RICHEDIT50W, paragraphs with built-in styles Heading 1 and 2 (PFM_STYLE)",
              _doc_steps("rich50", HEADING_ASK), rich_document("rich50"), checks=heads)  # fmt: skip
    structure("H02", "Headings that are only bold and large (as QUILL has them today)",
              "RICHEDIT50W, bold 18 and 14 point, paragraph style Normal",
              _doc_steps("rich50", HEADING_ASK),
              rich_document("rich50", real_headings=False), checks=heads)  # fmt: skip
    structure("H03", "Real headings in the older rich edit box",
              "RichEdit20W, paragraphs with built-in styles Heading 1 and 2 (PFM_STYLE)",
              _doc_steps("rich20", HEADING_ASK), rich_document("rich20"), checks=heads)  # fmt: skip
    links = ("list_spoken", "link_spoken", "link_braille")
    structure("H04", "A real list and a real link in today's rich edit box",
              "RICHEDIT50W, PFN_BULLET paragraphs and CFE_LINK characters",
              _doc_steps("rich50", LIST_LINK_ASK), rich_document("rich50"), checks=links)  # fmt: skip
    structure("H05", "A real list and a real link in the older rich edit box",
              "RichEdit20W, PFN_BULLET paragraphs and CFE_LINK characters",
              _doc_steps("rich20", LIST_LINK_ASK), rich_document("rich20"), checks=links)  # fmt: skip
    cells = ("table_cell_braille", "table_spoken")
    structure("H06", "Moving by cell in a real table (QUILL's editor)",
              "create_richedit_rtf + richedit_tables.table_fragment; F7 moves the real caret",
              TABLE_STEPS, rich_table, checks=cells)  # fmt: skip
    md = (
        "The same content as text: # marks a heading, - a list item, and the table is "
        "rows of cells between bars.\n"
        "1. Press Tab to move to the sample text and read down through it.\n"
        "2. In the table, press F7 for the next cell and Shift+F7 for the previous one. "
        "The tool moves the real caret and speaks the cell and its position.\n"
        "Is every line on the display as it is written? After F7, is the cursor on the "
        "cell you moved to?"
    )
    structure("H07", "Headings, a list and a table as text (toolkit plain box)",
              "surfaces.wxplain holding Markdown; F7 moves the real caret by cell",
              md, markdown_document("wxplain"), checks=cells)  # fmt: skip
    structure("H08", "Headings, a list and a table as text (raw edit box)",
              "surfaces.rawedit holding Markdown; F7 moves the real caret by cell",
              NATIVE_NOTE + md, markdown_document("rawedit"), checks=cells)  # fmt: skip
    structure("H09", "Entering table and Out of table",
              "surfaces.wxplain holding Markdown; spoken only when the caret line crosses "
              "the table's edge",
              "1. Press Tab to move to the sample text.\n"
              "2. Press Down Arrow until you pass through the table and out the other "
              "side, then Up Arrow back through it.\n"
              "This tool says Entering table and Out of table, in speech only. Did you "
              "hear each once? Did the display stay on the line you were on?",
              markdown_document("wxplain", edges=True), checks=("stays_on_line",))  # fmt: skip
    marks = ("attrs_braille", "attrs_speech")
    structure("H10", "Bold, italic and underline in today's rich edit box",
              "RICHEDIT50W, CFE_BOLD, CFE_ITALIC, CFE_UNDERLINE on single words",
              _doc_steps("rich50", ATTR_ASK), rich_document("rich50"), checks=marks)  # fmt: skip
    structure("H11", "Bold, italic and underline in the older rich edit box",
              "RichEdit20W, CFE_BOLD, CFE_ITALIC, CFE_UNDERLINE on single words",
              _doc_steps("rich20", ATTR_ASK), rich_document("rich20"), checks=marks)  # fmt: skip

    from scenarios_v15b import more_scenarios

    s.extend(more_scenarios())
    _ = (sample_lines, READ_LINE_TIP)
    return s
