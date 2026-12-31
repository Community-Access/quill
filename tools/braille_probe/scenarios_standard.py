"""The standard controls, in every style combination the QUILL apps use.

Counted from the source on 2026-12-05: TextCtrl 765 sites (multi-line 364,
read-only 302, RichEdit 80, word-wrap 76, no-wrap 34, password 30, process
Enter 79, process Tab 9, no-hide-selection 7, auto-URL 3, one TE_RICH, one
TE_BESTWRAP), ListBox 265, Choice 389, CheckBox 382, SpinCtrl 118, ListCtrl 54
(report, single-select, virtual, no-header), ComboBox 35, TreeCtrl 22,
Notebook 23, Slider 10, CheckListBox 8, SearchCtrl 7, ToggleButton 6, Gauge 6.
There is no Scintilla, grid, HTML or web-view control in the family.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import bridges
import wx
import wx.adv
from braille_probe import (
    LINE_STEPS,
    LIST_STEPS,
    TEXT_STEPS,
    BuildContext,
    Scenario,
    sample_lines,
    sample_text,
)

MESSAGE = "Probe message: the weather for Phoenix was updated."

G_LINE = "Single-line text"
G_GROUP = "Inside a group box"
G_MULTI = "Multi-line text"
G_CHANGE = "Text that changes while you read"
G_FLASH = "Messages and flash messages"
G_LIST = "Lists, trees and drop-downs"
G_OTHER = "Buttons, check boxes and other controls"
G_WINDOW = "Menus, status bar and dialogs"

READ_LINE_TIP = (
    "\n\nIf you are not sure which line you are on, ask your screen reader to read the "
    "current line: JAWS is Insert+Up Arrow, NVDA is NVDA+Up Arrow, Narrator is "
    "Narrator+I. If the display shows a message instead of the line, wait a few "
    "seconds before judging, and say so in Notes."
)

EDIT_EXTRA = (
    "\n5. Type the word test. Then press Backspace four times.\n"
    "Check that each typed letter appears on the display and that the cursor follows."
)

TEXT_EXPECT = (
    "after five Down Arrows speech says line 6 and the display shows line 6 with its "
    "cursor at the start; after two Up Arrows, line 4; Ctrl+End, line 30; Ctrl+Home, "
    "line 1. Moving by character and word moves the display's cursor with it."
)

ROWS = [
    "Austin, clear, 61 degrees",
    "Boston, snow showers, 28 degrees",
    "Chicago, windy, 35 degrees",
    "Denver, sunny, 44 degrees",
    "El Paso, clear, 58 degrees",
    "Fresno, foggy, 49 degrees",
    "Houston, light rain, 66 degrees",
    "Indianapolis, cloudy, 38 degrees",
    "Jacksonville, sunny, 70 degrees",
    "Kansas City, windy, 41 degrees",
    "Las Vegas, clear, 57 degrees",
    "Miami, hazy, 79 degrees",
    "Nashville, cloudy, 50 degrees",
    "Omaha, snow showers, 30 degrees",
    "Phoenix, sunny, 72 degrees",
    "Raleigh, light rain, 52 degrees",
    "Seattle, light rain, 47 degrees",
    "Tucson, sunny, 70 degrees",
]

LIST_EXPECT = (
    "after five Down Arrows you are on Fresno; after two Up Arrows, Denver; End is "
    "Tucson; Home is Austin; the letter D lands on Denver. Speech and the display "
    "both give the whole row."
)


# ------------------------------------------------------------------ builders


def text_box(
    style: int,
    *,
    value: str | None = None,
    lines: int = 8,
    after: Callable[[BuildContext, wx.TextCtrl], None] | None = None,
) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.TextCtrl:
        context.label("Sample &text:")
        multi = bool(style & wx.TE_MULTILINE)
        text = sample_text() if value is None else value
        # wxMSW cannot create a plain EDIT control with more than 64 KB of
        # initial text: CreateWindowEx fails and wx quietly builds a RichEdit
        # control instead. Long text is therefore set after creation, and the
        # report records which native control the box really is.
        late = len(text) > 30000
        box = wx.TextCtrl(context.parent, value="" if late else text, style=style)
        if late:
            box.SetValue(text)
            context.facts["text_set_after_creation"] = len(text)
        if multi:
            box.SetMinSize((-1, box.GetCharHeight() * lines + 12))
            box.SetInsertionPoint(0)
        context.add(box, grow=multi)
        if not multi:
            box.SetMinSize((box.GetCharWidth() * 60, -1))
        if after is not None:
            after(context, box)
        return box

    return build


def _keep_place(box: wx.TextCtrl, text: str) -> None:
    """Replace the text the way Quill Weather does: same caret, no jump."""
    caret = box.GetInsertionPoint()
    box.SetValue(text)
    caret = min(caret, box.GetLastPosition())
    box.SetInsertionPoint(caret)
    box.ShowPosition(caret)


def changing_text(style: int) -> Callable[[BuildContext], Any]:
    def after(context: BuildContext, box: wx.TextCtrl) -> None:
        def change() -> None:
            context.refocus()

            def apply() -> None:
                fresh = "\n".join(line.replace("Line", "Updated line") for line in sample_lines())
                _keep_place(box, fresh)
                context.note("text replaced, caret kept")

            context.later(5000, apply)

        context.action("&Change the text in 5 seconds", change)

    return text_box(style, after=after)


def message_text(
    style: int, method: str, *, repeat: int = 1, gap: int = 5000
) -> Callable[[BuildContext], Any]:
    def after(context: BuildContext, _box: wx.TextCtrl) -> None:
        def start() -> None:
            context.refocus()
            for number in range(repeat):
                context.later(
                    5000 + number * gap, lambda: context.note(bridges.send(method, MESSAGE))
                )

        label = (
            "Send the &message in 5 seconds"
            if repeat == 1
            else f"Send the &message {repeat} times, {gap // 1000} seconds apart"
        )
        context.action(label, start)

    return text_box(style, after=after)


def list_box(style: int, *, check: bool = False) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        context.label("Sample &list:")
        cls = wx.CheckListBox if check else wx.ListBox
        box = cls(context.parent, choices=ROWS, style=style)
        box.SetMinSize((-1, box.GetCharHeight() * 9))
        box.SetSelection(0)
        return context.add(box, grow=True)

    return build


def list_ctrl(style: int, *, virtual: bool = False) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        context.label("Sample &list:")
        if virtual:

            class Virtual(wx.ListCtrl):
                def OnGetItemText(self, item: int, column: int) -> str:  # noqa: N802
                    return ROWS[item % len(ROWS)].split(", ")[column]

            ctrl: wx.ListCtrl = Virtual(context.parent, style=style | wx.LC_VIRTUAL)
        else:
            ctrl = wx.ListCtrl(context.parent, style=style)
        for index, title in enumerate(("Place", "Sky", "Temperature")):
            ctrl.InsertColumn(index, title, width=ctrl.FromDIP(170))
        if virtual:
            ctrl.SetItemCount(len(ROWS))
        else:
            for row in ROWS:
                cells = row.split(", ")
                item = ctrl.InsertItem(ctrl.GetItemCount(), cells[0])
                ctrl.SetItem(item, 1, cells[1])
                ctrl.SetItem(item, 2, cells[2])
        ctrl.SetMinSize((-1, ctrl.GetCharHeight() * 10))
        ctrl.SetItemState(
            0,
            wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED,
            wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED,
        )
        return context.add(ctrl, grow=True)

    return build


def tree(style: int) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        context.label("Sample t&ree:")
        ctrl = wx.TreeCtrl(context.parent, style=style)
        root = ctrl.AddRoot("Places")
        first = None
        for state, cities in (
            ("Arizona", ("Phoenix", "Tucson", "Flagstaff")),
            ("Colorado", ("Denver", "Boulder")),
            ("Texas", ("Austin", "Houston", "El Paso")),
        ):
            branch = ctrl.AppendItem(root, state)
            first = first or branch
            for city in cities:
                ctrl.AppendItem(branch, f"{city}, sunny")
        if not style & wx.TR_HIDE_ROOT:
            ctrl.Expand(root)
            ctrl.SelectItem(root)
        elif first is not None:
            ctrl.SelectItem(first)
        ctrl.SetMinSize((-1, ctrl.GetCharHeight() * 10))
        return context.add(ctrl, grow=True)

    return build


def simple(
    make: Callable[[BuildContext], wx.Window], label: str = ""
) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        if label:
            context.label(label)
        return context.add(make(context))

    return build


def grouped(build: Callable[[BuildContext], Any], *, inside: bool) -> Callable[[BuildContext], Any]:
    def wrapped(context: BuildContext) -> Any:
        context.group_box("Sample group", inside=inside)
        # wx logs a complaint for every control placed beside its box rather
        # than inside it; in a windowed build that would surface as a dialog.
        quiet = None if inside else wx.LogNull()
        try:
            return build(context)
        finally:
            del quiet

    return wrapped


GROUP_NOTE = (
    "This sample sits in a group box called Sample group. Version 1.0.0 of this tool "
    "put every sample in one, and the braille cursor then stayed on the label. Compare "
    "this step with the same control outside a group box.\n"
)


# ---------------------------------------------------------------- scenarios


def _line(id_: str, title: str, what: str, style: int, **extra: Any) -> Scenario:
    value = extra.pop("value", "The quick brown fox jumps over the lazy dog near 42 Elm Street.")
    steps = extra.pop("steps", LINE_STEPS)
    expect = extra.pop(
        "expect",
        "speech reads each character or word you move to, and the display shows the "
        "whole field with its cursor under the same character.",
    )
    return Scenario(
        id=id_,
        group=G_LINE,
        title=title,
        what=what,
        steps=steps,
        expect=expect,
        build=text_box(style, value=value),
        **extra,
    )


def _multi(
    id_: str, title: str, what: str, style: int, *, editable: bool = False, **extra: Any
) -> Scenario:
    steps = extra.pop("steps", TEXT_STEPS + (EDIT_EXTRA if editable else "") + READ_LINE_TIP)
    expect = extra.pop("expect", TEXT_EXPECT)
    builder = extra.pop("build", None) or text_box(style, value=extra.pop("value", None))
    return Scenario(
        id=id_,
        group=G_MULTI,
        title=title,
        what=what,
        steps=steps,
        expect=expect,
        build=builder,
        **extra,
    )


def _flash(
    id_: str,
    title: str,
    what: str,
    method: str,
    style: int,
    *,
    readers: tuple[str, ...] = (),
    core: bool = False,
    repeat: int = 1,
) -> Scenario:
    if repeat == 1:
        steps = (
            "This step finds out what a spoken message does to your braille display "
            "while you are reading.\n"
            "1. Press Tab to move to the sample text and press Down Arrow five times. "
            "You are on line 6. Check the display shows line 6.\n"
            "2. Press Alt+M (Send the message in 5 seconds). Focus goes back to the "
            "sample text by itself.\n"
            "3. Now keep your hands still for 15 seconds. Listen for the message and "
            "watch the display.\n"
            "4. If the display still shows the message after 15 seconds, press Down "
            "Arrow once. Does the display show line 7?\n"
            "5. If it still shows the message, press a cursor routing key or a panning "
            "key on the display. Does line 7 come back?\n"
            "Then answer all three questions. The message is: " + MESSAGE
        )
    else:
        steps = (
            "This step copies an app that refreshes by itself while you read.\n"
            "1. Press Tab to move to the sample text and press Down Arrow five times.\n"
            f"2. Press Alt+M. The same message is sent {repeat} times, 5 seconds apart, "
            "starting in 5 seconds. Focus goes back to the sample text.\n"
            "3. While the messages arrive, keep reading: press Down Arrow once every "
            "two or three seconds for half a minute.\n"
            "4. Notice whether each line you move to appears on the display, or whether "
            "the message keeps taking the display away.\n"
            "Then answer all three questions. The message is: " + MESSAGE
        )
    return Scenario(
        id=id_,
        group=G_FLASH,
        title=title,
        what=what,
        steps=steps,
        readers=readers,
        core=core,
        after_message=True,
        expect=(
            "you hear the message once; the display shows it briefly as a flash message "
            "and then returns to your line by itself, or never leaves your line."
        ),
        build=message_text(style, method, repeat=repeat),
    )


PLAIN_RO = wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP
RICH_RO = wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2 | wx.TE_WORDWRAP
PLAIN_EDIT = wx.TE_MULTILINE | wx.TE_WORDWRAP
RICH_EDIT = wx.TE_MULTILINE | wx.TE_RICH2 | wx.TE_WORDWRAP
NOWRAP = wx.TE_DONTWRAP | wx.HSCROLL


def _formatted(context: BuildContext, box: wx.TextCtrl) -> None:
    """Bold line 3 and enlarge line 5, the way a formatted document has them."""
    bold = wx.TextAttr()
    bold.SetFontWeight(wx.FONTWEIGHT_BOLD)
    big = wx.TextAttr()
    big.SetFontSize(18)
    start3 = box.XYToPosition(0, 2)
    start5 = box.XYToPosition(0, 4)
    box.SetStyle(start3, start3 + box.GetLineLength(2), bold)
    box.SetStyle(start5, start5 + box.GetLineLength(4), big)
    context.facts["formatting"] = "line 3 bold, line 5 18 point"


def _selection_steps() -> str:
    return (
        "1. Press Tab to move to the sample text.\n"
        "2. Press Down Arrow twice. You are on line 3.\n"
        "3. Hold Shift and press Down Arrow twice. Lines 3 and 4 are selected.\n"
        "4. Ask your screen reader to read the selection: JAWS is Insert+Shift+Down "
        "Arrow, NVDA is NVDA+Shift+Up Arrow.\n"
        "5. Press Shift+Up Arrow once to shrink the selection to line 3.\n"
        "Check that speech says what was selected or unselected, and that the display "
        "marks the selected text (usually dots 7 and 8 under it)."
    )


def standard_scenarios() -> list[Scenario]:
    s: list[Scenario] = []

    # ---- single-line text ----------------------------------------------------
    s.append(
        _line("T01", "Single-line edit box", "wx.TextCtrl, no style flags (EDIT)", 0, core=True)
    )
    s.append(
        _line(
            "T02",
            "Single-line read-only box",
            "wx.TextCtrl TE_READONLY (EDIT)",
            wx.TE_READONLY,
            steps=(
                "1. Press Tab once from the instructions. The toolkit leaves a read-only "
                "single-line box out of the Tab order, so focus is expected to skip the "
                "sample and land on the Speech question. Say in Notes whether it did.\n"
                "2. Press Shift+F6 to put focus in the sample.\n"
                "3. Press Right Arrow five times, then Ctrl+Right Arrow three times, then "
                "End, then Home.\n"
                "Check that speech reads what you move to and that the display cursor follows."
            ),
        )
    )
    s.append(
        _line(
            "T03",
            "Password box",
            "wx.TextCtrl TE_PASSWORD (EDIT)",
            wx.TE_PASSWORD,
            value="secret42",
            steps=(
                "1. Press Tab to move to the sample field. It holds eight hidden characters.\n"
                "2. Press Home, then Right Arrow three times, then End.\n"
                "3. Type the letter a.\n"
                "Check that neither speech nor the display ever reveals the characters."
            ),
            expect="speech says star or password for each character; the display shows "
            "eight or nine identical cells, never the real letters.",
        )
    )
    s.append(
        _line(
            "T04",
            "Single-line edit box that handles Enter",
            "wx.TextCtrl TE_PROCESS_ENTER (EDIT)",
            wx.TE_PROCESS_ENTER,
            steps=LINE_STEPS
            + "\n3. Press Enter. Nothing should happen and no error sound should play.",
        )
    )
    s.append(
        _line(
            "T05",
            "Single-line edit box holding a very long value",
            "wx.TextCtrl, 400 characters (EDIT)",
            0,
            value=" ".join(f"word{n}" for n in range(1, 61)),
            steps=(
                "1. Press Tab to move to the sample field. It holds sixty words: word1, "
                "word2, and so on to word60.\n"
                "2. Press Ctrl+Right Arrow twenty times. You should be on word21.\n"
                "3. Press End. Then pan the display left and right.\n"
                "Check that the display scrolls along the field with you and that panning works."
            ),
            expect="the display always shows the part of the field around the cursor.",
        )
    )

    def empty_hint(context: BuildContext) -> wx.Window:
        box = wx.TextCtrl(context.parent)
        box.SetHint("City, state or ZIP code")
        box.SetMinSize((box.GetCharWidth() * 60, -1))
        return box

    s.append(
        Scenario(
            id="T06",
            group=G_LINE,
            title="Empty edit box with a hint",
            what="wx.TextCtrl with SetHint (EDIT, cue banner)",
            steps=(
                "1. Press Tab to move to the sample field. It is empty and shows a grey "
                "hint: City, state or ZIP code.\n"
                "2. Type abc. Then press Backspace three times.\n"
                "Check what speech and the display give for the empty field, and that "
                "typing replaces the hint."
            ),
            expect="the field is announced as an empty edit box, with or without the hint; "
            "the display shows the label, not leftover text.",
            build=simple(empty_hint, "Sample &text:"),
        )
    )

    def search(context: BuildContext) -> wx.Window:
        ctrl = wx.SearchCtrl(context.parent, value="rain")
        ctrl.ShowCancelButton(True)
        ctrl.SetMinSize((ctrl.GetCharWidth() * 50, -1))
        return ctrl

    s.append(
        Scenario(
            id="T07",
            group=G_LINE,
            title="Search box",
            what="wx.SearchCtrl with a cancel button",
            steps=LINE_STEPS.replace("sample field", "sample search box")
            + "\n3. Type the word snow after the existing text.",
            expect="it behaves like an edit box: characters and words are spoken and the "
            "display cursor follows.",
            build=simple(search, "Sample &text:"),
        )
    )

    def spin(context: BuildContext) -> wx.Window:
        return wx.SpinCtrl(context.parent, min=0, max=100, initial=50)

    def spin_double(context: BuildContext) -> wx.Window:
        return wx.SpinCtrlDouble(context.parent, min=0.0, max=100.0, initial=2.5, inc=0.5)

    spin_steps = (
        "1. Press Tab to move to the sample number box. It holds {start}.\n"
        "2. Press Up Arrow three times, then Down Arrow once.\n"
        "3. Press Home, then type 7 in front of the number.\n"
        "Check that each new value is spoken and that the display shows the new value "
        "each time, not the old one."
    )
    s.append(
        Scenario(
            id="T08",
            group=G_LINE,
            title="Number box with arrows",
            what="wx.SpinCtrl 0 to 100",
            steps=spin_steps.format(start="50"),
            core=True,
            expect="Up Arrow three times gives 51, 52, 53; Down Arrow gives 52; speech and "
            "the display both change every time.",
            build=simple(spin, "Sample &text:"),
        )
    )
    s.append(
        Scenario(
            id="T09",
            group=G_LINE,
            title="Decimal number box with arrows",
            what="wx.SpinCtrlDouble 0 to 100 step 0.5",
            steps=spin_steps.format(start="2.5"),
            expect="Up Arrow three times gives 3, 3.5, 4; Down Arrow gives 3.5.",
            build=simple(spin_double, "Sample &text:"),
        )
    )
    s.append(
        _line(
            "T10",
            "Home in a single-line box, compared with Windows",
            "wx.TextCtrl (EDIT), then the Windows Run box",
            0,
            steps=(
                "1. Press Shift+F6 to go into the sample, then End, then Home. Note where "
                "the braille cursor is: on the T of The, or on the S of the label Sample "
                "text.\n"
                "2. Press Windows+R to open the Windows Run box. Type: the quick brown fox. "
                "Press Home and note where the braille cursor is the same way, either on "
                "the t of the, or on the first letter of the label Open. Press Escape to "
                "close the Run box and come back here.\n"
                "3. Only if you know how: switch JAWS braille from Structured to Line mode, "
                "do step 1 again, then switch back.\n"
                "Write what you found in Notes, for example: here S, Run box t, Line mode T."
            ),
            expect=(
                "After Home the cursor sits on the first letter of the text, not of the "
                "label. If the Run box does the same as the sample, it is how JAWS shows "
                "single-line boxes, not something QUILL does."
            ),
        )
    )

    # ---- the same controls inside a group box ---------------------------------
    line_value = "The quick brown fox jumps over the lazy dog near 42 Elm Street."
    for id_, title, what, style, inside, core in (
        ("G01", "Single-line edit box, inside a group box", "wx.TextCtrl (EDIT)", 0, True, True),
        (
            "G02",
            "Single-line edit box, group box drawn round it",
            "wx.TextCtrl (EDIT)",
            0,
            False,
            False,
        ),
        (
            "G03",
            "Multi-line read-only box, plain, inside a group box",
            "PLAIN_RO (EDIT)",
            PLAIN_RO,
            True,
            False,
        ),
        (
            "G04",
            "Multi-line read-only box, RichEdit, inside a group box",
            "RICH_RO (RICHEDIT50W)",
            RICH_RO,
            True,
            True,
        ),
        (
            "G05",
            "Multi-line read-only box, RichEdit, group box drawn round it",
            "RICH_RO (RICHEDIT50W)",
            RICH_RO,
            False,
            False,
        ),
    ):
        multi = bool(style & wx.TE_MULTILINE)
        s.append(
            Scenario(
                id=id_,
                group=G_GROUP,
                title=title,
                what=what + (", child of wx.StaticBox" if inside else ", sibling of wx.StaticBox"),
                steps=GROUP_NOTE + (TEXT_STEPS + READ_LINE_TIP if multi else LINE_STEPS),
                core=core,
                expect=TEXT_EXPECT
                if multi
                else "the display shows the field with its cursor under the character "
                "speech just read, exactly as in the step without a group box.",
                build=grouped(text_box(style, value=None if multi else line_value), inside=inside),
            )
        )

    # ---- multi-line text -----------------------------------------------------
    s.append(
        _multi(
            "M01",
            "Multi-line edit box, plain",
            "TE_MULTILINE|TE_WORDWRAP (EDIT)",
            PLAIN_EDIT,
            editable=True,
            core=True,
        )
    )
    s.append(
        _multi(
            "M02",
            "Multi-line read-only box, plain (the family default)",
            "TE_MULTILINE|TE_READONLY|TE_WORDWRAP (EDIT)",
            PLAIN_RO,
            core=True,
        )
    )
    s.append(
        _multi(
            "M03",
            "Multi-line read-only box, plain, no wrapping",
            "TE_MULTILINE|TE_READONLY|TE_DONTWRAP|HSCROLL (EDIT)",
            wx.TE_MULTILINE | wx.TE_READONLY | NOWRAP,
        )
    )
    s.append(
        _multi(
            "M04",
            "Multi-line read-only box, RichEdit (Quill Weather today)",
            "TE_MULTILINE|TE_READONLY|TE_RICH2|TE_WORDWRAP (RICHEDIT50W)",
            RICH_RO,
            core=True,
        )
    )
    s.append(
        _multi(
            "M05",
            "Multi-line edit box, RichEdit",
            "TE_MULTILINE|TE_RICH2|TE_WORDWRAP (RICHEDIT50W)",
            RICH_EDIT,
            editable=True,
            core=True,
        )
    )
    s.append(
        _multi(
            "M06",
            "Multi-line read-only box, RichEdit with links",
            "TE_MULTILINE|TE_READONLY|TE_RICH2|TE_WORDWRAP|TE_AUTO_URL",
            RICH_RO | wx.TE_AUTO_URL,
            steps=TEXT_STEPS
            + "\n5. Move to line 12, which holds a web address, and move across it with "
            "Ctrl+Right Arrow. Note whether speech or the display marks it as a link."
            + READ_LINE_TIP,
        )
    )
    s.append(
        _multi(
            "M07",
            "Multi-line read-only box, RichEdit, no wrapping",
            "TE_MULTILINE|TE_READONLY|TE_RICH2|TE_DONTWRAP|HSCROLL",
            wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2 | NOWRAP,
        )
    )
    s.append(
        _multi(
            "M08",
            "Multi-line edit box, RichEdit, no wrapping",
            "TE_MULTILINE|TE_RICH2|TE_DONTWRAP|HSCROLL",
            wx.TE_MULTILINE | wx.TE_RICH2 | NOWRAP,
            editable=True,
        )
    )
    s.append(
        _multi(
            "M09",
            "Multi-line read-only box, old RichEdit",
            "TE_MULTILINE|TE_READONLY|TE_RICH|TE_WORDWRAP",
            wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH | wx.TE_WORDWRAP,
        )
    )
    s.append(
        _multi(
            "M10",
            "Multi-line read-only box, plain, no scroll bar",
            "TE_MULTILINE|TE_READONLY|TE_WORDWRAP|TE_NO_VSCROLL (EDIT)",
            PLAIN_RO | wx.TE_NO_VSCROLL,
        )
    )
    s.append(
        _multi(
            "M11",
            "Multi-line edit box where Tab types a tab",
            "TE_MULTILINE|TE_WORDWRAP|TE_PROCESS_TAB (EDIT)",
            PLAIN_EDIT | wx.TE_PROCESS_TAB,
            steps=(
                "In this box the Tab key types a tab instead of leaving. To leave it, "
                "press F6, which jumps to the questions.\n"
                + TEXT_STEPS
                + "\n5. Press Tab once inside the box. Check that speech says tab and "
                "that you are still in the box." + READ_LINE_TIP
            ),
        )
    )
    s.append(
        _multi(
            "M12",
            "Multi-line read-only box, RichEdit, selection always shown",
            "TE_MULTILINE|TE_READONLY|TE_RICH2|TE_WORDWRAP|TE_NOHIDESEL",
            RICH_RO | wx.TE_NOHIDESEL,
        )
    )
    s.append(
        _multi(
            "M13",
            "Multi-line read-only box, plain, best wrap",
            "TE_MULTILINE|TE_READONLY|TE_BESTWRAP (EDIT)",
            wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_BESTWRAP,
        )
    )
    long_steps = (
        "This box holds 3,000 lines.\n"
        "1. Press Tab to move to the sample text.\n"
        "2. Press Page Down ten times, then Down Arrow three times.\n"
        "3. Press Ctrl+End. You should be on line 3000. Press Up Arrow twice.\n"
        "4. Press Ctrl+Home.\n"
        "Check that speech and the display keep up with no long pause, and that the "
        "line numbers are right at the very end." + READ_LINE_TIP
    )
    long_expect = "line 3000 is reachable and correct; nothing is cut off; no long pause."
    s.append(
        _multi(
            "M14",
            "Very long read-only text, plain",
            "TE_MULTILINE|TE_READONLY|TE_WORDWRAP, 3000 lines (EDIT)",
            PLAIN_RO,
            value=sample_text(3000),
            steps=long_steps,
            expect=long_expect,
        )
    )
    s.append(
        _multi(
            "M15",
            "Very long read-only text, RichEdit",
            "TE_MULTILINE|TE_READONLY|TE_RICH2|TE_WORDWRAP, 3000 lines",
            RICH_RO,
            value=sample_text(3000),
            steps=long_steps,
            expect=long_expect,
        )
    )
    sel_expect = "speech names the selected lines; the display marks exactly the selected text."
    s.append(
        _multi(
            "M16",
            "Selecting text, plain read-only box",
            "TE_MULTILINE|TE_READONLY|TE_WORDWRAP (EDIT), Shift+arrows",
            PLAIN_RO,
            steps=_selection_steps(),
            expect=sel_expect,
        )
    )
    s.append(
        _multi(
            "M17",
            "Selecting text, RichEdit read-only box",
            "TE_MULTILINE|TE_READONLY|TE_RICH2|TE_WORDWRAP, Shift+arrows",
            RICH_RO,
            steps=_selection_steps(),
            expect=sel_expect,
        )
    )
    s.append(
        _multi(
            "M18",
            "RichEdit edit box with formatted text",
            "TE_MULTILINE|TE_RICH2|TE_WORDWRAP, line 3 bold, line 5 large",
            RICH_EDIT,
            build=text_box(RICH_EDIT, after=_formatted),
            editable=True,
            steps=TEXT_STEPS
            + "\n5. Move to line 3, which is bold, and line 5, which is large. Ask your "
            "screen reader for the font: JAWS is Insert+F, NVDA is NVDA+F." + READ_LINE_TIP,
        )
    )
    s.append(
        _multi(
            "M19",
            "Reading continuously (say all)",
            "TE_MULTILINE|TE_READONLY|TE_WORDWRAP (EDIT), say all",
            PLAIN_RO,
            steps=(
                "1. Press Tab to move to the sample text and press Ctrl+Home.\n"
                "2. Start continuous reading: JAWS is Insert+Down Arrow, NVDA is "
                "NVDA+Down Arrow, Narrator is Narrator+R.\n"
                "3. Let it read about five lines, then press Ctrl to stop.\n"
                "Check that the display moved along with the speech, and that it shows "
                "the line where reading stopped."
            ),
            expect="the display follows the line being spoken and stops where speech stopped.",
        )
    )
    s.append(
        _multi(
            "M20",
            "Reading continuously (say all), RichEdit",
            "TE_MULTILINE|TE_READONLY|TE_RICH2|TE_WORDWRAP, say all",
            RICH_RO,
            steps=(
                "1. Press Tab to move to the sample text and press Ctrl+Home.\n"
                "2. Start continuous reading: JAWS is Insert+Down Arrow, NVDA is "
                "NVDA+Down Arrow, Narrator is Narrator+R.\n"
                "3. Let it read about five lines, then press Ctrl to stop.\n"
                "Check that the display moved along with the speech, and that it shows "
                "the line where reading stopped."
            ),
            expect="the display follows the line being spoken and stops where speech stopped.",
        )
    )

    # ---- text that changes ---------------------------------------------------
    change_steps = (
        "This step copies a report that refreshes while you are reading it.\n"
        "1. Press Tab to move to the sample text and press Down Arrow five times. You "
        "are on line 6.\n"
        "2. Press Alt+C (Change the text in 5 seconds). Focus goes back to the sample "
        "text by itself.\n"
        "3. Keep your hands still for 10 seconds. Every line changes from Line to "
        "Updated line; the cursor stays where it was.\n"
        "4. Press Down Arrow once, then Up Arrow once.\n"
        "Check what the display showed at the moment of the change, and whether it "
        "shows the right line after you move."
    )
    change_expect = (
        "speech stays quiet at the change; the display shows Updated line 6 either at "
        "once or as soon as you move; it never jumps to line 1."
    )
    s.append(
        Scenario(
            id="D01",
            group=G_CHANGE,
            title="Text replaced while you read, plain box",
            what="EDIT read-only; SetValue then caret restored",
            steps=change_steps,
            expect=change_expect,
            core=True,
            build=changing_text(PLAIN_RO),
        )
    )
    s.append(
        Scenario(
            id="D02",
            group=G_CHANGE,
            title="Text replaced while you read, RichEdit box",
            what="RICHEDIT50W read-only; SetValue then caret restored",
            steps=change_steps,
            expect=change_expect,
            core=True,
            build=changing_text(RICH_RO),
        )
    )

    def label_change(context: BuildContext) -> wx.Window:
        status = wx.StaticText(context.parent, label="Status: waiting.")
        context.sizer.Add(status, 0, wx.ALL, 8)
        context.label("Sample &text:")
        box = wx.TextCtrl(context.parent, value=sample_text(), style=PLAIN_RO)
        box.SetMinSize((-1, box.GetCharHeight() * 8))
        context.add(box, grow=True)

        def change() -> None:
            context.refocus()
            context.later(5000, lambda: status.SetLabel("Status: updated just now."))

        context.action("&Change the status line in 5 seconds", change)
        return box

    s.append(
        Scenario(
            id="D03",
            group=G_CHANGE,
            title="A status line changes while you read",
            what="wx.StaticText SetLabel while focus is in a plain read-only box",
            steps=(
                "Above the sample text is a line that says Status: waiting.\n"
                "1. Press Tab to move to the sample text and press Down Arrow five times.\n"
                "2. Press Alt+C. Focus goes back to the sample text.\n"
                "3. Keep still for 10 seconds. The status line changes to Status: "
                "updated just now. Nothing is announced on purpose.\n"
                "Check that the display stayed on your line."
            ),
            expect="speech says nothing and the display stays on line 6.",
            build=label_change,
        )
    )

    def statusbar_change(context: BuildContext) -> wx.Window:
        context.label("Sample &text:")
        box = wx.TextCtrl(context.parent, value=sample_text(), style=PLAIN_RO)
        box.SetMinSize((-1, box.GetCharHeight() * 8))
        context.add(box, grow=True)

        def change() -> None:
            context.refocus()
            context.later(5000, lambda: context.host.SetStatusText("Weather checked just now", 1))

        context.action("&Change the status bar in 5 seconds", change)
        return box

    s.append(
        Scenario(
            id="D04",
            group=G_CHANGE,
            title="The status bar changes while you read",
            what="wx.StatusBar SetStatusText while focus is in a plain read-only box",
            steps=(
                "1. Press Tab to move to the sample text and press Down Arrow five times.\n"
                "2. Press Alt+C. Focus goes back to the sample text.\n"
                "3. Keep still for 10 seconds. The second part of the status bar at the "
                "bottom of the window changes to Weather checked just now.\n"
                "4. Read the status bar: JAWS is Insert+Page Down, NVDA is NVDA+End.\n"
                "Check that the display stayed on your line until you asked for the "
                "status bar, and that the status bar command gives the new text."
            ),
            expect="nothing is spoken at the change; the status bar command reads the new text.",
            build=statusbar_change,
        )
    )

    # ---- messages and flash messages ----------------------------------------
    s.append(
        _flash(
            "F01",
            "A QUILL message while reading, plain box",
            "QUILL AnnouncementEngine.announce (speech and braille) over EDIT",
            "quill",
            PLAIN_RO,
            core=True,
        )
    )
    s.append(
        _flash(
            "F02",
            "A QUILL message while reading, RichEdit box",
            "QUILL AnnouncementEngine.announce over RICHEDIT50W",
            "quill",
            RICH_RO,
            core=True,
        )
    )
    s.append(
        _flash(
            "F03",
            "A QUILL message four times while reading",
            "QUILL AnnouncementEngine.announce, 4 times 5 seconds apart, over EDIT",
            "quill",
            PLAIN_RO,
            core=True,
            repeat=4,
        )
    )
    s.append(
        _flash(
            "F04",
            "Prism bridge: speak and braille",
            "Prism backend speak() then braille()",
            "prism_speak_braille",
            PLAIN_RO,
            readers=("JAWS", "NVDA"),
        )
    )
    s.append(
        _flash(
            "F05",
            "Prism bridge: braille only",
            "Prism backend braille() with no speech",
            "prism_braille_only",
            PLAIN_RO,
            readers=("JAWS", "NVDA"),
        )
    )
    s.append(
        _flash(
            "F06",
            "Prism bridge: speech only",
            "Prism backend speak() with no braille",
            "prism_speak_only",
            PLAIN_RO,
            readers=("JAWS", "NVDA"),
        )
    )
    s.append(
        _flash(
            "F07",
            "accessible_output2 bridge: speak and braille",
            "accessible_output2 speak() then braille() (JAWS BrailleString, NVDA brailleMessage)",
            "ao2_speak_braille",
            PLAIN_RO,
            readers=("JAWS", "NVDA"),
        )
    )
    s.append(
        _flash(
            "F08",
            "JAWS BrailleString, sent directly",
            "FreedomSci.JawsApi RunFunction BrailleString",
            "jaws_braille_string",
            PLAIN_RO,
            readers=("JAWS",),
            core=True,
        )
    )
    s.append(
        _flash(
            "F09",
            "JAWS BrailleMessage (flash message), sent directly",
            "FreedomSci.JawsApi RunFunction BrailleMessage",
            "jaws_braille_message",
            PLAIN_RO,
            readers=("JAWS",),
            core=True,
        )
    )
    s.append(
        _flash(
            "F10",
            "JAWS SayString, speech only",
            "FreedomSci.JawsApi SayString, no braille call",
            "jaws_say_string",
            PLAIN_RO,
            readers=("JAWS",),
        )
    )
    s.append(
        _flash(
            "F11",
            "Windows notification message",
            "UIA notification event (Narrator's channel)",
            "uia_notification",
            PLAIN_RO,
            readers=("Narrator", "NVDA", "Other"),
        )
    )

    def list_with_message(context: BuildContext) -> wx.Window:
        context.label("Sample &list:")
        box = wx.ListBox(context.parent, choices=ROWS, style=wx.LB_SINGLE)
        box.SetMinSize((-1, box.GetCharHeight() * 9))
        box.SetSelection(0)
        context.add(box, grow=True)

        def start() -> None:
            context.refocus()
            context.later(5000, lambda: context.note(bridges.send("quill", MESSAGE)))

        context.action("Send the &message in 5 seconds", start)
        return box

    s.append(
        Scenario(
            id="F12",
            group=G_FLASH,
            title="A QUILL message while you are in a list",
            what="QUILL AnnouncementEngine.announce over wx.ListBox",
            steps=(
                "1. Press Tab to move to the sample list and press Down Arrow three "
                "times. You are on Denver.\n"
                "2. Press Alt+M. Focus goes back to the list by itself.\n"
                "3. Keep still for 15 seconds. Listen for the message and watch the display.\n"
                "4. If the display still shows the message, press Down Arrow once. Does "
                "it show El Paso?\n"
                "Then answer all three questions. The message is: " + MESSAGE
            ),
            after_message=True,
            expect="the message flashes and the display returns to Denver by itself.",
            build=list_with_message,
        )
    )

    # ---- lists, trees, drop-downs --------------------------------------------
    s.append(
        Scenario(
            id="L01",
            group=G_LIST,
            title="List box, one row at a time",
            what="wx.ListBox LB_SINGLE",
            steps=LIST_STEPS,
            expect=LIST_EXPECT,
            core=True,
            build=list_box(wx.LB_SINGLE),
        )
    )
    s.append(
        Scenario(
            id="L02",
            group=G_LIST,
            title="List box, several rows can be selected",
            what="wx.ListBox LB_EXTENDED",
            steps=LIST_STEPS
            + "\n4. Press Home. Hold Shift and press Down Arrow twice. Three rows are selected.\n"
            "5. Hold Ctrl and press Down Arrow twice, then Ctrl+Space to select that row too.",
            expect=LIST_EXPECT + " Selected and not selected are spoken and marked on the display.",
            build=list_box(wx.LB_EXTENDED),
        )
    )
    s.append(
        Scenario(
            id="L03",
            group=G_LIST,
            title="List box with check boxes",
            what="wx.CheckListBox",
            steps=LIST_STEPS
            + "\n4. Press Home, then Space to check Austin, then Space again to uncheck it.",
            expect=LIST_EXPECT + " Checked and not checked are spoken and shown on the display.",
            build=list_box(0, check=True),
        )
    )
    column_steps = (
        LIST_STEPS
        + "\n4. Read the columns of the current row one at a time, if your screen reader "
        "can: JAWS is Ctrl+Alt+Right Arrow or Insert+Ctrl+1, 2, 3; NVDA is Ctrl+Alt+Right Arrow.\n"
        "The three columns are Place, Sky and Temperature."
    )
    column_expect = LIST_EXPECT + " The display shows all three columns of the row."
    s.append(
        Scenario(
            id="L04",
            group=G_LIST,
            title="List with columns",
            what="wx.ListCtrl LC_REPORT|LC_SINGLE_SEL (SysListView32)",
            steps=column_steps,
            expect=column_expect,
            core=True,
            build=list_ctrl(wx.LC_REPORT | wx.LC_SINGLE_SEL),
        )
    )
    s.append(
        Scenario(
            id="L05",
            group=G_LIST,
            title="List with columns, several rows can be selected",
            what="wx.ListCtrl LC_REPORT",
            steps=column_steps,
            expect=column_expect,
            build=list_ctrl(wx.LC_REPORT),
        )
    )
    s.append(
        Scenario(
            id="L06",
            group=G_LIST,
            title="List with columns, virtual",
            what="wx.ListCtrl LC_REPORT|LC_SINGLE_SEL|LC_VIRTUAL",
            steps=column_steps,
            expect=column_expect,
            build=list_ctrl(wx.LC_REPORT | wx.LC_SINGLE_SEL, virtual=True),
        )
    )
    s.append(
        Scenario(
            id="L07",
            group=G_LIST,
            title="List with columns, no header row",
            what="wx.ListCtrl LC_REPORT|LC_SINGLE_SEL|LC_NO_HEADER",
            steps=column_steps,
            expect=column_expect,
            build=list_ctrl(wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.LC_NO_HEADER),
        )
    )
    s.append(
        Scenario(
            id="L08",
            group=G_LIST,
            title="List with columns and grid lines",
            what="wx.ListCtrl LC_REPORT|LC_SINGLE_SEL|LC_HRULES|LC_VRULES",
            steps=column_steps,
            expect=column_expect,
            build=list_ctrl(wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.LC_HRULES | wx.LC_VRULES),
        )
    )
    tree_steps = (
        "1. Press Tab to move to the sample tree.\n"
        "2. Press Down Arrow to reach Arizona. Press Right Arrow to open it, then Down "
        "Arrow twice. You are on Tucson.\n"
        "3. Press Left Arrow to go up to Arizona, and Left Arrow again to close it.\n"
        "4. Press End, then Home.\n"
        "Check that speech gives the name, the level and open or closed, and that the "
        "display shows the name with the same information."
    )
    tree_expect = (
        "each move is spoken with its level and state, and the display shows the current item."
    )
    s.append(
        Scenario(
            id="L09",
            group=G_LIST,
            title="Tree",
            what="wx.TreeCtrl TR_DEFAULT_STYLE (SysTreeView32)",
            steps=tree_steps,
            expect=tree_expect,
            core=True,
            build=tree(wx.TR_DEFAULT_STYLE),
        )
    )
    s.append(
        Scenario(
            id="L10",
            group=G_LIST,
            title="Tree with a hidden root",
            what="wx.TreeCtrl TR_HIDE_ROOT|TR_HAS_BUTTONS|TR_LINES_AT_ROOT",
            steps=tree_steps.replace("Press Down Arrow to reach Arizona.", "You start on Arizona."),
            expect=tree_expect,
            build=tree(wx.TR_HIDE_ROOT | wx.TR_HAS_BUTTONS | wx.TR_LINES_AT_ROOT),
        )
    )
    drop_steps = (
        "1. Press Tab to move to the sample drop-down. It shows Austin.\n"
        "2. Press Down Arrow five times, then Up Arrow twice. You are on Denver.\n"
        "3. Press Alt+Down Arrow to open the list, Down Arrow twice, then Enter.\n"
        "Check that every new value is spoken and that the display shows the new value "
        "each time."
    )
    drop_expect = "each arrow press speaks the new value and the display changes to it."

    def choice(context: BuildContext) -> wx.Window:
        ctrl = wx.Choice(context.parent, choices=ROWS)
        ctrl.SetSelection(0)
        return ctrl

    def combo_readonly(context: BuildContext) -> wx.Window:
        return wx.ComboBox(context.parent, value=ROWS[0], choices=ROWS, style=wx.CB_READONLY)

    def combo_edit(context: BuildContext) -> wx.Window:
        return wx.ComboBox(context.parent, value=ROWS[0], choices=ROWS, style=wx.CB_DROPDOWN)

    s.append(
        Scenario(
            id="L11",
            group=G_LIST,
            title="Drop-down list",
            what="wx.Choice (ComboBox, drop-down list)",
            steps=drop_steps,
            expect=drop_expect,
            core=True,
            build=simple(choice, "Sample &list:"),
        )
    )
    s.append(
        Scenario(
            id="L12",
            group=G_LIST,
            title="Read-only combo box",
            what="wx.ComboBox CB_READONLY",
            steps=drop_steps,
            expect=drop_expect,
            build=simple(combo_readonly, "Sample &list:"),
        )
    )
    s.append(
        Scenario(
            id="L13",
            group=G_LIST,
            title="Combo box you can type in",
            what="wx.ComboBox CB_DROPDOWN",
            steps=drop_steps + "\n4. Press Home, then Right Arrow five times, then type xyz.\n"
            "Check that the typed letters are spoken and the display cursor follows.",
            expect=drop_expect + " Typing behaves like an edit box.",
            build=simple(combo_edit, "Sample &list:"),
        )
    )

    def refilled_list(context: BuildContext) -> wx.Window:
        context.label("Sample &list:")
        box = wx.ListBox(context.parent, choices=ROWS, style=wx.LB_SINGLE)
        box.SetMinSize((-1, box.GetCharHeight() * 9))
        box.SetSelection(0)
        context.add(box, grow=True)

        def change() -> None:
            context.refocus()

            def apply() -> None:
                keep = box.GetSelection()
                box.Set([row.replace("degrees", "degrees, updated") for row in ROWS])
                if keep >= 0:
                    box.SetSelection(keep)
                context.note("list refilled with Set(), selection restored")

            context.later(5000, apply)

        context.action("&Change every row in 5 seconds", change)
        return box

    s.append(
        Scenario(
            id="L14",
            group=G_LIST,
            title="List rows replaced while you are in the list",
            what="wx.ListBox.Set() then SetSelection, while focused",
            steps=(
                "1. Press Tab to move to the sample list and press Down Arrow three "
                "times. You are on Denver.\n"
                "2. Press Alt+C. Focus goes back to the list.\n"
                "3. Keep still for 10 seconds. Every row gains the word updated.\n"
                "4. Press Down Arrow once, then Up Arrow once.\n"
                "Check whether the row was read again at the change, and what the "
                "display showed."
            ),
            expect="you stay on Denver; the display shows the updated Denver row; the row "
            "is not read out again unasked, or is read once.",
            build=refilled_list,
        )
    )

    # ---- other controls ------------------------------------------------------
    def check(context: BuildContext) -> wx.Window:
        return wx.CheckBox(context.parent, label="Sample chec&k box: play a sound for alerts")

    s.append(
        Scenario(
            id="C01",
            group=G_OTHER,
            title="Check box",
            what="wx.CheckBox",
            core=True,
            steps=(
                "1. Press Tab to move to the sample check box.\n"
                "2. Press Space to check it, and Space again to uncheck it.\n"
                "Check that checked and not checked are spoken each time and that the "
                "display shows the new state each time."
            ),
            expect="every Space press changes the state in speech and on the display.",
            build=simple(check),
        )
    )

    def radios(context: BuildContext) -> wx.Window:
        first = wx.RadioButton(context.parent, label="Sample option: Fahrenheit", style=wx.RB_GROUP)
        context.add(first)
        for text in ("Sample option: Celsius", "Sample option: Kelvin"):
            context.add(wx.RadioButton(context.parent, label=text))
        first.SetValue(True)
        return first

    s.append(
        Scenario(
            id="C02",
            group=G_OTHER,
            title="Radio buttons",
            what="three wx.RadioButton, RB_GROUP",
            steps=(
                "1. Press Tab to move to the sample options. Fahrenheit is chosen.\n"
                "2. Press Down Arrow twice, then Up Arrow once. You are on Celsius.\n"
                "Check that each option is spoken with its position, such as 2 of 3, "
                "and that the display shows the chosen option."
            ),
            expect="each arrow press speaks the new option and the display shows it as selected.",
            build=radios,
        )
    )

    def button_pair(context: BuildContext) -> wx.Window:
        count = {"n": 0}
        result = wx.StaticText(context.parent, label="Pressed 0 times.")
        button = wx.Button(context.parent, label="Sample button: &Refresh")

        def press(_event: wx.Event) -> None:
            count["n"] += 1
            result.SetLabel(f"Pressed {count['n']} times.")

        button.Bind(wx.EVT_BUTTON, press)
        context.add(button)
        context.sizer.Add(result, 0, wx.ALL, 8)
        toggle = wx.ToggleButton(context.parent, label="Sample toggle: Mut&e")
        context.add(toggle)
        return button

    s.append(
        Scenario(
            id="C03",
            group=G_OTHER,
            title="Button and toggle button",
            what="wx.Button and wx.ToggleButton",
            steps=(
                "1. Press Tab to move to the Refresh button. Press Space.\n"
                "2. Press Tab to move to the Mute toggle button. Press Space twice.\n"
                "Check that both are named and typed correctly, and that pressed and "
                "not pressed are spoken and shown on the display for the toggle."
            ),
            expect="Refresh is a button; Mute says pressed, then not pressed, and the "
            "display shows each state.",
            build=button_pair,
        )
    )

    def slider(context: BuildContext) -> wx.Window:
        ctrl = wx.Slider(context.parent, value=50, minValue=0, maxValue=100, style=wx.SL_HORIZONTAL)
        ctrl.SetMinSize((ctrl.FromDIP(300), -1))
        return ctrl

    s.append(
        Scenario(
            id="C04",
            group=G_OTHER,
            title="Slider",
            what="wx.Slider SL_HORIZONTAL 0 to 100",
            steps=(
                "1. Press Tab to move to the sample slider. It is at 50.\n"
                "2. Press Right Arrow three times, Left Arrow once, Page Up once, then "
                "End, then Home.\n"
                "Check that each new value is spoken and shown on the display."
            ),
            expect="every key speaks the new value and the display shows the same number.",
            build=simple(slider, "Sample s&lider, volume:"),
        )
    )

    def gauge(context: BuildContext) -> wx.Window:
        bar = wx.Gauge(context.parent, range=100)
        bar.SetMinSize((bar.FromDIP(300), -1))
        start = wx.Button(context.parent, label="Start the sample &download")
        context.add(start)
        context.sizer.Add(bar, 0, wx.ALL, 8)

        def run(_event: wx.Event) -> None:
            for step in range(1, 11):
                context.later(step * 600, lambda value=step * 10: bar.SetValue(value))

        start.Bind(wx.EVT_BUTTON, run)
        return start

    s.append(
        Scenario(
            id="C05",
            group=G_OTHER,
            title="Progress bar",
            what="wx.Gauge filled over 6 seconds",
            steps=(
                "1. Press Tab to move to the Start the sample download button and press Space.\n"
                "2. Stay on the button for 8 seconds while the progress bar fills.\n"
                "Note whether you hear beeps or percentages, and what the display shows. "
                "There is no wrong answer; describe it in Notes."
            ),
            expect="your screen reader's usual progress-bar behaviour; the display stays "
            "on the button unless you asked for progress in braille.",
            build=gauge,
        )
    )

    def notebook(context: BuildContext) -> wx.Window:
        book = wx.Notebook(context.parent)
        for title in ("Today", "Tomorrow", "This week"):
            panel = wx.Panel(book)
            inner = wx.BoxSizer(wx.VERTICAL)
            inner.Add(wx.StaticText(panel, label=f"Forecast for {title.lower()}:"), 0, wx.ALL, 6)
            inner.Add(
                wx.TextCtrl(panel, value=f"{title}: sunny, 72 degrees."), 0, wx.EXPAND | wx.ALL, 6
            )
            panel.SetSizer(inner)
            book.AddPage(panel, title)
        book.SetMinSize((-1, book.FromDIP(140)))
        context.sizer.Add(book, 0, wx.EXPAND | wx.ALL, 8)
        context.focus_target = book
        context.watch(book)
        return book

    s.append(
        Scenario(
            id="C06",
            group=G_OTHER,
            title="Tabs",
            what="wx.Notebook with three pages",
            steps=(
                "1. Press Tab to move to the sample tabs. Today is selected.\n"
                "2. Press Right Arrow twice, then Left Arrow once. You are on Tomorrow.\n"
                "3. Press Tab to go into the page, then Ctrl+Tab to switch page from inside.\n"
                "Check that each tab is spoken with its position, and that the display "
                "shows the tab name and then the field inside the page."
            ),
            expect="each tab is named with its position; inside the page the box reads normally.",
            build=notebook,
        )
    )

    def link(context: BuildContext) -> wx.Window:
        return wx.adv.HyperlinkCtrl(
            context.parent, label="Sample link: National Weather Service", url="about:blank"
        )

    s.append(
        Scenario(
            id="C07",
            group=G_OTHER,
            title="Link",
            what="wx.adv.HyperlinkCtrl",
            steps=(
                "1. Press Tab to move to the sample link. Do not press Enter.\n"
                "Check that it is spoken as a link with its name, and that the display "
                "shows the name and marks it as a link."
            ),
            expect="named and typed as a link in speech and on the display.",
            build=simple(link),
        )
    )

    def picker(context: BuildContext) -> wx.Window:
        return wx.DirPickerCtrl(
            context.parent, path="C:\\Users\\Public", style=wx.DIRP_USE_TEXTCTRL
        )

    s.append(
        Scenario(
            id="C08",
            group=G_OTHER,
            title="Folder picker",
            what="wx.DirPickerCtrl DIRP_USE_TEXTCTRL",
            steps=(
                "1. Press Tab to move to the sample folder box. It holds a folder path.\n"
                "2. Press Home, then Ctrl+Right Arrow twice.\n"
                "3. Press Tab to reach its Browse button. Do not press it.\n"
                "Check that the path box and the Browse button are both named, and that "
                "the display cursor follows in the path box."
            ),
            expect="the path reads like an edit box and Browse is a named button.",
            build=simple(picker, "Sample &text, save folder:"),
        )
    )

    def pane(context: BuildContext) -> wx.Window:
        ctrl = wx.CollapsiblePane(context.parent, label="Sample section: More options")
        inner = ctrl.GetPane()
        box = wx.BoxSizer(wx.VERTICAL)
        box.Add(wx.CheckBox(inner, label="Sample option inside the section"), 0, wx.ALL, 6)
        inner.SetSizer(box)
        ctrl.Bind(wx.EVT_COLLAPSIBLEPANE_CHANGED, lambda _e: context.host.page.FitInside())
        return ctrl

    s.append(
        Scenario(
            id="C09",
            group=G_OTHER,
            title="Section that opens and closes",
            what="wx.CollapsiblePane",
            steps=(
                "1. Press Tab to move to the sample section. It is closed.\n"
                "2. Press Space to open it, Tab to reach the option inside, Shift+Tab "
                "back, and Space to close it.\n"
                "Check that open and closed are spoken and shown on the display."
            ),
            expect="expanded and collapsed are spoken and brailled each time.",
            build=simple(pane),
        )
    )

    def static_only(context: BuildContext) -> wx.Window:
        text = wx.StaticText(
            context.parent,
            label="Sample note: weather alerts are checked every ten minutes.\n"
            "Second line of the note: the last check was at 5:40 PM.",
        )
        context.sizer.Add(text, 0, wx.ALL, 8)
        button = wx.Button(context.parent, label="Sample button beside the note")
        return context.add(button)

    s.append(
        Scenario(
            id="C10",
            group=G_OTHER,
            title="Text that cannot take focus",
            what="wx.StaticText above a button (Static)",
            steps=(
                "Above the sample button are two lines of plain text that Tab does not stop on.\n"
                "1. Press Tab to move to the sample button.\n"
                "2. Read the two lines above it without Tab: JAWS, use the JAWS cursor "
                "(numpad minus) or the touch cursor and arrow up; NVDA, use object "
                "navigation (NVDA+numpad 4) or review cursor; Narrator, use scan mode.\n"
                "Check that both lines can be reached and that the display shows them."
            ),
            expect="both lines can be read with the review tools and appear on the display.",
            build=static_only,
        )
    )

    # ---- menus, status bar, dialogs ------------------------------------------
    def placeholder(context: BuildContext) -> wx.Window:
        return wx.Button(context.parent, label="Sample button (nothing to press here)")

    s.append(
        Scenario(
            id="W01",
            group=G_WINDOW,
            title="Menu bar",
            what="wx.MenuBar: check item, radio items, submenu, keys shown in labels",
            steps=(
                "1. Press Alt+U to open Sample Menu.\n"
                "2. Press Down Arrow through every item. The first is a check item; the "
                "next three are a group where only one can be chosen; the last opens a "
                "submenu.\n"
                "3. On Wrap Long Lines press Enter to check it, then open the menu again.\n"
                "4. On More press Right Arrow to open the submenu, then Escape three times.\n"
                "Check that each item is spoken with its shortcut key and its checked "
                "state, and that the display shows the same."
            ),
            expect="every item gives its name, its key (for example Ctrl+Shift+W) and its "
            "state in speech and on the display.",
            build=simple(placeholder),
        )
    )
    s.append(
        Scenario(
            id="W02",
            group=G_WINDOW,
            title="Status bar",
            what="wx.StatusBar with two fields",
            core=True,
            steps=(
                "The status bar at the bottom of this window has two parts: the step "
                "number, and the name of this group of steps.\n"
                "1. Read the status bar: JAWS is Insert+Page Down, NVDA is NVDA+End, "
                "Narrator is Narrator+Slash twice.\n"
                "Check that both parts are spoken and that both appear on the display."
            ),
            expect="both parts are read, in order, in speech and on the display.",
            build=simple(placeholder),
        )
    )

    def message_box(context: BuildContext) -> wx.Window:
        button = wx.Button(context.parent, label="Show the sample &message box")
        button.Bind(
            wx.EVT_BUTTON,
            lambda _e: wx.MessageBox(
                "Remove Phoenix from your saved locations?",
                "Remove Location",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                context.host,
            ),
        )
        return button

    s.append(
        Scenario(
            id="W03",
            group=G_WINDOW,
            title="Message box",
            what="wx.MessageBox YES_NO, default No",
            steps=(
                "1. Press Tab to move to the button and press Space. A message box opens.\n"
                "2. Listen. Then press Tab to hear the other button, and Escape to close it.\n"
                "Check that the title, the question and the focused button were all "
                "spoken, and what the display showed: the question, or only the button."
            ),
            expect="title Remove Location, the question, then No button; the display "
            "shows the question or lets you reach it.",
            build=simple(message_box),
        )
    )

    def dialog_button(context: BuildContext) -> wx.Window:
        button = wx.Button(context.parent, label="Show the sample &dialog")

        def show(_event: wx.Event) -> None:
            dialog = wx.Dialog(context.host, title="Add Location")
            sizer = wx.BoxSizer(wx.VERTICAL)
            sizer.Add(wx.StaticText(dialog, label="&City, state or ZIP code:"), 0, wx.ALL, 8)
            field = wx.TextCtrl(dialog, value="Phoenix, AZ")
            sizer.Add(field, 0, wx.EXPAND | wx.ALL, 8)
            sizer.Add(wx.CheckBox(dialog, label="&Make this my primary place"), 0, wx.ALL, 8)
            sizer.Add(dialog.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL, 8)
            dialog.SetSizerAndFit(sizer)
            field.SetFocus()
            dialog.ShowModal()
            dialog.Destroy()

        button.Bind(wx.EVT_BUTTON, show)
        return button

    s.append(
        Scenario(
            id="W04",
            group=G_WINDOW,
            title="Dialog",
            what="wx.Dialog with an edit box, a check box, OK and Cancel",
            steps=(
                "1. Press Tab to move to the button and press Space. A dialog opens with "
                "focus in an edit box that holds Phoenix, AZ.\n"
                "2. Press Tab through the dialog once, then Escape.\n"
                "Check that the title Add Location and the edit box with its label and "
                "contents were spoken on opening, and that the display showed the edit "
                "box. After Escape, check that focus is back on the button."
            ),
            expect="title, label and contents on opening; focus returns to the button on closing.",
            build=simple(dialog_button),
        )
    )
    s.append(
        Scenario(
            id="W05",
            group=G_WINDOW,
            title="Window title",
            what="wx.Frame title, changed at every step",
            steps=(
                "The title of this window changes at every step.\n"
                "1. Read the window title: JAWS is Insert+T, NVDA is NVDA+T, Narrator is "
                "Narrator+T.\n"
                "Check that it starts with this step's number and name, in speech and on "
                "the display."
            ),
            expect="the title starts with Step, the number, and Window title.",
            build=simple(placeholder),
        )
    )
    return s
