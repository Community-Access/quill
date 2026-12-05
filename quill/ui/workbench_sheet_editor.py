"""An editable Properties sheet: OK, Cancel and Apply over the shared sheet model.

GitHub PRD section 15, provider-neutral (WordPress PRD section 8), beside the
read-only :mod:`quill.ui.workbench_properties_dialog`, which it does not
change. The sheet is a :class:`~quill.core.workbench.properties.SheetSpec`;
every field is a focusable, labelled control:

- text, numbers, dates and lists are text boxes (a list is comma-separated);
- a choice is a choice box and a flag a check box;
- a secret (an API key) is a masked box that always opens empty, whose
  accessible name says it is hidden; what was typed is cleared from the box
  and from the sheet's values once the save has it, and Copy as Text says
  "hidden" for it;
- a read-only field, or one the person's role cannot change (*locked*, with
  the reason as the field's F1 help), is a read-only text box, never bare
  static text, so Tab reaches it and a braille display can pan through it.

Several objects at once (batch, 9): a field that differs shows "Mixed", a
three-state check box shows its third state, and a field left Mixed is never
sent (:func:`quill.core.workbench.properties.changes`).

*on_save* is given the sheet's :class:`SheetState`; the provider sends it
off the UI thread and says the result. OK saves and closes; Apply saves and
keeps the sheet open on what was sent. A provider that answers
:data:`PENDING` is still saving: the sheet stays open, with OK and Apply
greyed, until it calls :meth:`WorkbenchSheetEditor.save_finished` -- so a
save that fails, or a conflict answered with Cancel, keeps every edit on the
sheet rather than closing it on what was never saved (UX review item 32).
Nothing here talks to a network, and opening says nothing: the reader says
the title and the first field (GATE-13).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from quill.core.workbench.properties import (
    MIXED,
    FieldKind,
    FieldSpec,
    SheetSpec,
    SheetState,
    Value,
    as_text,
)
from quill.ui.dialog_contract import (
    apply_modal_ids,
    bind_close_button,
    dialog_alive,
    show_modal_dialog,
)
from quill.ui.dpi import dip_size
from quill.ui.read_only_text import reading_field
from quill.ui.spoken_name import set_spoken_name
from quill.ui.workbench_properties_dialog import field_text

#: What *on_save* answers when the save is still on its way; see the module docstring.
PENDING = "pending"

__all__ = ["MIXED_WORD", "PENDING", "FieldButton", "WorkbenchSheetEditor"]

MIXED_WORD = "Mixed"


@dataclass(frozen=True)
class FieldButton:
    """A button beside one field's text box: *run* gets a setter and the box's text.

    *run* may finish later (after a background read); it calls the setter with
    the new text, or not at all when the person cancels.
    """

    label: str
    help: str
    run: Callable[[Callable[[str], None], str], None]
    on_read_only: bool = False
    """Also beside a read-only field: a button that only reads (Check a Post or Page)."""


_UNCHANGED = "(Mixed: leave as it is)"


class WorkbenchSheetEditor:
    """The editable sheet, parented to the Workbench so it never blocks the editor."""

    def __init__(
        self,
        parent: Any,
        sheet: SheetSpec,
        values: Mapping[str, object],
        *,
        title: str,
        copy_text: Callable[[str], None],
        on_save: Callable[[SheetState], bool | str | None] | None = None,
        locked: Mapping[str, str] | None = None,
        field_buttons: Mapping[str, Sequence[FieldButton]] | None = None,
    ) -> None:
        import wx

        self._wx = wx
        self._field_buttons = dict(field_buttons or {})
        self.buttons: dict[str, list[Any]] = {}
        self.sheet = sheet
        self.title = title
        self._copy_text = copy_text
        self._on_save = on_save
        self._save_buttons: tuple[Any, ...] = ()
        self._waiting_close = False
        self._in_save = False
        self._early: bool | None = None
        self._locked = dict(locked or {})
        self.state = SheetState(sheet, loaded=dict(values))  # type: ignore[arg-type]
        self.controls: dict[str, Any] = {}
        self._shown: dict[str, object] = {}
        self.dialog = wx.Dialog(
            parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.dialog.SetHelpText(
            "Everything about it on one sheet. Ctrl+Tab moves between pages; OK saves "
            "and closes, Apply saves and stays."
        )
        root = wx.BoxSizer(wx.VERTICAL)
        self.notebook = wx.Notebook(self.dialog)
        self.notebook.SetHelpText("The sheet's pages. Ctrl+Tab moves to the next page.")
        for page in sheet.pages:
            panel = wx.Panel(self.notebook)
            grid = wx.FlexGridSizer(cols=2, vgap=6, hgap=8)
            grid.AddGrowableCol(1, 1)
            for row, spec in enumerate(page.fields):
                label = wx.StaticText(panel, label=f"{spec.label}:")
                control = self._control(panel, spec, self.state.loaded.get(spec.key))
                grid.Add(label, 0, wx.ALIGN_TOP | wx.TOP, 3)
                grid.Add(self._with_buttons(panel, spec, control), 1, wx.EXPAND)
                if spec.kind is FieldKind.MULTILINE:  # a long text takes the spare height
                    grid.AddGrowableRow(row, 1)
                self.controls[spec.key] = control
                if self.editable(spec):
                    self._shown[spec.key] = self.value_of(spec)
            outer = wx.BoxSizer(wx.VERTICAL)
            outer.Add(grid, 1, wx.EXPAND | wx.ALL, 10)
            panel.SetSizer(outer)
            self.notebook.AddPage(panel, page.title)
        root.Add(self.notebook, 1, wx.EXPAND | wx.ALL, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        copy_button = wx.Button(self.dialog, label="Copy as &Text")
        copy_button.SetHelpText("Copy every page of this sheet as plain text.")
        copy_button.Bind(wx.EVT_BUTTON, lambda _e: self._copy_text(self.text()))
        buttons.Add(copy_button, 0, wx.RIGHT, 8)
        buttons.AddStretchSpacer()
        if on_save is not None:
            ok = wx.Button(self.dialog, wx.ID_OK, "OK")
            ok.SetHelpText("Save what you changed and close the sheet.")
            ok.Bind(wx.EVT_BUTTON, lambda _e: self._save(close=True))
            apply = wx.Button(self.dialog, wx.ID_APPLY, "&Apply")
            apply.SetHelpText("Save what you changed and keep the sheet open.")
            apply.Bind(wx.EVT_BUTTON, lambda _e: self._save(close=False))
            buttons.Add(ok, 0, wx.RIGHT, 8)
            self._save_buttons = (ok, apply)
        cancel = wx.Button(self.dialog, wx.ID_CANCEL, "Cancel" if on_save else "Close")
        cancel.SetHelpText("Close the sheet without saving. Escape does the same.")
        bind_close_button(self.dialog, cancel, modeless=False)
        buttons.Add(cancel, 0, wx.RIGHT, 8)
        if on_save is not None:
            buttons.Add(apply)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        self.dialog.SetSizerAndFit(root)  # the minimum is what the fields need
        self.dialog.SetSize(dip_size(self.dialog, 600, 520))
        apply_modal_ids(self.dialog)
        self.dialog.SetEscapeId(wx.ID_CANCEL)

    # -- building -----------------------------------------------------------------

    def _help(self, spec: FieldSpec) -> str:
        reason = self._locked.get(spec.key, "")
        if reason:
            return f"{spec.help or spec.label} Read only for you: {reason}"
        if spec.readonly or self._on_save is None:
            return spec.help or f"{spec.label}, read only."
        return spec.help or f"{spec.label}."

    def editable(self, spec: FieldSpec) -> bool:
        return self._on_save is not None and not spec.readonly and spec.key not in self._locked

    def _control(self, panel: Any, spec: FieldSpec, value: object) -> Any:
        wx = self._wx
        mixed = value is MIXED
        if self.editable(spec) and spec.kind is FieldKind.CHECK:
            style = wx.CHK_3STATE | wx.CHK_ALLOW_3RD_STATE_FOR_USER if mixed else 0
            control = wx.CheckBox(panel, label=spec.label, style=style)
            if mixed:
                control.Set3StateValue(wx.CHK_UNDETERMINED)
            else:
                control.SetValue(bool(value))
        elif self.editable(spec) and spec.kind is FieldKind.CHOICE:
            # Shown by name ("Monday", "Draft"), read back as the stored value.
            def named(code: object) -> str:
                return spec.word_for(code) if spec.choice_words else str(code)

            choices = [named(c) for c in spec.choices]
            shown = "" if mixed or value in (None, "") else named(value)
            if shown and shown not in choices:
                choices.insert(0, shown)
            if mixed:
                choices.insert(0, _UNCHANGED)
            control = wx.Choice(panel, choices=choices)
            current = _UNCHANGED if mixed else shown
            control.SetSelection(choices.index(current) if current in choices else 0)
        else:
            multiline = spec.kind is FieldKind.MULTILINE
            style = 0 if self.editable(spec) else wx.TE_READONLY
            secret = spec.kind is FieldKind.SECRET
            if secret:
                style |= wx.TE_PASSWORD
            text = "" if secret else MIXED_WORD if mixed else self._text(spec, value)
            if multiline and not self.editable(spec):
                control = reading_field(panel, text, name=spec.label, min_lines=10)
            elif multiline:
                control = wx.TextCtrl(panel, value=text, style=wx.TE_MULTILINE | wx.TE_WORDWRAP)
                control.SetMinSize(dip_size(panel, 380, 150))
            else:
                control = wx.TextCtrl(panel, value=text, style=style)
        set_spoken_name(control, self.spoken_name(spec))
        control.SetHelpText(self._help(spec))
        return control

    @staticmethod
    def spoken_name(spec: FieldSpec) -> str:
        if spec.kind is FieldKind.SECRET:
            return f"{spec.label}, hidden as you type"
        return spec.label

    def _with_buttons(self, panel: Any, spec: FieldSpec, control: Any) -> Any:
        """*control*, followed by the field's own buttons (a picker, a Remove), if it has any."""
        editable = self.editable(spec)
        wanted = [b for b in self._field_buttons.get(spec.key, ()) if editable or b.on_read_only]
        if not wanted or not hasattr(control, "ChangeValue"):
            return control
        wx = self._wx
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(control, 1, wx.EXPAND | wx.RIGHT, 6)
        for button_spec in wanted:
            button = wx.Button(panel, label=button_spec.label)
            button.SetHelpText(button_spec.help)

            def pressed(_event: Any, run: FieldButton = button_spec) -> None:
                run.run(control.ChangeValue, control.GetValue())

            button.Bind(wx.EVT_BUTTON, pressed)
            row.Add(button, 0, wx.RIGHT, 6)
            self.buttons.setdefault(spec.key, []).append(button)
        return row

    def _text(self, spec: FieldSpec, value: object) -> str:
        if spec.choice_words and value not in (None, ""):
            return spec.word_for(value)
        if self.editable(spec):
            if isinstance(value, tuple):
                return ", ".join(str(v) for v in value)
            return "" if value is None else str(value)
        return field_text(value)

    # -- reading back -------------------------------------------------------------

    def value_of(self, spec: FieldSpec) -> Value | object:
        """What the control holds now, as the sheet's value (:data:`MIXED` if left Mixed)."""
        wx = self._wx
        control = self.controls[spec.key]
        if spec.kind is FieldKind.CHECK:
            if control.Is3State() and control.Get3StateValue() == wx.CHK_UNDETERMINED:
                return MIXED
            return bool(control.GetValue())
        if spec.kind is FieldKind.CHOICE:
            text = control.GetStringSelection()
            return MIXED if text == _UNCHANGED else spec.value_for(text)
        text = control.GetValue()
        if text == MIXED_WORD and self.state.loaded.get(spec.key) is MIXED:
            return MIXED
        if spec.kind is FieldKind.LIST:
            return tuple(part.strip() for part in text.split(",") if part.strip())
        return text

    def collect(self) -> SheetState:
        # Only what the person changed: a control that still shows what it was
        # given is left alone, so a field the site never sent is never "changed"
        # to empty by the act of showing it.
        for spec in self.sheet.fields():
            if not self.editable(spec):
                continue
            value = self.value_of(spec)
            if value != self._shown.get(spec.key):
                self.state.edited[spec.key] = value  # type: ignore[assignment]
            else:
                self.state.edited.pop(spec.key, None)
        return self.state

    def _save(self, *, close: bool) -> None:
        if self._on_save is None:
            return
        state = self.collect()
        if not state.pending():
            if close:
                self.dialog.EndModal(self._wx.ID_OK)
            return
        self._waiting_close = close
        self._early = None
        self._in_save = True
        try:
            answer = self._on_save(state)
        finally:
            self._in_save = False
        if answer == PENDING:
            if self._early is not None:  # it finished before on_save even returned
                self._after_save(self._early, close=close)
                return
            for button in self._save_buttons:
                button.Enable(False)
            return
        self._after_save(answer is not False, close=close)

    def save_finished(self, saved: bool) -> None:
        """The provider's pending save has ended: close on OK, or stay with the edits."""
        if getattr(self, "_in_save", False):
            self._early = saved  # _save applies it as soon as on_save returns
            return
        if not dialog_alive(self.dialog):
            return  # closed with Cancel while it was saving
        for button in self._save_buttons:
            button.Enable(True)
        self._after_save(saved, close=self._waiting_close)

    def _after_save(self, saved: bool, *, close: bool) -> None:
        state = self.state
        self._forget_secrets(clear_boxes=saved)
        if not saved:
            return
        if close:
            self.dialog.EndModal(self._wx.ID_OK)
            return
        state.loaded.update(state.edited)
        state.edited.clear()
        self._shown = {s.key: self.value_of(s) for s in self.sheet.fields() if self.editable(s)}

    def _forget_secrets(self, *, clear_boxes: bool) -> None:
        """Drop every secret from the sheet's values; empty its box once it was sent."""
        for spec in self.sheet.fields():
            if spec.kind is not FieldKind.SECRET:
                continue
            self.state.edited.pop(spec.key, None)
            self.state.loaded.pop(spec.key, None)
            if clear_boxes:
                self.controls[spec.key].ChangeValue("")

    def text(self) -> str:
        values = {spec.key: self.state.loaded.get(spec.key) for spec in self.sheet.fields()}
        return as_text(self.sheet, values, title=self.title)

    def show(self) -> int:
        try:
            return int(show_modal_dialog(self.dialog, self.title))
        finally:
            self.dialog.Destroy()
