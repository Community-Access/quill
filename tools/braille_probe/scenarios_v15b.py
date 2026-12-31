"""Version 1.5, second half: read-only boxes, self-speaking places, small faults.

R  read-only content that keeps its structure: six ways to show the same page
P  places in the editors that speak for themselves today, each built two ways:
   by message only (as today), and by moving the real caret or focus
Z  the smaller faults from braille.md N10, each beside a candidate fix
"""

from __future__ import annotations

import html
from collections.abc import Callable
from typing import Any

import wx
from braille_probe import BuildContext, Scenario, sample_lines, sample_text
from checks import READING_CHECKS
from surfaces import richfmt

G_READ = "1.5 Read-only boxes that keep structure"
G_SELF = "1.5 Places that speak for themselves"
G_FIX = "1.5 Smaller faults, each beside a candidate fix"

NATIVE_NOTE = "Tab and F6 both leave this box; Shift+F6 comes back.\n"

# ------------------------------------------------------------ the one page

_LINKS = [
    ("National forecast", "https://example.com/forecast"),
    ("Storm warnings", "https://example.com/warnings"),
]
_PLACES = ["Phoenix", "Tucson", "Flagstaff", "Yuma", "Prescott"]
_TABLE = [
    ["Place", "Sky", "Temperature"],
    ["Austin", "clear", "61 degrees"],
    ["Boston", "snow showers", "28 degrees"],
]
_FILL = sample_lines()[:20]


def page_blocks(stamp: str = "") -> list[tuple[str, Any]]:
    """The same page for every read-only candidate: about sixty lines."""
    blocks: list[tuple[str, Any]] = [
        ("h1", "Weather report" + stamp),
        ("h2", "Today"),
        ("p", "Sunny with light wind. See the National forecast and the Storm warnings."),
        ("list", _PLACES),
        ("h2", "By city"),
        ("table", _TABLE),
        ("h2", "The long range"),
    ]
    blocks += [("p", line) for line in _FILL]
    blocks += [("p", line.replace("Line", "Second page, line")) for line in _FILL]
    return blocks


def page_as_text(stamp: str = "") -> str:
    """Structure written as text: nothing here needs a reader to understand a style."""
    out: list[str] = []
    for kind, value in page_blocks(stamp):
        if kind == "h1":
            out += [f"Heading 1: {value}", ""]
        elif kind == "h2":
            out += ["", f"Heading 2: {value}", ""]
        elif kind == "list":
            out += [f"{n}. {item}" for n, item in enumerate(value, start=1)]
        elif kind == "table":
            head, *rows = value
            out.append("Table, 3 columns: " + ", ".join(head) + ".")
            out += ["Row: " + "; ".join(f"{h} {c}" for h, c in zip(head, row, strict=True)) + "."
                    for row in rows]  # fmt: skip
            out.append("End of table.")
        else:
            out.append(value)
    out += ["", "Links:"]
    out += [f"Link {n}: {name}" for n, (name, _) in enumerate(_LINKS, start=1)]
    return "\n".join(out)


def page_as_html(stamp: str = "") -> str:
    out = ["<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>",
           "<title>Weather report</title></head><body><main>"]  # fmt: skip
    for kind, value in page_blocks(stamp):
        if kind in ("h1", "h2"):
            out.append(f"<{kind}>{html.escape(value)}</{kind}>")
        elif kind == "list":
            out.append("<ol>" + "".join(f"<li>{html.escape(i)}</li>" for i in value) + "</ol>")
        elif kind == "table":
            head, *rows = value
            out.append("<table><caption>Weather by city</caption><tr>")
            out += [f"<th scope='col'>{html.escape(h)}</th>" for h in head]
            out.append("</tr>")
            for row in rows:
                cells = [f"<th scope='row'>{html.escape(row[0])}</th>"]
                cells += [f"<td>{html.escape(c)}</td>" for c in row[1:]]
                out.append("<tr>" + "".join(cells) + "</tr>")
            out.append("</table>")
        else:
            text = html.escape(value)
            for name, url in _LINKS:
                text = text.replace(name, f"<a href='{url}'>{name}</a>")
            out.append(f"<p>{text}</p>")
    out.append(
        "</main><script>document.addEventListener('keydown',function(e){"
        "if(e.key==='F6'&&window.probe){e.preventDefault();window.probe.postMessage('f6');}"
        "});</script></body></html>"
    )
    return "".join(out)


def _page_rich(surface: Any, stamp: str = "") -> dict[str, Any]:
    """The page in a RichEdit window with real heading styles and real links."""
    lines: list[tuple[str, str]] = []
    for kind, value in page_blocks(stamp):
        if kind == "list":
            lines += [("li", item) for item in value]
        elif kind == "table":
            lines += [("p", "\t".join(row)) for row in value]
        else:
            lines.append((kind, value))
    surface.set_read_only(False)
    surface.set_text("\n".join(text for _, text in lines) + "\n")
    hwnd = surface.hwnd
    position = 0
    first_item = last_item = -1
    styles = []
    for kind, text in lines:
        end = position + len(text)
        if kind in ("h1", "h2"):
            richfmt.set_heading(hwnd, position, end, 1 if kind == "h1" else 2)
            richfmt.set_chars(hwnd, position, end, bold=True, points=18 if kind == "h1" else 14)
            styles.append(richfmt.paragraph_style(hwnd, position))
        elif kind == "li":
            first_item = position if first_item < 0 else first_item
            last_item = end
        else:
            for name, _url in _LINKS:
                at = text.find(name)
                if at >= 0:
                    start = position + at
                    richfmt.set_chars(hwnd, start, start + len(name), link=True, underline=True)
        position = end + 1
    if first_item >= 0:
        richfmt.set_list(hwnd, first_item, last_item, numbered=True)
    richfmt.select(hwnd, 0, 0)
    surface.set_read_only(True)
    return {"heading_style_read_back": styles}


READ_STEPS = (
    "Every step in this group shows the same page: a title, headings, a paragraph "
    "with two links, a numbered list of five places, a small table and about forty "
    "more lines.\n"
    "1. Press Tab to move to the sample and press Down Arrow ten times, reading the "
    "display each time.\n"
    "2. Press Ctrl+End, then Ctrl+Home, then Page Down.\n"
    "3. Press Down Arrow three times, then press Alt+C (Change the text in 5 seconds). "
    "Focus comes back by itself. Keep still for 10 seconds: the title gains the word "
    "updated. Is the display still on your line?\n"
)


def _refresh_action(context: BuildContext, apply: Callable[[], None]) -> None:
    def change() -> None:
        context.refocus()

        def later() -> None:
            apply()
            context.note("text replaced, place kept")

        context.later(5000, later)

    context.action("&Change the text in 5 seconds", change)


def plain_with_links(context: BuildContext) -> wx.Window:
    context.label("Sample &text:")
    surface = context.make("wxplain", read_only=True, lines=9)
    surface.set_text(page_as_text())

    def refresh() -> None:
        start, end = surface.get_selection()
        surface.set_text(page_as_text(", updated"))
        surface.set_selection(start, end)

    _refresh_action(context, refresh)
    context.sizer.Add(wx.StaticText(context.parent, label="Lin&ks on this page:"), 0,
                      wx.LEFT | wx.RIGHT, 8)  # fmt: skip
    links = wx.ListBox(context.parent, choices=[name for name, _ in _LINKS], style=wx.LB_SINGLE)
    links.SetSelection(0)
    links.SetMinSize((-1, links.GetCharHeight() * 3))
    context.sizer.Add(links, 0, wx.EXPAND | wx.ALL, 8)
    context.watch(links)
    opener = wx.Button(context.parent, label="Open the chosen lin&k")
    context.sizer.Add(opener, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

    def open_link(_event: wx.Event) -> None:
        index = links.GetSelection()
        if index < 0:
            return
        name, url = _LINKS[index]
        # A test must not start a browser. Saying so is the whole result.
        context.note(f"link chosen: {name} ({url})")
        context.send("speak_only", f"{name} would open now. This is only a test.")

    opener.Bind(wx.EVT_BUTTON, open_link)
    links.Bind(wx.EVT_LISTBOX_DCLICK, open_link)
    links.Bind(
        wx.EVT_KEY_DOWN,
        lambda event: open_link(event) if event.GetKeyCode() == wx.WXK_RETURN else event.Skip(),
    )
    return surface.window


def rich_page(kind: str) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        context.label("Sample &text:")
        surface = context.make(kind, lines=9)
        context.facts.update(_page_rich(surface))

        def refresh() -> None:
            start, end = surface.get_selection()
            _page_rich(surface, ", updated")
            surface.set_selection(start, end)

        _refresh_action(context, refresh)
        return surface.window

    return build


def web_page(context: BuildContext) -> wx.Window:
    import wx.html2 as web

    if not web.WebView.IsBackendAvailable(web.WebViewBackendEdge):
        raise RuntimeError(
            "The Edge web view (WebView2) is not installed on this computer, so this "
            "step cannot be tested here"
        )
    context.label("Sample page:")
    view = web.WebView.New(context.parent, backend=web.WebViewBackendEdge)
    view.SetMinSize((-1, context.parent.GetCharHeight() * 12))
    context.sizer.Add(view, 1, wx.EXPAND | wx.ALL, 8)
    context.focus_target = view
    context.observed.unwatched = True
    frame = context.host

    def on_message(event: Any) -> None:
        if event.GetString() == "f6":
            context.note("F6 pressed inside the page")
            target = getattr(frame, "_widgets", {}).get("speech")
            if target:
                target.SetFocus()

    with_handler = False
    try:
        with_handler = bool(view.AddScriptMessageHandler("probe"))
        view.Bind(web.EVT_WEBVIEW_SCRIPT_MESSAGE_RECEIVED, on_message)
    except Exception as exc:  # noqa: BLE001
        context.note(f"script messages are not available: {exc!r}")
    view.Bind(web.EVT_WEBVIEW_LOADED, lambda _e: context.note("page loaded"))
    view.Bind(web.EVT_WEBVIEW_ERROR, lambda e: context.note(f"page error: {e.GetString()}"))
    view.SetPage(page_as_html(), "")

    def refresh() -> None:
        view.RunScriptAsync(
            "document.querySelector('h1').textContent = 'Weather report, updated';"
        )

    _refresh_action(context, refresh)
    context.facts.update(backend="Edge WebView2", f6_handler=with_handler)
    try:
        version = web.WebView.GetBackendVersionInfo(web.WebViewBackendEdge)
        context.facts["backend_version"] = str(version.ToString())
    except Exception as exc:  # noqa: BLE001 - the version is a nicety
        context.facts["backend_version"] = f"unknown ({type(exc).__name__})"
    return view


def list_page(context: BuildContext) -> wx.Window:
    context.label("Sample &list, one row for each line:")
    rows = page_as_text().split("\n")
    box = wx.ListBox(context.parent, choices=[row or " " for row in rows], style=wx.LB_SINGLE)
    box.SetSelection(0)
    box.SetMinSize((-1, box.GetCharHeight() * 10))
    context.add(box, grow=True)
    _refresh_action(context, lambda: box.SetString(0, "Heading 1: Weather report, updated"))
    return box


def long_plain(*, at_construction: bool) -> Callable[[BuildContext], Any]:
    def build(context: BuildContext) -> wx.Window:
        context.label("Sample &text:")
        lines = [
            f"Line {n} of 2000. Phoenix: sunny, 72 degrees, with a light wind from the west."
            for n in range(1, 2001)
        ]
        text = "\n".join(lines)
        style = wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP
        if at_construction:
            # What the family did before: wx cannot make a plain EDIT box with
            # more than 64 KB of starting text, and quietly builds RichEdit.
            # wx logs the failed first attempt; in a windowed program that
            # log would appear as a dialog over the test.
            quiet = wx.LogNull()
            box = wx.TextCtrl(context.parent, value=text, style=style)
            del quiet
        else:
            box = wx.TextCtrl(context.parent, style=style)
            box.SetValue(text)
        box.SetInsertionPoint(0)
        box.SetMinSize((-1, box.GetCharHeight() * 8 + 12))
        context.add(box, grow=True)
        context.facts.update(characters=len(text), text_at_construction=at_construction)
        return box

    return build


# ------------------------------------------------- self-speaking prototypes


def _editable(context: BuildContext, text: str = "") -> Any:
    context.label("Sample &text:")
    surface = context.make("wxplain")
    surface.set_text(text or sample_text() + "\n")
    return surface


def extend_selection(*, real: bool) -> Callable[[BuildContext], Any]:
    """F8 turns on a mode in which plain arrow keys extend the selection."""

    def build(context: BuildContext) -> wx.Window:
        surface = _editable(context)
        box = surface.window
        state = {"on": False, "anchor": 0}
        say = "speak_only" if real else "quill_service"

        def toggle() -> None:
            state["on"] = not state["on"]
            state["anchor"] = surface.get_selection()[1]
            context.send(say, "Extend selection on" if state["on"] else "Extend selection off")

        def on_key(event: wx.KeyEvent) -> None:
            code = event.GetKeyCode()
            moves = {wx.WXK_LEFT: (0, -1), wx.WXK_RIGHT: (0, 1), wx.WXK_UP: (-1, 0),
                     wx.WXK_DOWN: (1, 0)}  # fmt: skip
            if not state["on"] or code not in moves or event.HasAnyModifiers():
                event.Skip()
                return
            start, end = surface.get_selection()
            far = end if start == state["anchor"] else start
            lines = surface._lines()
            line, column = lines.line_column(far)
            down, across = moves[code]
            target = lines.offset_of(line + down, column) if down else far + across
            target = max(0, min(target, lines.length))
            low, high = sorted((state["anchor"], target))
            # The control really holds the selection either way. What differs
            # is whether the announcement also goes to the display.
            box.SetSelection(lines.to_native(low), lines.to_native(high))
            if target < state["anchor"]:
                box.SetSelection(lines.to_native(high), lines.to_native(low))
            chosen = surface.get_text()[low:high].replace("\n", " ")
            context.send(say, f"selected {chosen[-40:]}" if chosen else "nothing selected")

        box.Bind(wx.EVT_KEY_DOWN, on_key)
        context.on_key("F8", toggle)
        context.facts["announcement"] = "speech only" if real else "speech and braille message"
        return box

    return build


_WORDS = sorted(
    "forecast foggy flagstaff freezing phoenix precipitation pressure rainfall rainbow "
    "snowfall sunny sunrise sunset temperature thunderstorm tornado tucson weather windy".split()
)


def _prefix(surface: Any) -> str:
    text = surface.get_text()
    caret = surface.get_selection()[1]
    start = caret
    while start and text[start - 1].isalpha():
        start -= 1
    return text[start:caret].lower()


def _matches(surface: Any) -> list[str]:
    prefix = _prefix(surface)
    return [word for word in _WORDS if len(prefix) >= 2 and word.startswith(prefix)]


def _accept(surface: Any, word: str) -> None:
    prefix = _prefix(surface)
    lines = surface._lines()
    caret = surface.get_selection()[1]
    surface.window.SetInsertionPoint(lines.to_native(caret))
    surface.window.WriteText(word[len(prefix) :] + " ")


def prediction_by_message(context: BuildContext) -> wx.Window:
    surface = _editable(context, "Type here: ")
    surface.window.SetInsertionPointEnd()
    state = {"index": 0}

    def offer(step: int) -> None:
        found = _matches(surface)
        if not found:
            context.send("quill_service", "No suggestions")
            return
        state["index"] = (state["index"] + step) % len(found)
        context.send("quill_service", f"{found[state['index']]}, {state['index'] + 1} of {len(found)}")

    def accept() -> None:
        found = _matches(surface)
        if found:
            word = found[state["index"] % len(found)]
            _accept(surface, word)
            context.send("quill_service", f"{word} inserted")
            state["index"] = 0

    context.on_key("F7", lambda: offer(1))
    context.on_key("F7", lambda: offer(-1), shift=True)
    context.on_key("F8", accept)
    return surface.window


def prediction_by_list(context: BuildContext) -> wx.Window:
    surface = _editable(context, "Type here: ")
    surface.window.SetInsertionPointEnd()
    context.sizer.Add(wx.StaticText(context.parent, label="&Word suggestions:"), 0,
                      wx.LEFT | wx.RIGHT, 8)  # fmt: skip
    box = wx.ListBox(context.parent, style=wx.LB_SINGLE)
    box.SetMinSize((-1, box.GetCharHeight() * 5))
    context.sizer.Add(box, 0, wx.EXPAND | wx.ALL, 8)
    context.watch(box)

    def open_list() -> None:
        found = _matches(surface)
        box.Set(found or ["No suggestions"])
        box.SetSelection(0)
        box.SetFocus()

    def on_key(event: wx.KeyEvent) -> None:
        code = event.GetKeyCode()
        if code == wx.WXK_RETURN:
            word = box.GetStringSelection()
            if word and word != "No suggestions":
                _accept(surface, word)
                context.note(f"{word} inserted from the list")
            surface.focus()
        elif code == wx.WXK_ESCAPE:
            surface.focus()
        else:
            event.Skip()

    box.Bind(wx.EVT_KEY_DOWN, on_key)
    context.on_key("F7", open_list)
    return surface.window


_CODES = [
    "[Heading 1 on]Weather report[Heading 1 off]",
    "[Paragraph]Sunny with [Bold on]light[Bold off] wind in the valleys.",
    "[Paragraph][Italic on]Clear[Italic off] tonight, low 48 degrees.",
    "[List item]Phoenix, sunny, 72 degrees",
    "[List item]Tucson, sunny, 70 degrees",
    "[Table row][Cell]Austin[Cell]clear[Cell]61 degrees",
    "[Page break]",
    "[Paragraph]Tomorrow: cloudy, rain after noon.",
]


def codes_by_message(context: BuildContext) -> wx.Window:
    """A view that draws its own lines and speaks them: no real caret anywhere."""
    context.label("Sample codes view:")
    panel = wx.Window(context.parent, style=wx.WANTS_CHARS | wx.BORDER_SIMPLE)
    panel.SetName("Reveal codes")
    shown = wx.StaticText(panel, label=_CODES[0], pos=(6, 6))
    panel.SetMinSize((-1, shown.GetCharHeight() * 3))
    state = {"line": 0}

    def on_key(event: wx.KeyEvent) -> None:
        code = event.GetKeyCode()
        if code in (wx.WXK_UP, wx.WXK_DOWN):
            step = 1 if code == wx.WXK_DOWN else -1
            state["line"] = max(0, min(len(_CODES) - 1, state["line"] + step))
            shown.SetLabel(_CODES[state["line"]])
            context.send("quill_service", _CODES[state["line"]])
        elif code == wx.WXK_TAB:
            panel.Navigate(0 if event.ShiftDown() else wx.NavigationKeyEvent.IsForward)
        else:
            event.Skip()

    panel.Bind(wx.EVT_KEY_DOWN, on_key)
    context.add(panel, grow=False)
    context.facts["view"] = "self-drawn window, lines sent as messages"
    return panel


def codes_by_caret(context: BuildContext) -> wx.Window:
    context.label("Sample &text, the codes view:")
    surface = context.make("wxplain", read_only=True)
    surface.set_text("\n".join(_CODES))
    context.facts["view"] = "read-only plain edit box; the reader follows its real caret"
    return surface.window


# ------------------------------------------------- faults beside their fixes

FIRST = "&First control, as the apps have it today:"
SECOND = "S&econd control, the candidate fix:"
FIX_CHECKS = ("fault_seen", "fix_works")


def _pair_label(context: BuildContext, text: str) -> None:
    context.sizer.Add(wx.StaticText(context.parent, label=text), 0, wx.TOP | wx.LEFT | wx.RIGHT, 8)


def _time_text(seconds: int) -> tuple[str, str]:
    spoken = f"{seconds // 60} minutes {seconds % 60} seconds of 60 minutes"
    return spoken, f"{seconds // 60}:{seconds % 60:02d} of 60:00"


def time_slider_pair(context: BuildContext) -> wx.Window:
    from quill.ui.time_slider_accessible import speak_time_value

    _pair_label(context, FIRST)
    first = wx.Slider(context.parent, value=600, minValue=0, maxValue=3600)
    first.SetMinSize((first.FromDIP(300), -1))
    context.facts["speak_time_value"] = speak_time_value(
        first, "Position", lambda: _time_text(first.GetValue())[0]
    )
    context.add(first)
    _pair_label(context, SECOND)
    second = wx.Slider(context.parent, value=600, minValue=0, maxValue=3600)
    second.SetMinSize((second.FromDIP(300), -1))
    second.SetName("Position")

    def changed(event: wx.Event) -> None:
        event.Skip()
        spoken, short = _time_text(second.GetValue())
        context.send("short_form", f"{spoken}|{short}")

    second.Bind(wx.EVT_SLIDER, changed)
    context.sizer.Add(second, 0, wx.ALL, 8)
    context.watch(second)
    return first


def progress_pair(context: BuildContext) -> wx.Window:
    _pair_label(context, "First control, as the apps have it today: a progress bar.")
    start = wx.Button(context.parent, label="Start the &first download")
    context.add(start)
    bar = wx.Gauge(context.parent, range=100)
    bar.SetMinSize((bar.FromDIP(300), -1))
    context.sizer.Add(bar, 0, wx.ALL, 8)
    start.Bind(
        wx.EVT_BUTTON,
        lambda _e: [context.later(n * 800, lambda v=n * 10: bar.SetValue(v)) for n in range(1, 11)],
    )
    _pair_label(context, "Second control, the candidate fix: a field you can read.")
    again = wx.Button(context.parent, label="Start the s&econd download")
    context.sizer.Add(again, 0, wx.ALL, 8)
    context.sizer.Add(wx.StaticText(context.parent, label="Pro&gress:"), 0, wx.LEFT | wx.RIGHT, 8)
    field = _TabReadOnly(context.parent, value="Not started")
    field.SetMinSize((field.GetCharWidth() * 40, -1))
    context.sizer.Add(field, 0, wx.ALL, 8)
    context.watch(field)

    def tick(value: int) -> None:
        field.SetValue(f"Download: {value} percent" if value < 100 else "Download finished")
        if value in (50, 100):
            text = "Download finished|done" if value == 100 else f"Download {value} percent|{value}%"
            context.send("short_form", text)

    def run(_event: wx.Event) -> None:
        field.SetFocus()
        for n in range(1, 11):
            context.later(n * 800, lambda v=n * 10: tick(v))

    again.Bind(wx.EVT_BUTTON, run)
    return start


class _TabReadOnly(wx.TextCtrl):
    """A read-only single-line field that Tab does stop on.

    wx leaves a read-only single-line box out of the Tab order, so a keyboard
    user never finds it. This is the whole fix."""

    def __init__(self, parent: wx.Window, value: str = "") -> None:
        super().__init__(parent, value=value, style=wx.TE_READONLY)

    def AcceptsFocusFromKeyboard(self) -> bool:  # noqa: N802
        return True


def decimal_pair(context: BuildContext) -> wx.Window:
    _pair_label(context, FIRST)
    first = wx.SpinCtrlDouble(context.parent, min=0, max=10, initial=2.5, inc=0.1)
    first.SetDigits(1)
    context.add(first)
    _pair_label(context, SECOND)
    second = wx.TextCtrl(context.parent, value="2.5")
    second.SetName("Amount")

    def on_key(event: wx.KeyEvent) -> None:
        code = event.GetKeyCode()
        if code not in (wx.WXK_UP, wx.WXK_DOWN):
            event.Skip()
            return
        try:
            value = float(second.GetValue())
        except ValueError:
            value = 0.0
        value = max(0.0, min(10.0, round(value + (0.1 if code == wx.WXK_UP else -0.1), 1)))
        second.SetValue(f"{value:.1f}")
        second.SelectAll()
        context.send("speak_only", f"{value:.1f}")

    second.Bind(wx.EVT_KEY_DOWN, on_key)
    context.sizer.Add(second, 0, wx.ALL, 8)
    context.watch(second)
    return first


def multi_select_pair(context: BuildContext) -> wx.Window:
    from scenarios_standard import ROWS

    _pair_label(context, FIRST)
    first = wx.ListBox(context.parent, choices=ROWS[:8], style=wx.LB_EXTENDED)
    first.SetMinSize((-1, first.GetCharHeight() * 5))
    context.add(first, grow=True)
    _pair_label(context, SECOND)
    second = wx.ListBox(context.parent, choices=ROWS[:8], style=wx.LB_EXTENDED)
    second.SetMinSize((-1, second.GetCharHeight() * 5))
    seen: set[int] = set()

    def changed(event: wx.Event) -> None:
        event.Skip()
        now = set(second.GetSelections())
        added, removed = now - seen, seen - now
        seen.clear()
        seen.update(now)
        if len(added) == 1 and not removed and len(now) > 1:
            context.send("short_form", f"selected, {len(now)} selected|sel {len(now)}")
        elif len(removed) == 1 and not added:
            context.send("short_form", f"not selected, {len(now)} selected|sel {len(now)}")

    second.Bind(wx.EVT_LISTBOX, changed)
    context.sizer.Add(second, 1, wx.EXPAND | wx.ALL, 8)
    context.watch(second)
    return first


def tab_box_pair(context: BuildContext) -> wx.Window:
    _pair_label(context, FIRST)
    first = wx.TextCtrl(context.parent, style=wx.TE_MULTILINE | wx.TE_PROCESS_TAB)
    first.SetValue("Tab types a tab in this box.\nLine 2.\n")
    first.SetMinSize((-1, first.GetCharHeight() * 4))
    context.add(first, grow=True)
    _pair_label(context, SECOND)
    surface = context.make("rawedit", process_tab=True, lines=4)
    surface.set_text("Tab types a tab in this box too.\nLine 2.\n")
    context.focus_target = first
    context.facts["second"] = "raw EDIT; Ctrl+Tab and F6 are caught before the box sees them"
    return first


def read_only_line_pair(context: BuildContext) -> wx.Window:
    _pair_label(context, FIRST)
    first = wx.TextCtrl(context.parent, value="Version 4.0.0, first control", style=wx.TE_READONLY)
    first.SetMinSize((first.GetCharWidth() * 40, -1))
    context.add(first)
    _pair_label(context, SECOND)
    second = _TabReadOnly(context.parent, value="Version 4.0.0, second control")
    second.SetMinSize((second.GetCharWidth() * 40, -1))
    context.sizer.Add(second, 0, wx.ALL, 8)
    context.watch(second)
    context.facts["second"] = "AcceptsFocusFromKeyboard returns True"
    return first


def page_down_pair(context: BuildContext) -> wx.Window:
    text = "\n".join(
        f"Line {n} of 300. Phoenix: sunny, {40 + n % 50} degrees." for n in range(1, 301)
    )
    style = wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP
    _pair_label(context, FIRST)
    first = wx.TextCtrl(context.parent, style=style)
    first.SetValue(text)
    first.SetInsertionPoint(0)
    first.SetMinSize((-1, first.GetCharHeight() * 5))
    context.add(first, grow=True)
    _pair_label(context, SECOND)
    second = wx.TextCtrl(context.parent, style=style)
    second.SetValue(text)
    second.SetInsertionPoint(0)
    second.SetMinSize((-1, second.GetCharHeight() * 5))

    def on_key_up(event: wx.KeyEvent) -> None:
        event.Skip()
        if event.GetKeyCode() in (wx.WXK_PAGEDOWN, wx.WXK_PAGEUP):
            line = second.PositionToXY(second.GetInsertionPoint())[-1]
            context.send("speak_only", second.GetLineText(line))

    context.sizer.Add(second, 1, wx.EXPAND | wx.ALL, 8)
    context.watch(second)
    second.Bind(wx.EVT_KEY_UP, on_key_up)
    return first


# ---------------------------------------------------------------- scenarios


def more_scenarios() -> list[Scenario]:
    s: list[Scenario] = []

    def reading(id_: str, title: str, what: str, steps: str, build: Any, **kw: Any) -> None:
        s.append(Scenario(id=id_, group=G_READ, title=title, what=what, steps=steps,
                          build=build, **kw))  # fmt: skip

    reading(
        "R01", "Plain box, structure written as text, links in a list beside it",
        "surfaces.wxplain read-only, filled after creation + wx.ListBox of links + Open button",
        READ_STEPS + "4. Press Tab to the Links list (Alt+K), choose a link with the arrow "
        "keys and press Enter. The tool says it would open. Was that easy to find and do?",
        plain_with_links,
        checks=("cell_start", "cursor_on_char", "routing", "follows_keys", "refresh_place",
                "link_open"),
        expect="headings read as Heading 1: and Heading 2:, table rows as sentences, and "
        "every line is on the display.",
    )  # fmt: skip
    rich_checks = ("follows_keys", "refresh_place", "heading_spoken", "link_spoken")
    reading(
        "R02", "Read-only older rich edit box with real headings and links",
        "surfaces.rich20 read-only, PFM_STYLE headings, numbered list, CFE_LINK",
        NATIVE_NOTE + READ_STEPS + "4. Did your screen reader say heading on the "
        "headings and link on the links, by itself?",
        rich_page("rich20"), checks=rich_checks,
    )  # fmt: skip
    reading(
        "R03", "Read-only rich edit box of today's kind with real headings and links",
        "surfaces.rich50 read-only, PFM_STYLE headings, numbered list, CFE_LINK",
        READ_STEPS + "4. Did your screen reader say heading on the headings and link on "
        "the links, by itself?",
        rich_page("rich50"), checks=rich_checks,
    )  # fmt: skip
    reading(
        "R04", "A web view showing the same page as real HTML",
        "wx.html2.WebView, Edge WebView2 backend; h1, h2, a, ol, table with th. No script "
        "or add-on in the screen reader",
        "This sample is a small web page inside the tool. Use your screen reader as you "
        "would in a browser.\n"
        "1. Press Tab to move into the page. Does your reader start reading it?\n"
        "2. Press H to move by heading, T to jump to the table, and K or Tab for the links.\n"
        "3. In the table, press Ctrl+Alt+Right Arrow and Ctrl+Alt+Down Arrow. Is each "
        "cell read with its headers?\n"
        "4. Read a few lines with Down Arrow, watching the display. Are headings and "
        "links marked?\n"
        "5. Press F6 to come back out to the questions. If F6 does nothing, try Tab "
        "until you leave the page, and say so in the answers.",
        web_page,
        checks=("web_focus", "web_quick_keys", "web_table", "web_exit"),
        expect="the page reads like a web page: headings, links, list and table are all "
        "announced and shown, and F6 leaves it.",
    )  # fmt: skip
    reading(
        "R05", "A list with one row for each line of the page",
        "wx.ListBox LB_SINGLE, one row per line of the text version",
        "1. Press Tab to move to the list and press Down Arrow ten times.\n"
        "2. Press End, then Home.\n"
        "3. Press Down Arrow three times, then Alt+C. Focus comes back. Keep still for 10 "
        "seconds while the first row changes. Is the display still on your row?\n"
        "For the question about Ctrl+Home and Page Down, answer for Home, End and Page Down.",
        list_page, checks=("follows_keys", "refresh_place"),
    )  # fmt: skip
    long_steps = (
        "This box holds 2000 numbered lines, about 160,000 characters.\n"
        "1. Press Tab to move to the sample text and press Down Arrow five times.\n"
        "2. Press Page Down three times, then Ctrl+End, then Ctrl+Home."
    )
    reading(
        "R06", "A long plain reading box, filled after it is created",
        "wx.TextCtrl TE_MULTILINE|TE_READONLY, 160 KB set with SetValue (stays EDIT)",
        long_steps + "\nThen a routing key, as in the other steps.", long_plain(at_construction=False),
        checks=READING_CHECKS,
    )  # fmt: skip
    reading(
        "R07", "The same long text given when the box is created",
        "wx.TextCtrl TE_MULTILINE|TE_READONLY, 160 KB passed as value= (wx builds RichEdit)",
        long_steps + "\nThe tool records which kind of box Windows really made.",
        long_plain(at_construction=True),
    )  # fmt: skip

    def prototype(id_: str, title: str, what: str, steps: str, build: Any, **kw: Any) -> None:
        s.append(Scenario(id=id_, group=G_SELF, title=title, what=what, steps=steps,
                          build=build, **kw))  # fmt: skip

    extend = (
        "1. Press Tab to move to the sample text and press Down Arrow twice.\n"
        "2. Press F8 to turn on Extend Selection.\n"
        "3. Press Right Arrow five times, then Down Arrow once. Each key extends the "
        "selection and the tool says what is selected.\n"
        "4. Press F8 again to turn it off.\n"
        "After each key, what does the display show: your line with the selection "
        "marked, or the message?"
    )
    prototype("P01", "Extend Selection Mode, announced by a message (as today)",
              "surfaces.wxplain; arrows extend the selection; AnnouncementService speaks "
              "and brailles it", extend, extend_selection(real=False), after_message=True)  # fmt: skip
    prototype("P02", "Extend Selection Mode, speech only, display left on the text",
              "surfaces.wxplain; arrows extend the selection; speech only, nothing sent "
              "to braille", extend, extend_selection(real=True))  # fmt: skip
    predict = (
        "1. Press Tab to move to the sample text. The caret is at the end.\n"
        "2. Type the letters su. Words that start with su are: sunny, sunrise, sunset.\n"
    )
    prototype("P03", "Word prediction, offered by messages (as today)",
              "surfaces.wxplain; F7 and Shift+F7 announce a suggestion, F8 inserts it",
              predict + "3. Press F7 to hear the first suggestion, F7 again for the next.\n"
              "4. Press F8 to insert it.\n"
              "Could you read each suggestion on the display, and did the display come "
              "back to your line?", prediction_by_message, after_message=True)  # fmt: skip
    prototype("P04", "Word prediction, in a real list that takes focus",
              "surfaces.wxplain; F7 moves focus to a wx.ListBox, Enter inserts, Escape returns",
              predict + "3. Press F7. Focus moves to a list of suggestions.\n"
              "4. Arrow to one and press Enter. It is inserted and focus returns to the "
              "text. Escape returns without inserting.\n"
              "Could you read each suggestion on the display, and was the text right "
              "when you came back?", prediction_by_list)  # fmt: skip
    codes = (
        "This is a view of a document with its formatting written out as codes.\n"
        "1. Press Tab to move to the codes view.\n"
        "2. Press Down Arrow through all eight lines, then Up Arrow twice.\n"
    )
    prototype("P05", "A codes view that speaks each line itself (as today)",
              "self-drawn wx.Window; each line sent through AnnouncementService",
              codes + "Could you read each line on the display? Could you move along a "
              "line with the display's own keys?", codes_by_message, after_message=True)  # fmt: skip
    prototype("P06", "A codes view that is a real read-only text box",
              "surfaces.wxplain read-only; the reader follows the real caret",
              codes + "3. Press Right Arrow a few times.\n"
              "Could you read each line on the display, with the cursor following?",
              codes_by_caret)  # fmt: skip

    def fix(id_: str, title: str, what: str, steps: str, build: Any) -> None:
        s.append(Scenario(id=id_, group=G_FIX, title=title, what=what, steps=steps,
                          build=build, checks=FIX_CHECKS))  # fmt: skip

    both = (
        "\nThen answer two questions: whether the first control showed the fault, and "
        "whether the second control worked. Use the Speech and Braille questions for "
        "the second control."
    )
    fix("Z01", "A slider that should read a time",
        "first: wx.Slider + time_slider_accessible; second: wx.Slider + spoken time and a "
        "short flash on every change",
        "Both sliders are a playback position, at 10 minutes of 60.\n"
        "1. Press Tab to the first slider (Alt+F). Press Right Arrow three times. Do "
        "speech and the display give a time, or a percentage or bare number?\n"
        "2. Press Tab to the second slider (Alt+E). Press Right Arrow three times. Speech "
        "should say 10 minutes 1 seconds of 60 minutes and the display should flash "
        "10:01 of 60:00." + both, time_slider_pair)  # fmt: skip
    fix("Z02", "Progress you can read in braille",
        "first: wx.Gauge; second: a read-only field that Tab reaches, updated every "
        "tenth, with a flash at half and at the end",
        "1. Press Alt+F (Start the first download) and keep still for 10 seconds. Did "
        "speech or the display tell you anything about its progress?\n"
        "2. Press Alt+E (Start the second download). Focus moves to the Progress field. "
        "Keep still for 10 seconds. Does the display show the percentage as it changes? "
        "Did you hear Download 50 percent and Download finished?" + both, progress_pair)  # fmt: skip
    fix("Z03", "A decimal number box you can type in after Home",
        "first: wx.SpinCtrlDouble; second: wx.TextCtrl with Up and Down handled by the tool",
        "Both boxes hold 2.5.\n"
        "1. Tab to the first box (Alt+F). Press Home, then type 7. Did the 7 go in at the "
        "start, giving 72.5 or similar? Press Up Arrow twice.\n"
        "2. Tab to the second box (Alt+E). Press Home, type 7, then delete it. Press Up "
        "Arrow twice: it should say 2.6, then 2.7, and the display should show the same."
        + both, decimal_pair)  # fmt: skip
    fix("Z04", "Choosing several rows with Ctrl+Space",
        "first: wx.ListBox LB_EXTENDED; second: the same plus spoken state and a short "
        "flash of the count",
        "1. Tab to the first list (Alt+F). Hold Ctrl and press Down Arrow twice, then "
        "Ctrl+Space. Were you told the row was selected?\n"
        "2. Tab to the second list (Alt+E) and do the same. You should hear selected, 2 "
        "selected, and the display should flash sel 2 and return to the row. Press "
        "Ctrl+Space again: not selected." + both, multi_select_pair)  # fmt: skip
    fix("Z05", "Leaving a box where Tab types a tab",
        "first: wx.TextCtrl TE_MULTILINE|TE_PROCESS_TAB; second: raw EDIT, Ctrl+Tab and F6 "
        "caught in its window procedure",
        "In both boxes the Tab key types a tab character.\n"
        "1. Press Shift+F6 to enter the first box. Press Tab once: a tab is typed. Now "
        "try to leave with F6, then with Ctrl+Tab. The fault is being unable to leave.\n"
        "2. Press Alt+E, or Tab on, to reach the second box. Press Tab once, then leave "
        "with Ctrl+Tab. Come back with Shift+Tab and leave with F6." + both, tab_box_pair)  # fmt: skip
    fix("Z06", "A read-only single-line field that Tab stops on",
        "first: wx.TextCtrl TE_READONLY; second: the same with AcceptsFocusFromKeyboard",
        "1. From the instructions press Tab. The fault is that focus skips the first "
        "field. Where did focus land?\n"
        "2. Keep pressing Tab. Does focus stop on the second field, and can you read it "
        "with the arrow keys and on the display?" + both, read_only_line_pair)  # fmt: skip
    fix("Z07", "Page Down that says where you landed",
        "first: plain read-only box; second: the same, and the tool speaks the new line "
        "after Page Down or Page Up",
        "Both boxes hold 300 numbered lines.\n"
        "1. Tab to the first box (Alt+F). Press Page Down three times. Did speech say "
        "anything each time?\n"
        "2. Tab to the second box (Alt+E). Press Page Down three times. The tool speaks "
        "the line you land on. Was it spoken once only, and is the display on that line?"
        + both, page_down_pair)  # fmt: skip
    _ = sample_text
    return s
