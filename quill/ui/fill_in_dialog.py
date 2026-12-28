"""Ask for an expansion's fill-in fields.

One labelled control per question, in the order the template asks for them,
with the first one focused. Deliberately a plain vertical form: a screen reader
reads label then value down the dialog, Tab moves between them, and Enter
accepts -- nothing to explore, nothing to discover.

The form reads like the document (IW-TPL-9): a text box, a box of several
lines, a number, a date picker, a choice, a list to pick several from, or a
check box for an optional section, each where the template has it. A question
inside a section that is switched off -- an unticked optional section, the
other branch of an ``if`` -- is dimmed, and Tab skips it. Repeating rows get an
"Add another" button, and Review reads the finished text before anything is
typed (IW-SR-4).

Shared by QUILL's editor, QUILL Lite and Quill Inkwell so a template behaves
identically wherever it is used.

Hardened dialog (A11Y-4): exposes show() and close(); callers never touch the
inner wx.Dialog.
"""

from __future__ import annotations

import datetime

import wx
import wx.adv

from quill.core.expansion.fields import PICK_SEPARATOR, FieldSpec
from quill.core.expansion.template_fill import active_keys, initial_value
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip
from quill.ui.spoken_name import set_spoken_name

#: Above this many fields the form scrolls rather than growing off-screen.
_SCROLL_AFTER = 6

#: What the form's extra buttons end it with, so the prompt can act and reopen.
ID_REVIEW = 6990
_ADD_ROW_BASE = 7000


class FillInDialog:
    """Collects one value per field. :attr:`values` is keyed by ``FieldSpec.key``."""

    def __init__(
        self,
        parent: object,
        specs: list[FieldSpec],
        *,
        title: str = "Fill In",
        values: dict[str, str] | None = None,
        review: bool = False,
    ) -> None:
        self._specs = specs
        self._controls: list[wx.Window] = []
        self._start = dict(values or {})
        self.repeats = [spec for spec in specs if spec.kind == "repeat"]

        self.dialog = wx.Dialog(
            parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        asked = [spec for spec in specs if spec.kind != "repeat"]
        height = min(140 + 46 * len(asked), 480)
        self.dialog.SetMinSize(wx.Size(dip(self.dialog, 420), dip(self.dialog, height)))

        root = wx.BoxSizer(wx.VERTICAL)
        host: wx.Window = self.dialog
        if len(asked) > _SCROLL_AFTER:
            panel = wx.ScrolledWindow(self.dialog, style=wx.TAB_TRAVERSAL | wx.VSCROLL)
            panel.SetScrollRate(0, 12)
            panel.SetName("Fields")
            host = panel

        grid = wx.FlexGridSizer(cols=2, hgap=8, vgap=8)
        grid.AddGrowableCol(1)
        for spec in specs:
            if spec.kind == "repeat":
                self._controls.append(None)  # type: ignore[arg-type]
                continue
            if spec.kind == "optional":
                grid.Add((0, 0))
            else:
                # A field name comes from the template, not a wx mnemonic.
                caption = spec.caption.replace("&", "&&")
                grid.Add(wx.StaticText(host, label=f"{caption}:"), 0, wx.ALIGN_CENTER_VERTICAL)
            field = self._build(host, spec)
            # The visible label and the accessible name agree, so speech and
            # braille match what is on screen.
            field.SetName(spec.caption)
            set_spoken_name(field, spec.caption)
            grid.Add(field, 1, wx.EXPAND)
            self._controls.append(field)

        if host is self.dialog:
            root.Add(grid, 1, wx.EXPAND | wx.ALL, 12)
        else:
            host.SetSizer(grid)
            root.Add(host, 1, wx.EXPAND | wx.ALL, 12)

        extras = wx.BoxSizer(wx.HORIZONTAL)
        for index, spec in enumerate(self.repeats):
            # One access key for the first only: two would collide (GATE-14).
            prefix = "&Add another" if index == 0 else "Add another"
            add = wx.Button(self.dialog, _ADD_ROW_BASE + index, label=f"{prefix} {spec.label}")
            add.SetHelpText(
                f"Adds one more {spec.label} row to the form. What you have typed so far is kept."
            )
            add.Bind(wx.EVT_BUTTON, self._on_extra)
            extras.Add(add, 0, wx.RIGHT, 8)
        if review:
            review_button = wx.Button(self.dialog, ID_REVIEW, label="&Review")
            review_button.SetHelpText(
                "Reads the finished text, keys and all, before anything is typed. "
                "Close it to come back to the form."
            )
            review_button.Bind(wx.EVT_BUTTON, self._on_extra)
            extras.Add(review_button, 0)
        if extras.GetItemCount():
            root.Add(extras, 0, wx.LEFT | wx.RIGHT, 12)

        buttons = self.dialog.CreateButtonSizer(wx.OK | wx.CANCEL)
        if buttons is not None:
            # Among the dialog's own buttons: a spin control's inner arrows can
            # carry the same id, and FindWindowById would hand those back.
            ok_btn = next(
                (
                    child
                    for child in self.dialog.GetChildren()
                    if isinstance(child, wx.Button) and child.GetId() == wx.ID_OK
                ),
                None,
            )
            if ok_btn is not None:
                ok_btn.SetLabel("&Insert")
                ok_btn.SetDefault()
            root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)

        self.dialog.SetSizer(root)
        self.dialog.Layout()
        apply_modal_ids(
            self.dialog,
            affirmative_id=wx.ID_OK,
            affirmative_label="Insert",
            cancel_id=wx.ID_CANCEL,
        )
        self._refresh_enabled()
        first = next(
            (i for i, c in enumerate(self._controls) if c is not None and c.IsEnabled()), None
        )
        if first is not None:
            self._focus(first)

    def _start_value(self, spec: FieldSpec) -> str:
        return self._start.get(spec.key, initial_value(spec))

    def _build(self, host: wx.Window, spec: FieldSpec) -> wx.Window:  # noqa: PLR0915
        """The control for one question, each kind with its own help."""
        start = self._start_value(spec)
        if spec.kind == "optional":
            box = wx.CheckBox(host, label=spec.label.replace("&", "&&"))
            box.SetValue(start.strip().lower() in ("yes", "y", "true", "1", "on", "ticked"))
            box.SetHelpText(
                f"Tick to include the section {spec.label}. Unticked, it and its "
                "questions are left out, and Tab skips them."
            )
            box.Bind(wx.EVT_CHECKBOX, lambda _e: self._refresh_enabled())
            return box
        if spec.kind == "area":
            area = wx.TextCtrl(host, value=start, style=wx.TE_MULTILINE)
            area.SetMinSize(wx.Size(-1, dip(host, 72)))
            area.SetHelpText(
                f"Type what goes in for {spec.label}. Enter makes a new line; "
                "Tab or Ctrl+Enter moves to the next question."
            )
            area.Bind(wx.EVT_KEY_DOWN, self._on_area_key)
            return area
        if spec.kind == "number":
            places = spec.places if spec.places is not None else _places_of(start)
            spin = wx.SpinCtrlDouble(host, min=-1e9, max=1e9, initial=_as_float(start), inc=1)
            spin.SetDigits(places)
            spin.SetHelpText(
                f"A number for {spec.label}. Type it, or use the Up and Down arrow keys."
            )
            return spin
        if spec.kind == "date":
            picker = wx.adv.DatePickerCtrl(host, style=wx.adv.DP_DROPDOWN | wx.adv.DP_SHOWCENTURY)
            picker.SetValue(_wx_date(start))
            picker.SetHelpText(
                f"The date for {spec.label}. The arrow keys change the part of the "
                "date you are on; Left and Right move between day, month and year."
            )
            return picker
        if spec.kind == "choices":
            listbox = wx.ListBox(host, choices=list(spec.choices), style=wx.LB_MULTIPLE)
            picked = set(start.split(PICK_SEPARATOR)) if start else set()
            for index, option in enumerate(spec.choices):
                if option in picked:
                    listbox.SetSelection(index)
            listbox.SetHelpText(
                f"Pick any of these for {spec.label}. The arrow keys move through "
                "them and Space picks or unpicks the one you are on."
            )
            return listbox
        if spec.is_choice:
            # A question whose answer is one of a known few offers them:
            # picking is one arrow key, and typing "Second reminder"
            # exactly right is a spelling test nobody asked to sit.
            choice = wx.Choice(host, choices=list(spec.choices))
            choice.SetSelection(spec.choices.index(start) if start in spec.choices else 0)
            choice.SetHelpText(
                f"Choose what goes in for {spec.label}. The arrow keys move through "
                "the choices; Enter puts the text in."
            )
            choice.Bind(wx.EVT_CHOICE, lambda _e: self._refresh_enabled())
            return choice
        field = wx.TextCtrl(host, value=start, style=wx.TE_PROCESS_ENTER)
        field.SetHelpText(
            f"Type what goes in for {spec.label}. Enter moves to the next box, "
            "and on the last one puts the text in; Escape puts nothing in."
        )
        field.Bind(wx.EVT_TEXT_ENTER, self._on_enter)
        return field

    def _focus(self, index: int) -> None:
        """Focus a field, selecting its text where there is text to select."""
        control = self._controls[index]
        control.SetFocus()
        select_all = getattr(control, "SelectAll", None)
        if callable(select_all) and isinstance(control, wx.TextCtrl):
            select_all()

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()

    @property
    def values(self) -> dict[str, str]:
        out = dict(self._start)
        for spec, control in zip(self._specs, self._controls, strict=False):
            if control is None:
                out.setdefault(spec.key, self._start_value(spec))
                continue
            out[spec.key] = self._value_of(control, spec)
        return out

    @staticmethod
    def _value_of(control: wx.Window, spec: FieldSpec | None = None) -> str:
        """What a field currently says, whichever kind of field it is."""
        if isinstance(control, wx.CheckBox):
            return "yes" if control.GetValue() else "no"
        if isinstance(control, wx.adv.DatePickerCtrl):
            value = control.GetValue()
            return datetime.date(value.GetYear(), value.GetMonth() + 1, value.GetDay()).isoformat()
        if isinstance(control, wx.SpinCtrlDouble):
            places = control.GetDigits()
            return f"{control.GetValue():.{places}f}"
        if isinstance(control, wx.ListBox):
            return PICK_SEPARATOR.join(control.GetString(i) for i in control.GetSelections())
        get_string_selection = getattr(control, "GetStringSelection", None)
        if callable(get_string_selection) and not hasattr(control, "SelectAll"):
            return str(get_string_selection())
        return str(control.GetValue())

    def _refresh_enabled(self) -> None:
        """Dim, and so take out of Tab, every question whose section is off."""
        live = active_keys(self._specs, self.values)
        for spec, control in zip(self._specs, self._controls, strict=False):
            if control is not None:
                control.Enable(spec.key in live)

    def _next_enabled(self, index: int) -> int | None:
        for later in range(index + 1, len(self._controls)):
            control = self._controls[later]
            if control is not None and control.IsEnabled():
                return later
        return None

    def _on_enter(self, event: wx.CommandEvent) -> None:
        """Enter accepts the form, except when there is another field to fill.

        On any field but the last, Enter moves on -- which is what someone
        filling a short form expects, and it keeps a one-field template to a
        single keystroke.
        """
        control = event.GetEventObject()
        try:
            index = self._controls.index(control)
        except ValueError:
            index = len(self._controls) - 1
        following = self._next_enabled(index)
        if following is not None:
            self._focus(following)
            return
        self.dialog.EndModal(wx.ID_OK)

    def _on_area_key(self, event: wx.KeyEvent) -> None:
        """Ctrl+Enter leaves a multi-line box, as its help says; Enter stays a new line."""
        if event.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER) and event.ControlDown():
            index = self._controls.index(event.GetEventObject())
            following = self._next_enabled(index)
            if following is not None:
                self._focus(following)
            else:
                self.dialog.EndModal(wx.ID_OK)
            return
        event.Skip()

    def _on_extra(self, event: wx.CommandEvent) -> None:
        self.dialog.EndModal(event.GetId())


def _as_float(text: str) -> float:
    try:
        return float(text.replace(",", "").strip() or 0)
    except ValueError:
        return 0.0


def _places_of(text: str) -> int:
    _whole, dot, fraction = text.strip().partition(".")
    return min(len(fraction), 6) if dot else 0


def _wx_date(iso: str) -> wx.DateTime:
    try:
        day = datetime.date.fromisoformat(iso)
    except ValueError:
        day = datetime.date.today()
    return wx.DateTime.FromDMY(day.day, day.month - 1, day.year)


def prompt_for_fields(
    parent: object,
    expansion: str,
    show_modal: object,
    *,
    title: str = "Fill In",
) -> str | None:
    """Ask for any fields in *expansion* and return it filled, or None.

    Returns *expansion* unchanged when it has no fields, and None when the user
    cancels -- which must leave whatever they typed exactly as it was, so a
    cancelled form costs nothing.

    ``show_modal`` is the host's own modal runner (``_show_modal_dialog``), so
    QUILL and Quill Inkwell both go through their dialog contract rather than
    calling ShowModal here. Fields marked ``remember`` start with their last
    answer and keep this one; "Add another" and Review reopen the form with
    every answer kept.
    """
    from quill.core.expansion.field_memory import apply_memory, store_answers
    from quill.core.expansion.fields import fill_fields, parse_fields

    specs = parse_fields(expansion)
    if not specs:
        return expansion
    answers: dict[str, str] = {}
    while True:
        specs = apply_memory(parse_fields(expansion, answers))
        dialog = FillInDialog(parent, specs, title=title, values=answers, review=True)
        try:
            result = show_modal(dialog.dialog, title)  # type: ignore[operator]
            answers = dialog.values
            repeats = list(dialog.repeats)
        finally:
            dialog.close()
        if result == wx.ID_OK:
            store_answers(specs, answers)
            return fill_fields(expansion, answers)
        if result == ID_REVIEW:
            _show_review(parent, fill_fields(expansion, answers), show_modal)
            continue
        index = int(result) - _ADD_ROW_BASE if isinstance(result, int) else -1
        if 0 <= index < len(repeats):
            spec = repeats[index]
            rows = answers.get(spec.key, spec.default)
            answers[spec.key] = str((int(rows) if str(rows).isdigit() else 1) + 1)
            continue
        return None


def _show_review(parent: object, filled: str, show_modal: object) -> None:
    """Read the finished text back before anything is typed."""
    from quill.core.expansion.review import review_text

    message = wx.MessageDialog(
        parent,  # type: ignore[arg-type]
        review_text(filled) or "Nothing would be typed.",
        "Review",
        wx.OK,
    )
    try:
        show_modal(message, "Review")  # type: ignore[operator]
    finally:
        message.Destroy()
