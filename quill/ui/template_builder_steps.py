"""The Template Builder's small steps: choose a kind of piece, then answer its questions.

Two windows, both shown through the host's modal runner:

* **Add Something That Changes** -- a list of the kinds of piece, each with a
  sentence saying what it is, and an example below. Enter picks one.
* **The step for one kind** (Question to Ask, Date or Time, ...) -- only the
  questions that kind needs, built from :func:`quill.core.expansion.builder.step_form`.
  A question that does not apply to the answers so far is hidden, so Tab never
  lands on it. OK checks the answers first: a problem is said in a sentence and
  the focus goes to the question it is about, with everything typed kept.

Every rule a step follows is in :mod:`quill.core.expansion.builder_steps` and
:mod:`quill.core.expansion.builder_answers`; this module only puts the
questions on screen and reads them back.

Hardened dialogs (A11Y-4): each exposes show() and close().
"""

from __future__ import annotations

import datetime
from collections.abc import Callable
from typing import Any

import wx

from quill.core.expansion import builder
from quill.ui.dialog_contract import apply_listbox_activation, apply_modal_ids, show_message_box
from quill.ui.dpi import dip, dip_size
from quill.ui.spoken_name import set_spoken_name

ShowModal = Callable[[Any, str], int]


def _affirmative(dialog: wx.Dialog, label: str) -> None:
    """Relabel the dialog's own OK button (never another window's) and make it the default."""
    for child in dialog.GetChildren():
        if isinstance(child, wx.Button) and child.GetId() == wx.ID_OK:
            child.SetLabel(label)
            child.SetDefault()
            return


class KindChooser:
    """Add Something That Changes: which kind of piece to add."""

    def __init__(self, parent: Any, now: datetime.datetime | None = None) -> None:
        self._now = now
        self.dialog = wx.Dialog(
            parent,
            title="Add Something That Changes",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 520, 380))
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(
            wx.StaticText(self.dialog, label="&Kind of piece:"),
            0,
            wx.LEFT | wx.RIGHT | wx.TOP,
            dip(self.dialog, 10),
        )
        rows = [f"{choice.name}: {choice.description}" for choice in builder.KIND_CHOICES]
        self._list = wx.ListBox(self.dialog, choices=rows, style=wx.LB_SINGLE)
        self._list.SetHelpText(
            "Each kind of piece and what it does. Arrow to one and press Enter, or "
            "choose Next, to answer its questions."
        )
        self._list.SetSelection(0)
        root.Add(self._list, 1, wx.EXPAND | wx.ALL, dip(self.dialog, 10))
        root.Add(
            wx.StaticText(self.dialog, label="&Example:"),
            0,
            wx.LEFT | wx.RIGHT,
            dip(self.dialog, 10),
        )
        self._example = wx.TextCtrl(
            self.dialog, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_NO_VSCROLL
        )
        self._example.SetMinSize(dip_size(self.dialog, -1, 48))
        self._example.SetHelpText("An example of the kind of piece chosen in the list.")
        root.Add(self._example, 0, wx.EXPAND | wx.ALL, dip(self.dialog, 10))
        buttons = self.dialog.CreateButtonSizer(wx.OK | wx.CANCEL)
        if buttons is not None:
            root.Add(buttons, 0, wx.EXPAND | wx.ALL, dip(self.dialog, 8))
        self.dialog.SetSizer(root)
        _affirmative(self.dialog, "Next")
        apply_modal_ids(
            self.dialog, affirmative_id=wx.ID_OK, affirmative_label="Next", cancel_id=wx.ID_CANCEL
        )
        self._list.Bind(wx.EVT_LISTBOX, lambda _e: self._show_example())
        apply_listbox_activation(self._list, lambda _e: self._pick())
        self._show_example()
        self._list.SetFocus()

    def _show_example(self) -> None:
        index = self._list.GetSelection()
        if 0 <= index < len(builder.KIND_CHOICES):
            self._example.ChangeValue(builder.kind_example(builder.KIND_CHOICES[index], self._now))

    def _pick(self) -> None:
        if self.dialog.IsModal():
            self.dialog.EndModal(wx.ID_OK)

    @property
    def kind(self) -> str:
        index = self._list.GetSelection()
        return builder.KIND_CHOICES[index].key if 0 <= index < len(builder.KIND_CHOICES) else ""

    def select(self, kind: str) -> None:
        for index, choice in enumerate(builder.KIND_CHOICES):
            if choice.key == kind:
                self._list.SetSelection(index)
                self._show_example()

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()


class StepDialog:
    """One kind's questions, shown and read back as a step's answers."""

    def __init__(
        self,
        parent: Any,
        form: builder.StepForm,
        answers: dict[str, str],
        *,
        changing: bool = False,
    ) -> None:
        self.form = form
        self._start = dict(answers)
        self._rows: dict[str, tuple[wx.Window | None, wx.Window]] = {}
        self._refreshing = False
        self.dialog = wx.Dialog(parent, title=form.title, style=wx.DEFAULT_DIALOG_STYLE)
        self.dialog.SetMinSize(dip_size(self.dialog, 460, 220))
        gap = dip(self.dialog, 8)
        root = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(self.dialog, label=form.intro.replace("&", "&&"))
        intro.Wrap(dip(self.dialog, 440))
        root.Add(intro, 0, wx.ALL, dip(self.dialog, 10))
        grid = wx.FlexGridSizer(cols=2, hgap=gap, vgap=gap)
        grid.AddGrowableCol(1)
        for ask in form.asks:
            self._add(ask, grid, root)
        root.Add(grid, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, dip(self.dialog, 10))
        buttons = self.dialog.CreateButtonSizer(wx.OK | wx.CANCEL)
        verb = "Change" if changing else "Insert"
        if buttons is not None:
            root.Add(buttons, 0, wx.EXPAND | wx.ALL, gap)
        self.dialog.SetSizer(root)
        _affirmative(self.dialog, verb)
        apply_modal_ids(
            self.dialog, affirmative_id=wx.ID_OK, affirmative_label=verb, cancel_id=wx.ID_CANCEL
        )
        self.dialog.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)
        self._refresh()
        self.dialog.Fit()
        first = next((c for _l, c in self._rows.values() if c.IsShown()), None)
        if first is not None:
            first.SetFocus()

    def _add(self, ask: builder.Ask, grid: wx.FlexGridSizer, root: wx.BoxSizer) -> None:
        """One question: its label, then its control, each kind with the ask's own help."""
        start = self._start.get(ask.name, "")
        if ask.control == "note":
            note = wx.StaticText(self.dialog, label=ask.help.replace("&", "&&"))
            note.Wrap(dip(self.dialog, 440))
            root.Add(note, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, dip(self.dialog, 10))
            return
        if ask.control == "number":
            # A spin control's edit is named by the caption built just before
            # it; set_spoken_name would name only its arrows.
            caption = wx.StaticText(self.dialog, label=ask.label)
            grid.Add(caption, 0, wx.ALIGN_CENTER_VERTICAL)
            value = int(start) if start.strip().isdigit() else ask.minimum
            spin = wx.SpinCtrl(self.dialog, min=ask.minimum, max=ask.maximum, initial=value)
            spin.SetHelpText(ask.help)
            spin.Bind(wx.EVT_SPINCTRL, self._on_change)
            spin.Bind(wx.EVT_TEXT, self._on_change)
            grid.Add(spin, 1, wx.EXPAND)
            self._rows[ask.name] = (caption, spin)
            return
        label: wx.Window | None = None
        if ask.control == "check":
            grid.Add((0, 0))
            control: wx.Window = wx.CheckBox(self.dialog, label=ask.label)
            control.SetValue(bool(start))
            control.Bind(wx.EVT_CHECKBOX, self._on_change)
        else:
            label = wx.StaticText(self.dialog, label=ask.label)
            grid.Add(label, 0, wx.ALIGN_CENTER_VERTICAL)
            if ask.control == "choice":
                options = ask.choices(self._start)
                control = wx.Choice(self.dialog, choices=[words for _k, words in options])
                keys = [key for key, _w in options]
                control.SetSelection(keys.index(start) if start in keys else 0)
                control.Bind(wx.EVT_CHOICE, self._on_change)
            elif ask.control == "combo":
                options = ask.choices(self._start)
                control = wx.ComboBox(
                    self.dialog, value=start, choices=[words for _k, words in options]
                )
                control.Bind(wx.EVT_TEXT, self._on_change)
                control.Bind(wx.EVT_COMBOBOX, self._on_change)
            elif ask.control == "lines":
                control = wx.TextCtrl(self.dialog, value=start, style=wx.TE_MULTILINE)
                control.SetMinSize(dip_size(self.dialog, -1, 80))
                control.Bind(wx.EVT_TEXT, self._on_change)
            else:
                control = wx.TextCtrl(self.dialog, value=start)
                control.Bind(wx.EVT_TEXT, self._on_change)
            set_spoken_name(control, ask.label)
        control.SetHelpText(ask.help)
        grid.Add(control, 1, wx.EXPAND)
        self._rows[ask.name] = (label, control)

    @property
    def answers(self) -> dict[str, str]:
        """Every answer: the step's starting answers, overlaid with what is on screen."""
        out = dict(self._start)
        for ask in self.form.asks:
            row = self._rows.get(ask.name)
            if row is not None:
                out[ask.name] = self._read(ask, row[1], out)
        return out

    def _read(self, ask: builder.Ask, control: wx.Window, so_far: dict[str, str]) -> str:
        if isinstance(control, wx.CheckBox):
            return "yes" if control.GetValue() else ""
        if isinstance(control, wx.Choice) and not isinstance(control, wx.ComboBox):
            options = ask.choices(so_far)
            index = control.GetSelection()
            return options[index][0] if 0 <= index < len(options) else ""
        if isinstance(control, wx.SpinCtrl):
            return str(control.GetValue())
        return str(control.GetValue())

    def control(self, name: str) -> wx.Window | None:
        row = self._rows.get(name)
        return row[1] if row is not None else None

    def _on_change(self, event: wx.Event) -> None:
        event.Skip()
        if not self._refreshing:
            self._refresh()

    def _refresh(self) -> None:
        """Show only the questions that apply, and keep each list's options current."""
        self._refreshing = True
        try:
            answers = self.answers
            for ask in self.form.asks:
                row = self._rows.get(ask.name)
                if row is None:
                    continue
                label, control = row
                if ask.options_for is not None and isinstance(control, wx.ItemContainer):
                    self._reload(ask, control, answers)
                shown = ask.is_shown(answers)
                if label is not None:
                    label.Show(shown)
                control.Show(shown)
            self.dialog.Layout()
        finally:
            self._refreshing = False

    def _reload(self, ask: builder.Ask, control: Any, answers: dict[str, str]) -> None:
        options = ask.choices(answers)
        words = [w for _k, w in options]
        if [control.GetString(i) for i in range(control.GetCount())] == words:
            return
        if isinstance(control, wx.ComboBox):
            typed = control.GetValue()
            control.Set(words)
            control.ChangeValue(typed)
            return
        previous = answers.get(ask.name, "")
        control.Set(words)
        keys = [k for k, _w in options]
        control.SetSelection(keys.index(previous) if previous in keys else 0)

    def _on_ok(self, event: wx.CommandEvent) -> None:
        name, sentence = builder.check_answers(self.form.kind, self.answers)
        if not sentence:
            event.Skip()
            return
        show_message_box(sentence, self.form.title, wx.OK | wx.ICON_WARNING, self.dialog)
        target = self.control(name)
        if target is not None and target.IsShown():
            target.SetFocus()

    @property
    def piece(self) -> builder.Piece:
        return builder.piece_from_answers(self.form.kind, self.answers)

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()


def choose_kind(parent: Any, show_modal: ShowModal, now: datetime.datetime | None = None) -> str:
    """The kind of piece to add, or ``""`` when the chooser is cancelled."""
    chooser = KindChooser(parent, now)
    try:
        result = show_modal(chooser.dialog, "Add Something That Changes")
        return chooser.kind if result == wx.ID_OK else ""
    finally:
        chooser.close()


def run_step(
    parent: Any,
    kind: str,
    show_modal: ShowModal,
    *,
    piece: builder.Piece | None = None,
    questions: tuple[builder.Question, ...] = (),
    now: datetime.datetime | None = None,
) -> builder.Piece | None:
    """Ask one kind's questions; the piece they describe, or None when cancelled."""
    form = builder.step_form(kind, questions, now)
    answers = builder.starting_answers(kind, piece, questions)
    step = StepDialog(parent, form, answers, changing=piece is not None)
    try:
        result = show_modal(step.dialog, form.title)
        return step.piece if result == wx.ID_OK else None
    finally:
        step.close()


__all__ = ["KindChooser", "ShowModal", "StepDialog", "choose_kind", "run_step"]
