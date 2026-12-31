"""QUILL's own wrapped controls, built from the real QUILL code.

The standard set proves how a reader handles a stock control. This set proves
how it handles what QUILL does on top: the document editor with and without
its two braille fixes, the family reading field, Weather's reading box, the
accessible-name and group helpers, the sliders QUILL re-keys, the lists QUILL
refills in place, the Table Studio grid that speaks for itself, and the two
announcement paths the apps really use.

Every import is inside its builder: one helper that will not load costs one
step, and the report says which.

Not reproducible outside the apps, and so not here: table-cell arrows and
Extend Selection Mode in the editors, and the word-prediction list. Their key
handlers are methods of MainFrame and LiteWindow. They are tested in the apps
themselves (see braille.md).
"""

from __future__ import annotations

import ctypes
from collections.abc import Callable
from typing import Any

import bridges
import wx
from braille_probe import (
    LIST_STEPS,
    TEXT_STEPS,
    BuildContext,
    Scenario,
    sample_lines,
    sample_text,
)
from scenarios_standard import (
    EDIT_EXTRA,
    LIST_EXPECT,
    MESSAGE,
    READ_LINE_TIP,
    ROWS,
    TEXT_EXPECT,
)

G_EDITOR = "QUILL: the document editor"
G_READ = "QUILL: reading boxes"
G_NAMES = "QUILL: names, groups and sliders"
G_LISTS = "QUILL: lists and tables"
G_SAY = "QUILL: how the apps announce"

_EM_SETEDITSTYLE = 0x04CC
_SES_EMULATESYSEDIT = 0x0001

EDITOR_STEPS = (
    TEXT_STEPS
    + EDIT_EXTRA
    + "\n6. Press Ctrl+End. The very last line is empty on purpose. Check that speech "
    "says blank and that the display shows an empty line, not the line above.\n"
    "7. Go to line 3, hold Shift and press Right Arrow five times. Check that the "
    "display marks the five selected characters (dots 7 and 8).\n"
    "8. Look at where each line starts on the display: in the first cell, or one cell in?"
    + READ_LINE_TIP
)
EDITOR_EXPECT = (
    TEXT_EXPECT + " Text starts in the first cell, the selection is marked, and the "
    "empty last line reads as blank."
)


def _grow(context: BuildContext, control: wx.Window, lines: int = 8) -> wx.Window:
    control.SetMinSize((-1, control.GetCharHeight() * lines + 12))
    return context.add(control, grow=True)


def _editor(*, border: bool, emulate: bool) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        from quill.ui.richedit_rtf_surface import create_richedit_rtf

        context.label("Sample &text:")
        style = wx.TE_MULTILINE | (0 if border else wx.BORDER_NONE)
        editor = create_richedit_rtf(wx, context.parent, style, emulate_system_edit=emulate)
        editor.SetName("Document")
        editor.SetValue(sample_text() + "\n")
        editor.SetInsertionPoint(0)
        context.facts["surface_kind"] = getattr(editor, "surface_kind", "?")
        context.facts["emulate_system_edit"] = emulate
        context.facts["border"] = border
        return _grow(context, editor)

    return build


_KEEP_ALIVE: list[Any] = []  # window-procedure callbacks must outlive their windows


def _old_richedit(*, read_only: bool) -> Callable[[BuildContext], Any]:
    """The older RichEdit 2.0 control (class RichEdit20W, riched20.dll).

    wxPython always creates RICHEDIT50W, so this one is made with
    CreateWindowExW inside a wx panel. JAWS's own settings map RichEdit20W to
    an ordinary multi-line edit box, which is the reason to test it. The panel
    passes focus to it, and F6, Tab and Shift+Tab are caught on the way in so
    the tester can always leave it.
    """

    def build(context: BuildContext) -> wx.Window:
        user32 = ctypes.windll.user32
        comctl32 = ctypes.windll.comctl32
        ctypes.windll.kernel32.LoadLibraryW("riched20.dll")
        context.label("Sample &text:")
        host = wx.Panel(context.parent, style=wx.TAB_TRAVERSAL)
        host.SetName("Document")
        ws_child, ws_visible, ws_tabstop, ws_vscroll = 0x40000000, 0x10000000, 0x10000, 0x200000
        es_multiline, es_autovscroll, es_wantreturn, es_readonly = 0x4, 0x40, 0x1000, 0x800
        style = ws_child | ws_visible | ws_tabstop | ws_vscroll | es_multiline | es_autovscroll
        style |= es_readonly if read_only else es_wantreturn
        user32.CreateWindowExW.restype = ctypes.c_void_p
        user32.CreateWindowExW.argtypes = [ctypes.c_uint32, ctypes.c_wchar_p, ctypes.c_wchar_p]
        user32.CreateWindowExW.argtypes += [ctypes.c_uint32] + [ctypes.c_int] * 4
        user32.CreateWindowExW.argtypes += [ctypes.c_void_p] * 4
        hwnd = user32.CreateWindowExW(
            0x200, "RichEdit20W", "", style, 0, 0, 400, 200,
            ctypes.c_void_p(host.GetHandle()), None, None, None,
        )  # fmt: skip
        if not hwnd:
            raise OSError("RichEdit20W could not be created")
        user32.SetWindowTextW(ctypes.c_void_p(hwnd), sample_text().replace("\n", "\r\n") + "\r\n")
        user32.SendMessageW(ctypes.c_void_p(hwnd), 0x00B1, 0, 0)  # EM_SETSEL 0,0

        def fit(event: wx.Event) -> None:
            w, h = host.GetClientSize()
            user32.MoveWindow(ctypes.c_void_p(hwnd), 0, 0, w, h, True)
            event.Skip()

        host.Bind(wx.EVT_SIZE, fit)
        host.Bind(wx.EVT_SET_FOCUS, lambda _e: user32.SetFocus(ctypes.c_void_p(hwnd)))

        lresult = ctypes.c_ssize_t
        proto = ctypes.WINFUNCTYPE(
            lresult, ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t,
            ctypes.c_size_t, ctypes.c_size_t,
        )  # fmt: skip
        comctl32.DefSubclassProc.restype = lresult
        comctl32.DefSubclassProc.argtypes = [
            ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t,
        ]  # fmt: skip
        frame = wx.GetTopLevelParent(host)

        def leave(forward: bool) -> None:
            host.Navigate(wx.NavigationKeyEvent.IsForward if forward else 0)

        def f6(shift: bool) -> None:
            if not shift:
                target = getattr(frame, "_widgets", {}).get("speech")
                if target is not None:
                    target.SetFocus()

        def proc(h, msg, wparam, lparam, _id, _data):  # noqa: ANN001, ANN202
            if msg == 0x0100:  # WM_KEYDOWN
                shift = bool(user32.GetKeyState(0x10) & 0x8000)
                if wparam == 0x75:  # F6
                    wx.CallAfter(f6, shift)
                    return 0
                if wparam == 0x09:  # Tab
                    wx.CallAfter(leave, not shift)
                    return 0
                context.observed.keys += 1
                if wparam in (0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28):
                    context.observed.nav_keys += 1
            elif msg == 0x0102 and wparam == 0x09:  # WM_CHAR Tab: never typed
                return 0
            elif msg == 0x0007:  # WM_SETFOCUS
                context.observed.focus_count += 1
            return comctl32.DefSubclassProc(h, msg, wparam, lparam)

        callback = proto(proc)
        _KEEP_ALIVE.append(callback)
        comctl32.SetWindowSubclass(ctypes.c_void_p(hwnd), callback, 1, 0)
        context.facts["native_class"] = "RichEdit20W"
        context.facts["read_only"] = read_only
        return _grow(context, host)

    return build


def _lite_editor(mode: str) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        from quill.ui.richedit_editing import create_richedit_document

        context.label("Sample &text:")
        editor = create_richedit_document(
            wx, context.parent, wx.TE_MULTILINE | wx.TE_PROCESS_TAB, mode
        )
        editor.SetValue(sample_text() + "\n")
        editor.SetInsertionPoint(0)
        context.facts["surface_kind"] = getattr(editor, "surface_kind", "?")
        context.facts["mode"] = mode
        return _grow(context, editor)

    return build


def _reading_field(**options: Any) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        from quill.ui.read_only_text import reading_field

        context.label("Sample &text:")
        box = reading_field(
            context.parent, sample_text(), name="Weather report", min_lines=8, **options
        )
        context.facts["reading_field"] = (
            ", ".join(f"{k}={v}" for k, v in options.items()) or "defaults"
        )
        return context.add(box, grow=True)

    return build


def _weather_box(*, links: bool = False, emulate: bool = False) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        from quill.ui.accessible_names import set_accessible_name
        from quill.ui.weather import reading_box

        context.label("Weather &report:")
        if links or emulate:
            # Weather's box before 3.0.1 (a RichEdit box), kept so these steps
            # still measure what they measured in earlier rounds.
            old = wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2 | wx.TE_WORDWRAP
            box = wx.TextCtrl(context.parent, style=old | (wx.TE_AUTO_URL if links else 0))
            context.facts["weather_box"] = "as shipped before 3.0.1 (RichEdit)"
        else:
            box = wx.TextCtrl(context.parent, style=reading_box.style(wx))
            context.facts["weather_box"] = "as shipped since 3.0.1 (plain)"
        set_accessible_name(box, "Weather report")
        box.SetValue(sample_text())
        box.SetInsertionPoint(0)
        if emulate:
            # The same flag QUILL's editor sets, applied to Weather's box: the
            # candidate fix that keeps RichEdit.
            ctypes.windll.user32.SendMessageW(
                ctypes.c_void_p(box.GetHandle()),
                _EM_SETEDITSTYLE,
                _SES_EMULATESYSEDIT,
                _SES_EMULATESYSEDIT,
            )
            from quill.ui.richedit_line_fix import install_final_line_fix

            context.facts["final_line_fix"] = install_final_line_fix(box)
        context.facts["emulate_system_edit"] = emulate
        return _grow(context, box)

    return build


def _spoken_name(context: BuildContext) -> wx.Window:
    from quill.ui.spoken_name import set_spoken_name

    note = wx.StaticText(context.parent, label="This field has no visible label of its own.")
    context.sizer.Add(note, 0, wx.ALL, 8)
    filler = wx.Button(context.parent, label="Sample button before the field")
    context.sizer.Add(filler, 0, wx.ALL, 8)
    box = wx.TextCtrl(context.parent, value="Phoenix, Arizona")
    context.facts["set_spoken_name"] = set_spoken_name(box, "City or ZIP code")
    box.SetMinSize((box.GetCharWidth() * 50, -1))
    context.focus_target = box
    context.sizer.Add(box, 0, wx.ALL, 8)
    context.watch(box)
    return box


def _group(context: BuildContext) -> wx.Window:
    from quill.ui.accessible_group import describe_group

    frame = wx.StaticBoxSizer(wx.VERTICAL, context.parent, "Alert sounds")
    inner = frame.GetStaticBox()
    first = wx.CheckBox(inner, label="Play a sound for warnings")
    second = wx.CheckBox(inner, label="Play a sound for watches")
    frame.Add(first, 0, wx.ALL, 6)
    frame.Add(second, 0, wx.ALL, 6)
    context.facts["describe_group"] = describe_group(frame, first, second)
    context.sizer.Add(frame, 0, wx.ALL, 8)
    context.focus_target = first
    context.watch(first)
    context.watch(second)
    return first


def _radio_box(context: BuildContext) -> wx.Window:
    from quill.ui.accessible_group import GroupedRadioBox

    box = GroupedRadioBox(
        context.parent, label="Temperature scale", choices=["Fahrenheit", "Celsius", "Kelvin"]
    )
    return context.add(box)


def _time_slider(context: BuildContext) -> wx.Window:
    from quill.ui.time_slider_accessible import speak_time_value

    slider = wx.Slider(context.parent, value=600, minValue=0, maxValue=3600)
    slider.SetMinSize((slider.FromDIP(300), -1))

    def value() -> str:
        seconds = slider.GetValue()
        return f"{seconds // 60} minutes {seconds % 60} seconds of 60 minutes"

    context.facts["speak_time_value"] = speak_time_value(slider, "Position", value)
    return context.add(slider)


def _slider_keys(context: BuildContext) -> wx.Window:
    from quill.ui.slider_keys import bind_up_means_more

    context.label("Sample s&lider, volume:")
    slider = wx.Slider(context.parent, value=50, minValue=0, maxValue=100)
    slider.SetMinSize((slider.FromDIP(300), -1))
    bind_up_means_more(slider)
    return context.add(slider)


def _status_cells(context: BuildContext) -> wx.Window:
    from quill.ui.status_bar_role import mark_as_status_bar, mark_as_status_cell

    panel = wx.Panel(context.parent)
    row = wx.BoxSizer(wx.HORIZONTAL)
    cells = []
    for text in ("Place: Phoenix", "Alerts: 2 active", "Checked: 5:40 PM"):
        cell = wx.Button(panel, label=text, style=wx.BORDER_NONE)
        row.Add(cell, 0, wx.RIGHT, 6)
        cells.append(cell)
    panel.SetSizer(row)
    context.facts["mark_as_status_bar"] = mark_as_status_bar(wx, panel)
    context.facts["mark_as_status_cell"] = [mark_as_status_cell(wx, cell) for cell in cells]
    context.sizer.Add(panel, 0, wx.ALL, 8)
    context.focus_target = cells[0]
    for cell in cells:
        context.watch(cell)
    return cells[0]


def _virtual_list(context: BuildContext) -> wx.Window:
    from quill.ui.virtual_report_list import VirtualReportList

    context.label("Sample &list:")
    width = context.parent.FromDIP(170)
    control = VirtualReportList(
        context.parent,
        [("Place", width), ("Sky", width), ("Temperature", width)],
        lambda row, column: ROWS[row % len(ROWS)].split(", ")[column],
    )
    control.show_rows(len(ROWS), select=0)
    return _grow(context, control, 10)


def _table_studio(context: BuildContext) -> wx.Window:
    from quill.core.table_studio.controller import TableController
    from quill.core.table_studio.model import TableDocumentModel
    from quill.ui.table_studio import TableListCtrl

    context.label("Sample &list, a table:")
    rows = [row.split(", ") for row in ROWS[:8]]
    model = TableDocumentModel.from_lists(
        ["Place", "Sky", "Temperature"], rows, caption="Weather by city"
    )

    def say(message: str) -> None:
        context.note("table said: " + message + " | " + bridges.send("quill_service", message))

    control = TableListCtrl(context.parent, model, TableController(model), say)
    return _grow(context, control, 10)


def _type_ahead(context: BuildContext) -> wx.Window:
    from quill.ui.dialog_contract import apply_listbox_activation

    context.label("Sample &list:")
    box = wx.ListBox(context.parent, choices=ROWS, style=wx.LB_SINGLE)
    box.SetSelection(0)
    apply_listbox_activation(box, lambda _event: context.note("row activated"))
    try:
        bridges._service()  # wires the "No match" announcement to the real service
    except Exception as exc:  # noqa: BLE001
        context.facts["service_error"] = repr(exc)
    return _grow(context, box, 9)


def _refill(context: BuildContext) -> wx.Window:
    from quill.ui.list_stay_still import refill_listbox

    context.label("Sample &list:")
    keys = [row.split(", ")[0] for row in ROWS]
    box = wx.ListBox(context.parent, choices=ROWS, style=wx.LB_SINGLE)
    box.SetSelection(0)
    _grow(context, box, 9)

    def change() -> None:
        context.refocus()

        def apply() -> None:
            index = box.GetSelection()
            wanted = keys[index] if 0 <= index < len(keys) else None
            labels = [row.replace("degrees", "degrees, updated") for row in ROWS]
            kept = refill_listbox(box, keys, keys, labels, wanted)
            context.note(f"refill_listbox kept the row: {kept}")

        context.later(5000, apply)

    context.action("&Change every row in 5 seconds", change)
    return box


def _report_fields(context: BuildContext) -> wx.Window:
    button = wx.Button(context.parent, label="Show the Report Fiel&ds dialog")

    def show(_event: wx.Event) -> None:
        from quill.ui.weather.report_fields_dialog import FIELD_CATALOG, ReportFieldsDialog

        dialog = ReportFieldsDialog(
            context.host,
            chosen=list(FIELD_CATALOG)[:3],
            announce_cb=lambda message: context.note(
                "dialog said: " + message + " | " + bridges.send("quill_service", message)
            ),
        )
        context.note(f"dialog returned {dialog.show()!r}")

    button.Bind(wx.EVT_BUTTON, show)
    return context.add(button)


def _three_state(context: BuildContext) -> wx.Window:
    from quill.ui.workbench_check_group import CheckGroup

    group = CheckGroup(
        context.parent,
        "Labels",
        ["bug", "documentation", "accessibility"],
        have=("bug",),
        counts={"bug": 2, "documentation": 1, "accessibility": 0},
        total=2,
        help_text="Labels on the selected issues.",
    )
    panel = getattr(group, "panel", None) or getattr(group, "window", None)
    if panel is None:
        panel = next(value for value in vars(group).values() if isinstance(value, wx.Window))
    context.sizer.Add(panel, 0, wx.ALL, 8)
    boxes = [child for child in panel.GetChildren() if isinstance(child, wx.CheckBox)]
    context.focus_target = boxes[0] if boxes else panel
    for box in boxes:
        context.watch(box)
    return context.focus_target


def _grid(context: BuildContext) -> wx.Window:
    import wx.grid

    context.label("Sample &list, a grid:")
    grid = wx.grid.Grid(context.parent)
    rows = [row.split(", ") for row in ROWS[:8]]
    grid.CreateGrid(len(rows), 3)
    for index, title in enumerate(("Place", "Sky", "Temperature")):
        grid.SetColLabelValue(index, title)
    for r, cells in enumerate(rows):
        for c, text in enumerate(cells):
            grid.SetCellValue(r, c, text)
    grid.AutoSizeColumns()
    return _grow(context, grid, 10)


def _toast(context: BuildContext) -> wx.Window:
    context.label("Sample &text:")
    box = wx.TextCtrl(
        context.parent,
        value=sample_text(),
        style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP,
    )
    _grow(context, box)
    button = wx.Button(context.parent, label="Show a sample notifi&cation in 5 seconds")
    context.sizer.Add(button, 0, wx.ALL, 8)

    def start(_event: wx.Event) -> None:
        from quill.ui.toast import show_toast

        context.refocus()
        context.later(
            5000,
            lambda: context.note(
                f"toast returned {show_toast('Quill Weather', MESSAGE, parent=context.host)!r}"
            ),
        )

    button.Bind(wx.EVT_BUTTON, start)
    return box


def _message_over(
    method: str, make: Callable[[BuildContext], wx.Window]
) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        target = make(context)

        def start() -> None:
            context.refocus()
            context.later(5000, lambda: context.note(bridges.send(method, MESSAGE)))

        context.action("Send the &message in 5 seconds", start)
        return target

    return build


def _flash_steps(where: str) -> str:
    return (
        "This step sends a message exactly the way the QUILL apps do, while you read.\n"
        f"1. Press Tab to move to {where} and press Down Arrow five times. You are on "
        "line 6. Check the display shows line 6.\n"
        "2. Press Alt+M (Send the message in 5 seconds). Focus goes back by itself.\n"
        "3. Keep your hands still for 15 seconds. Listen for the message and watch the display.\n"
        "4. If the display still shows the message after 15 seconds, press Down Arrow "
        "once. Does the display show line 7?\n"
        "5. If it still shows the message, press a cursor routing key or a panning key. "
        "Does line 7 come back?\n"
        "Then answer all three questions. The message is: " + MESSAGE
    )


FLASH_EXPECT = (
    "you hear the message once; the display shows it briefly and returns to your line "
    "by itself, or never leaves your line."
)


def quill_scenarios() -> list[Scenario]:
    s: list[Scenario] = []

    def editor(
        id_: str, title: str, what: str, build: Callable[[BuildContext], Any], **kw: Any
    ) -> None:
        s.append(
            Scenario(
                id=id_,
                group=G_EDITOR,
                title=title,
                what=what,
                steps=EDITOR_STEPS,
                expect=EDITOR_EXPECT,
                build=build,
                **kw,
            )
        )

    editor(
        "Q01",
        "QUILL's editor as shipped (both braille fixes on)",
        "create_richedit_rtf TE_MULTILINE|BORDER_NONE, SES_EMULATESYSEDIT on, final-line fix",
        _editor(border=False, emulate=True),
        core=True,
    )
    editor(
        "Q02",
        "QUILL's editor with both braille fixes off",
        "create_richedit_rtf TE_MULTILINE with a border, SES_EMULATESYSEDIT off",
        _editor(border=True, emulate=False),
        core=True,
    )
    editor(
        "Q03",
        "QUILL's editor: no border, system-edit fix off",
        "create_richedit_rtf TE_MULTILINE|BORDER_NONE, SES_EMULATESYSEDIT off",
        _editor(border=False, emulate=False),
    )
    editor(
        "Q04",
        "QUILL's editor: border, system-edit fix on",
        "create_richedit_rtf TE_MULTILINE with a border, SES_EMULATESYSEDIT on",
        _editor(border=True, emulate=True),
    )
    lite_note = "In this box the Tab key types a tab. To leave it press F6.\n"
    s.append(
        Scenario(
            id="Q05",
            group=G_EDITOR,
            title="QUILL Lite's editor, plain text mode",
            what="create_richedit_document TE_MULTILINE|TE_PROCESS_TAB, plain; no braille fixes",
            steps=lite_note + EDITOR_STEPS,
            expect=EDITOR_EXPECT,
            core=True,
            build=_lite_editor("plain"),
        )
    )
    s.append(
        Scenario(
            id="Q06",
            group=G_EDITOR,
            title="QUILL Lite's editor, rich text mode",
            what="create_richedit_document TE_MULTILINE|TE_PROCESS_TAB, rich; no braille fixes",
            steps=lite_note + EDITOR_STEPS,
            expect=EDITOR_EXPECT,
            build=_lite_editor("rich"),
        )
    )
    old_note = "Tab and F6 both leave this box; Shift+F6 comes back.\n"
    s.append(
        Scenario(
            id="Q07",
            group=G_EDITOR,
            title="The editor as the older rich edit box (RichEdit 2.0)",
            what="native RichEdit20W (riched20.dll), editable; the class JAWS maps to an edit box",
            steps=old_note + EDITOR_STEPS,
            expect=EDITOR_EXPECT,
            core=True,
            build=_old_richedit(read_only=False),
        )
    )
    s.append(
        Scenario(
            id="Q08",
            group=G_EDITOR,
            title="A read-only older rich edit box (RichEdit 2.0)",
            what="native RichEdit20W (riched20.dll), read-only",
            steps=old_note + TEXT_STEPS + READ_LINE_TIP,
            expect=TEXT_EXPECT,
            build=_old_richedit(read_only=True),
        )
    )

    read_steps = TEXT_STEPS + READ_LINE_TIP

    def reading(
        id_: str, title: str, what: str, build: Callable[[BuildContext], Any], **kw: Any
    ) -> None:
        s.append(
            Scenario(
                id=id_,
                group=G_READ,
                title=title,
                what=what,
                steps=read_steps,
                expect=TEXT_EXPECT,
                build=build,
                **kw,
            )
        )

    reading(
        "Q10",
        "Family reading field, default",
        "read_only_text.reading_field() defaults (plain EDIT, wrapped, named)",
        _reading_field(),
        core=True,
    )
    reading(
        "Q11",
        "Family reading field, RichEdit",
        "read_only_text.reading_field(rich=True)",
        _reading_field(rich=True),
    )
    reading(
        "Q12",
        "Family reading field with links",
        "read_only_text.reading_field(urls=True)",
        _reading_field(urls=True),
    )
    reading(
        "Q13",
        "Family reading field, no wrapping, fixed-pitch",
        "read_only_text.reading_field(wrap=False, monospace=True)",
        _reading_field(wrap=False, monospace=True),
    )
    reading(
        "Q14",
        "Quill Weather's report box, exactly as shipped (plain since 3.0.1)",
        "weather.reading_box.style + set_accessible_name (plain EDIT, wrapped)",
        _weather_box(),
        core=True,
    )
    reading(
        "Q15",
        "Quill Weather's report box before 3.0.1, with links",
        "TE_MULTILINE|TE_READONLY|TE_RICH2|TE_WORDWRAP|TE_AUTO_URL (the retired style)",
        _weather_box(links=True),
    )
    reading(
        "Q16",
        "Quill Weather's report box before 3.0.1 plus the editor's braille fix",
        "the retired RichEdit style + EM_SETEDITSTYLE SES_EMULATESYSEDIT + final-line fix",
        _weather_box(emulate=True),
        core=True,
    )

    s.append(
        Scenario(
            id="Q20",
            group=G_NAMES,
            title="Field named only for screen readers",
            what="wx.TextCtrl + spoken_name.set_spoken_name, no visible label",
            steps=(
                "This edit box has no visible label in front of it; QUILL gives it the "
                "name City or ZIP code for screen readers only.\n"
                "1. Press Tab twice to move past the sample button to the field.\n"
                "2. Press Home, then Right Arrow five times.\n"
                "Check that speech and the display both give the name City or ZIP code, "
                "and not the button's name or no name at all."
            ),
            expect="the field is spoken and brailled as City or ZIP code, edit, Phoenix, Arizona.",
            build=_spoken_name,
        )
    )
    s.append(
        Scenario(
            id="Q21",
            group=G_NAMES,
            title="Check boxes that announce their group",
            what="wx.CheckBox x2 + accessible_group.describe_group",
            steps=(
                "Two check boxes sit inside a group called Alert sounds.\n"
                "1. Press Tab to move to the first check box, then Tab to the second.\n"
                "2. Press Space on each.\n"
                "Check that the group name Alert sounds is spoken once when you enter "
                "the group, and how the display shows the name, the state and the group."
            ),
            expect="each box gives its own name and state; the group name is available "
            "and not repeated on every key press.",
            build=_group,
        )
    )
    s.append(
        Scenario(
            id="Q22",
            group=G_NAMES,
            title="QUILL's radio group",
            what="accessible_group.GroupedRadioBox (real radio buttons in a panel)",
            steps=(
                "1. Press Tab to move to the Temperature scale options. Fahrenheit is chosen.\n"
                "2. Press Down Arrow twice, then Up Arrow once. You are on Celsius.\n"
                "Check that each option is spoken with the group name and its position, "
                "and that the display shows the chosen option."
            ),
            expect="Celsius, radio button, checked, 2 of 3, with Temperature scale as the group.",
            core=True,
            build=_radio_box,
        )
    )
    s.append(
        Scenario(
            id="Q23",
            group=G_NAMES,
            title="Slider that reads a time",
            what="wx.Slider + time_slider_accessible.speak_time_value",
            steps=(
                "This slider is a playback position. QUILL makes it read a time, not a number.\n"
                "1. Press Tab to move to the slider. It should read 10 minutes 0 seconds "
                "of 60 minutes.\n"
                "2. Press Right Arrow three times, then Page Down once.\n"
                "Check that speech and the display give a time each time, not a bare "
                "number such as 603."
            ),
            expect="every move is spoken and brailled as minutes and seconds.",
            build=_time_slider,
        )
    )
    s.append(
        Scenario(
            id="Q24",
            group=G_NAMES,
            title="Slider with QUILL's keys",
            what="wx.Slider + slider_keys.bind_up_means_more (QUILL sets the value itself)",
            steps=(
                "QUILL takes over the keys on this slider so that Up means more.\n"
                "1. Press Tab to move to the slider. It is at 50.\n"
                "2. Press Up Arrow three times, Down Arrow once, Page Up once, then "
                "Home, then End.\n"
                "Check that every new value is spoken, and that the display changes to "
                "the same number every time. A slider that moves silently is the fault "
                "this step looks for."
            ),
            expect="Up Arrow three times gives 51, 52, 53; every key speaks and brailles it.",
            core=True,
            build=_slider_keys,
        )
    )
    s.append(
        Scenario(
            id="Q25",
            group=G_NAMES,
            title="Status row made of cells",
            what="wx.Button cells in a wx.Panel + status_bar_role.mark_as_status_bar/cell",
            steps=(
                "QUILL's apps show their status as a row of cells you can Tab to.\n"
                "1. Press Tab to move to the first cell, then Tab to the next two.\n"
                "Check that each cell reads as plain text such as Alerts: 2 active, "
                "without the word button, in speech and on the display."
            ),
            expect="three cells read as text; the word button is not added.",
            build=_status_cells,
        )
    )
    s.append(
        Scenario(
            id="Q26",
            group=G_NAMES,
            title="Three-state check boxes",
            what="workbench_check_group.CheckGroup (CHK_3STATE)",
            steps=(
                "Three check boxes; the first starts half checked.\n"
                "1. Press Tab to move to the first check box.\n"
                "2. Press Space three times to go through its three states.\n"
                "Check that checked, not checked and half checked (or partially "
                "checked) are each spoken and shown on the display."
            ),
            expect="all three states are distinct in speech and on the display.",
            build=_three_state,
        )
    )

    s.append(
        Scenario(
            id="Q30",
            group=G_LISTS,
            title="QUILL's virtual list with columns",
            what="virtual_report_list.VirtualReportList (LC_REPORT|LC_VIRTUAL|LC_SINGLE_SEL)",
            steps=LIST_STEPS,
            expect=LIST_EXPECT,
            build=_virtual_list,
        )
    )
    s.append(
        Scenario(
            id="Q31",
            group=G_LISTS,
            title="Table Studio grid (QUILL speaks each cell itself)",
            what="table_studio.TableListCtrl + ListGridAccessible; arrows are handled by QUILL",
            steps=(
                "In this table QUILL handles the arrow keys and announces each cell "
                "itself, through the same message path as everything else.\n"
                "1. Press Tab to move to the table.\n"
                "2. Press Right Arrow twice, Down Arrow twice, Left Arrow once, then "
                "Ctrl+Home.\n"
                "Check whether each cell is spoken once or twice, and whether the "
                "display shows the cell you are on, shows a message, or does not change."
            ),
            expect="each move speaks the cell once, and the display shows that cell.",
            core=True,
            after_message=True,
            build=_table_studio,
        )
    )
    s.append(
        Scenario(
            id="Q32",
            group=G_LISTS,
            title="List with QUILL's type-ahead",
            what="wx.ListBox + dialog_contract.apply_listbox_activation",
            steps=LIST_STEPS
            + "\n4. Type the letters zz. No row starts with them: QUILL says No match for zz.\n"
            "Check that the No match message is spoken, and what it does to the display.",
            expect=LIST_EXPECT + " No match is spoken once and the display returns to your row.",
            after_message=True,
            build=_type_ahead,
        )
    )
    s.append(
        Scenario(
            id="Q33",
            group=G_LISTS,
            title="List refilled in place by QUILL",
            what="wx.ListBox + list_stay_still.refill_listbox while focused",
            steps=(
                "1. Press Tab to move to the sample list and press Down Arrow three "
                "times. You are on Denver.\n"
                "2. Press Alt+C. Focus goes back to the list.\n"
                "3. Keep still for 10 seconds. Every row gains the word updated, one row "
                "at a time, without the list being emptied.\n"
                "4. Press Down Arrow once, then Up Arrow once.\n"
                "Compare with the earlier step where the whole list was replaced: was "
                "the row read again, and what did the display show?"
            ),
            expect="you stay on Denver; the display shows the updated Denver row.",
            build=_refill,
        )
    )
    s.append(
        Scenario(
            id="Q34",
            group=G_LISTS,
            title="Add and reorder list (Report Fields dialog)",
            what="weather ReportFieldsDialog: Choice + Add, ListBox + Move Up/Down/Remove",
            steps=(
                "1. Press Tab to move to the button and press Space. The Report Fields "
                "dialog opens.\n"
                "2. Tab to the list of chosen fields and arrow through it.\n"
                "3. Use the Move Down button once, then Move Up once. QUILL announces "
                "each move.\n"
                "4. Press Escape to close.\n"
                "Check that each move is spoken, and whether the display shows the "
                "moved row, a message, or does not change."
            ),
            expect="each move is spoken once and the display ends on the moved row.",
            after_message=True,
            build=_report_fields,
        )
    )
    s.append(
        Scenario(
            id="Q35",
            group=G_LISTS,
            title="Spreadsheet-style grid",
            what="wx.grid.Grid (used by the CSV editor)",
            steps=(
                "1. Press Tab to move to the grid.\n"
                "2. Press Right Arrow twice, Down Arrow twice, Left Arrow once.\n"
                "Check whether each cell is spoken with its row and column, and whether "
                "the display shows the cell's contents. To leave the grid press F6."
            ),
            expect="each cell is spoken and brailled with its contents.",
            build=_grid,
        )
    )

    plain_ro = wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP

    def plain_box(context: BuildContext) -> wx.Window:
        context.label("Sample &text:")
        box = wx.TextCtrl(context.parent, value=sample_text(), style=plain_ro)
        return _grow(context, box)

    def said(
        id_: str,
        title: str,
        what: str,
        method: str,
        make: Callable[[BuildContext], wx.Window],
        where: str,
        **kw: Any,
    ) -> None:
        s.append(
            Scenario(
                id=id_,
                group=G_SAY,
                title=title,
                what=what,
                steps=_flash_steps(where),
                expect=FLASH_EXPECT,
                after_message=True,
                build=_message_over(method, make),
                **kw,
            )
        )

    said(
        "Q40",
        "QUILL's announcement engine alone, plain box",
        "AnnouncementEngine.announce (inline braille) over EDIT",
        "quill",
        plain_box,
        "the sample text",
    )
    said(
        "Q41",
        "A QUILL message while reading Weather's report box",
        "AnnouncementService over weather.reading_box (plain EDIT since 3.0.1)",
        "quill_service",
        lambda context: _weather_box()(context),
        "the weather report",
        core=True,
    )
    said(
        "Q42",
        "A QUILL message while editing in QUILL's editor",
        "AnnouncementService over create_richedit_rtf with both braille fixes",
        "quill_service",
        lambda context: _editor(border=False, emulate=True)(context),
        "the sample text",
    )
    said(
        "Q43",
        "A QUILL Lite message while editing in Lite's editor",
        "lite_voice.ScreenReaderVoice.speak over create_richedit_document",
        "lite_voice",
        lambda context: _lite_editor("plain")(context),
        "the sample text",
        core=True,
    )
    s.append(
        Scenario(
            id="Q44",
            group=G_SAY,
            title="A Windows notification (toast) while you read",
            what="toast.show_toast (wx.adv.NotificationMessage) over EDIT",
            steps=(
                "1. Press Tab to move to the sample text and press Down Arrow five times.\n"
                "2. Press Tab to the Show a sample notification button and press Space. "
                "Focus goes back to the sample text.\n"
                "3. Keep still for 15 seconds. A Windows notification appears.\n"
                "Check whether it was spoken, whether it took the display, and whether "
                "the display came back to line 6 by itself."
            ),
            expect="the notification is spoken; the display returns to line 6 by itself.",
            after_message=True,
            build=_toast,
        )
    )
    _ = sample_lines  # imported for parity with the standard set's helpers
    return s
