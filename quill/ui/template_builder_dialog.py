"""The Template Builder: build a template step by step, and see what it will type.

A template is the text an abbreviation types with pieces in it that change each
time -- a question, today's date, an optional paragraph. This window builds one
without anyone typing ``${...}``:

1. **Text to type.** The words that stay the same, typed as they are. Each
   piece shows in square brackets, such as "Dear [Question: Name],".
2. **Add something that changes each time.** Choose a kind of piece from a
   list, answer only that kind's questions, and it goes in at the cursor. With
   text selected, a section wraps it.
3. **Pieces.** Every piece in words, in order. Enter changes the selected one;
   Delete removes it (a section's text stays); Alt+Up and Alt+Down move it past
   its neighbour; the Applications key lists all of these.
4. **Preview.** What the template would type with sample answers and today's
   real date, worked out again whenever the template changes, beside a
   one-line summary and any problems, each naming its piece. Try with my own
   answers opens the real fill-in form and shows the real result.
5. **Finish** shows the summary, what it types, the template read in words, and
   the template code; Use This Template returns it.

Nothing is announced when the preview changes: the reader already says what is
focused, and the preview is there to be read when wanted (GATE-13).

The rules are all in :mod:`quill.core.expansion.builder`; the kind chooser and
each kind's step are :mod:`quill.ui.template_builder_steps`.

Entry point: :func:`run_template_builder`. Hardened dialogs (A11Y-4): each
exposes show() and close().
"""

from __future__ import annotations

import datetime
from collections.abc import Callable
from typing import Any

import wx

from quill.core.expansion import builder
from quill.core.expansion.nesting import Lookup
from quill.ui.dialog_contract import (
    apply_listbox_activation,
    apply_modal_ids,
    bind_close_button,
    show_message_box,
    show_modal_dialog,
)
from quill.ui.dpi import dip, dip_size
from quill.ui.list_context_menu import ContextRow, bind_list_context_menu
from quill.ui.template_builder_steps import ShowModal, _affirmative, choose_kind, run_step

TITLE = "Template Builder"


def _crlf(control: wx.TextCtrl) -> bool:
    """Whether the control counts a new line as two positions (a plain Windows edit)."""
    value = control.GetValue()
    return value.count("\n") > 0 and control.GetLastPosition() == len(value) + value.count("\n")


def _index(control: wx.TextCtrl, native: int) -> int:
    """A control position as an index into ``GetValue()``."""
    if not _crlf(control):
        return native
    value = control.GetValue()
    index = 0
    position = 0
    while index < len(value) and position < native:
        position += 2 if value[index] == "\n" else 1
        index += 1
    return index


def _native(control: wx.TextCtrl, index: int) -> int:
    """An index into ``GetValue()`` as a control position."""
    if not _crlf(control):
        return index
    return index + control.GetValue()[:index].count("\n")


class TemplateBuilderDialog:
    """The builder's one window: the text, its pieces, and the preview."""

    def __init__(
        self,
        parent: Any,
        initial_text: str,
        *,
        lookup: Lookup | None,
        show_modal: ShowModal,
        now: datetime.datetime | None = None,
    ) -> None:
        self._lookup = lookup
        self._show_modal = show_modal
        self._now = now
        self._original = initial_text
        self.template = initial_text
        self._markers: dict[str, str] = {}
        self.accepted = False
        self.dialog = wx.Dialog(
            parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 620, 600))
        self._build()
        self._show_template(initial_text, caret=len(initial_text))
        self._text.SetFocus()

    # -- building ---------------------------------------------------------------

    def _label(self, sizer: wx.Sizer, text: str) -> None:
        sizer.Add(wx.StaticText(self.dialog, label=text), 0, wx.LEFT | wx.RIGHT | wx.TOP, self._gap)

    def _build(self) -> None:  # noqa: PLR0915 - one window, built top to bottom
        self._gap = dip(self.dialog, 8)
        gap = self._gap
        root = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(
            self.dialog,
            label=(
                "Type the words that stay the same. Where something changes each time, "
                "such as a name or today's date, put the cursor there and choose Add "
                "something that changes each time."
            ),
        )
        intro.Wrap(dip(self.dialog, 600))
        root.Add(intro, 0, wx.ALL, gap)
        self._label(root, "&Text to type:")
        self._text = wx.TextCtrl(self.dialog, style=wx.TE_MULTILINE)
        self._text.SetMinSize(dip_size(self.dialog, -1, 110))
        self._text.SetHelpText(
            "The words the entry types. Each piece that changes shows in square "
            "brackets, such as [Question: Name]; delete its words to take it out."
        )
        self._text.Bind(wx.EVT_TEXT, self._on_text)
        root.Add(self._text, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
        self._add = wx.Button(self.dialog, label="&Add something that changes each time...")
        self._add.SetHelpText(
            "Choose a question, a date, a section or another kind of piece, answer its "
            "questions, and it goes in at the cursor. Selected text goes inside a section."
        )
        self._add.Bind(wx.EVT_BUTTON, lambda _e: self.add_piece())
        root.Add(self._add, 0, wx.ALL, gap)

        self._label(root, "&Pieces:")
        self._pieces = wx.ListBox(self.dialog, style=wx.LB_SINGLE)
        self._pieces.SetMinSize(dip_size(self.dialog, -1, 90))
        self._pieces.SetHelpText(
            "Every piece in the template, in order. Enter changes the selected one, "
            "Delete removes it, Alt+Up and Alt+Down move it, and the Applications key "
            "lists these."
        )
        apply_listbox_activation(self._pieces, lambda _e: self.edit_piece())
        bind_list_context_menu(self._pieces, self._context_rows)
        self._pieces.Bind(wx.EVT_LISTBOX, lambda _e: self._sync_buttons())
        root.Add(self._pieces, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self._edit = wx.Button(self.dialog, label="&Edit...")
        self._edit.SetHelpText("Changes the selected piece, asking its questions again.")
        self._edit.Bind(wx.EVT_BUTTON, lambda _e: self.edit_piece())
        self._up = wx.Button(self.dialog, label="Move &Up")
        self._up.SetHelpText("Moves the selected piece before the piece in front of it.")
        self._up.Bind(wx.EVT_BUTTON, lambda _e: self.move(-1))
        self._down = wx.Button(self.dialog, label="Move &Down")
        self._down.SetHelpText("Moves the selected piece after the piece behind it.")
        self._down.Bind(wx.EVT_BUTTON, lambda _e: self.move(1))
        self._remove = wx.Button(self.dialog, label="&Remove")
        self._remove.SetHelpText(
            "Takes the selected piece out. A section's text stays; only the section goes."
        )
        self._remove.Bind(wx.EVT_BUTTON, lambda _e: self.remove())
        for button in (self._edit, self._up, self._down, self._remove):
            row.Add(button, 0, wx.RIGHT, gap)
        root.Add(row, 0, wx.ALL, gap)

        self._label(root, "Pre&view, with sample answers:")
        self._preview = wx.TextCtrl(self.dialog, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self._preview.SetMinSize(dip_size(self.dialog, -1, 100))
        self._preview.SetHelpText(
            "What the template would type, with each question's starting answer or its "
            "name in brackets, and today's real date. It changes as the template does."
        )
        root.Add(self._preview, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
        self._label(root, "&Summary:")
        self._summary = wx.TextCtrl(self.dialog, style=wx.TE_READONLY)
        self._summary.SetHelpText("How many lines it types and what it asks, in one line.")
        root.Add(self._summary, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
        self._label(root, "Pro&blems:")
        self._problems = wx.TextCtrl(self.dialog, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self._problems.SetMinSize(dip_size(self.dialog, -1, 48))
        self._problems.SetHelpText(
            "Anything wrong with the template, one line each, beginning with the piece "
            "it is about; or that there are none."
        )
        root.Add(self._problems, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
        self._try = wx.Button(self.dialog, label="Try with &my own answers...")
        self._try.SetHelpText(
            "Opens the fill-in form this template asks, and shows exactly what your "
            "answers would type. Nothing is typed anywhere and no answer is remembered."
        )
        self._try.Bind(wx.EVT_BUTTON, lambda _e: self.try_own_answers())
        root.Add(self._try, 0, wx.ALL, gap)

        buttons = self.dialog.CreateButtonSizer(wx.OK | wx.CANCEL)
        if buttons is not None:
            root.Add(buttons, 0, wx.EXPAND | wx.ALL, gap)
        self.dialog.SetSizer(root)
        _affirmative(self.dialog, "Finish...")
        apply_modal_ids(
            self.dialog,
            affirmative_id=wx.ID_OK,
            affirmative_label="Finish...",
            cancel_id=wx.ID_CANCEL,
        )
        self.dialog.Bind(wx.EVT_BUTTON, lambda _e: self.finish(), id=wx.ID_OK)
        # Deferred: the close box reaches here from inside EVT_CLOSE, and a
        # question shown from there leaves Alt+F4 doing nothing on wxMSW.
        self.dialog.Bind(wx.EVT_BUTTON, lambda _e: wx.CallAfter(self.cancel), id=wx.ID_CANCEL)
        self.dialog.Bind(wx.EVT_CHAR_HOOK, self._on_key)

    # -- the template on screen -------------------------------------------------

    def _show_template(self, template: str, *, caret: int | None = None) -> None:
        """Put *template* in the text box as words, and work everything out again."""
        shown = builder.layout(template)
        self._markers = dict(shown.markers)
        self.template = template
        self._text.ChangeValue(shown.text)
        if caret is not None:
            self._text.SetInsertionPoint(_native(self._text, min(caret, len(shown.text))))
        self._refresh()

    def _on_text(self, event: wx.CommandEvent) -> None:
        event.Skip()
        self.template = builder.to_template(self._text.GetValue(), self._markers)
        self._refresh()

    def _refresh(self) -> None:
        """The pieces list, the preview, the summary and the problems, from the template."""
        rows = builder.piece_rows(self.template, self._now)
        if list(self._pieces.GetItems()) != rows:
            keep = self._pieces.GetSelection()
            self._pieces.Set(rows)
            if rows:
                self._pieces.SetSelection(min(max(keep, 0), len(rows) - 1))
        self._preview.ChangeValue(
            builder.preview(self.template, lookup=self._lookup, now=self._now)
        )
        self._summary.ChangeValue(builder.template_summary(self.template, self._lookup))
        found = builder.problems(self.template, self._lookup)
        self._problems.ChangeValue("\n".join(found) if found else "No problems.")
        self._sync_buttons()

    def _selected(self) -> int:
        index = self._pieces.GetSelection()
        return index if 0 <= index < self._pieces.GetCount() else -1

    def _sync_buttons(self) -> None:
        index = self._selected()
        located = builder.locate(self.template)
        for button in (self._edit, self._remove):
            button.Enable(index >= 0)
        self._up.Enable(index >= 0 and builder.move_piece(self.template, index, -1) is not None)
        self._down.Enable(index >= 0 and builder.move_piece(self.template, index, 1) is not None)
        self._try.Enable(bool(located))

    def _select(self, index: int) -> None:
        if 0 <= index < self._pieces.GetCount():
            self._pieces.SetSelection(index)
        self._sync_buttons()

    # -- adding and changing pieces ---------------------------------------------

    def add_piece(self, kind: str = "") -> bool:
        """Choose a kind (unless given), ask its questions, put it in at the cursor."""
        start, end = (_index(self._text, p) for p in self._text.GetSelection())
        kind = kind or choose_kind(self.dialog, self._show_modal, self._now)
        piece = None
        if kind:
            questions = builder.questions_in(self.template)
            piece = run_step(
                self.dialog, kind, self._show_modal, questions=questions, now=self._now
            )
        if piece is None:
            self._text.SetFocus()
            return False
        text, self._markers, caret = builder.insert_piece(
            self._text.GetValue(), self._markers, start, end, piece
        )
        self.template = builder.to_template(text, self._markers)
        self._show_template(self.template, caret=caret)
        self._text.SetFocus()
        return True

    def edit_piece(self) -> bool:
        """Ask the selected piece's questions again and change it."""
        index = self._selected()
        if index < 0:
            return False
        located = builder.locate(self.template)[index]
        kind = builder.step_kind(located.piece)
        piece = run_step(
            self.dialog,
            kind,
            self._show_modal,
            piece=located.piece,
            questions=builder.questions_in(self.template),
            now=self._now,
        )
        if piece is not None:
            self._show_template(builder.replace_piece(self.template, index, piece))
            self._select(index)
        self._pieces.SetFocus()
        return piece is not None

    def move(self, step: int) -> bool:
        index = self._selected()
        moved = builder.move_piece(self.template, index, step) if index >= 0 else None
        if moved is None:
            return False
        self._show_template(moved[0])
        self._select(moved[1])
        return True

    def remove(self) -> bool:
        index = self._selected()
        if index < 0:
            return False
        self._show_template(builder.remove_piece(self.template, index))
        self._select(min(index, self._pieces.GetCount() - 1))
        return True

    def _context_rows(self) -> list[ContextRow]:
        has = self._selected() >= 0
        return [
            ContextRow("&Edit...", "Enter", self.edit_piece, has),
            ContextRow("Move &Up", "Alt+Up", lambda: self.move(-1), self._up.IsEnabled()),
            ContextRow("Move &Down", "Alt+Down", lambda: self.move(1), self._down.IsEnabled()),
            ContextRow("&Remove", "Delete", self.remove, has, separator_before=True),
        ]

    def _on_key(self, event: wx.KeyEvent) -> None:
        """Delete and Alt+Up/Down on the pieces list, before the list itself sees them."""
        if wx.Window.FindFocus() is self._pieces:
            code = event.GetKeyCode()
            if code in (wx.WXK_DELETE, wx.WXK_NUMPAD_DELETE) and not event.HasAnyModifiers():
                self.remove()
                return
            if event.AltDown() and code in (wx.WXK_UP, wx.WXK_DOWN):
                self.move(-1 if code == wx.WXK_UP else 1)
                return
        event.Skip()

    # -- trying it, and finishing -----------------------------------------------

    def try_own_answers(self) -> str | None:
        """The fill-in form for this template, then what the answers would type."""
        result = fill_in_result(
            self.dialog, self.template, self._show_modal, lookup=self._lookup, now=self._now
        )
        if result is not None:
            show_result(self.dialog, result, self._show_modal)
        return result

    def finish(self) -> bool:
        """Show the Finish step; Use This Template ends the builder with the template."""
        step = FinishDialog(
            self.dialog, builder.finish(self.template, lookup=self._lookup, now=self._now)
        )
        try:
            accepted = self._show_modal(step.dialog, "Finish the Template") == wx.ID_OK
        finally:
            step.close()
        if accepted:
            self.accepted = True
            if self.dialog.IsModal():
                self.dialog.EndModal(wx.ID_OK)
        return accepted

    def cancel(self) -> bool:
        """Leave without the template; asks first when it has been changed."""
        if self.template != self._original:
            answer = show_message_box(
                "Leave the Template Builder without using this template?",
                TITLE,
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                self.dialog,
            )
            if answer != wx.YES:
                return False
        if self.dialog.IsModal():
            self.dialog.EndModal(wx.ID_CANCEL)
        return True

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()


class FinishDialog:
    """Finish the Template: what it is, what it types, and its code."""

    def __init__(self, parent: Any, finished: builder.Finish) -> None:
        self.dialog = wx.Dialog(
            parent, title="Finish the Template", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 560, 480))
        gap = dip(self.dialog, 8)
        root = wx.BoxSizer(wx.VERTICAL)
        boxes: list[wx.TextCtrl] = []
        problems = "\n".join(finished.problems) if finished.problems else "No problems."
        for label, value, help_text, style in (
            ("&Summary:", finished.summary, "How many lines it types and what it asks.", 0),
            (
                "What it &types, with sample answers:",
                finished.typed,
                "The text it would type with sample answers, keys said in words.",
                wx.TE_MULTILINE,
            ),
            (
                "Read in &words:",
                finished.reading,
                "The template with each piece named in words, the way it is read aloud.",
                wx.TE_MULTILINE,
            ),
            ("&Problems:", problems, "Anything wrong with the template.", wx.TE_MULTILINE),
            (
                "Template &code:",
                finished.code,
                "The template as it is saved, for anyone who wants to see the code.",
                wx.TE_MULTILINE,
            ),
        ):
            root.Add(wx.StaticText(self.dialog, label=label), 0, wx.LEFT | wx.RIGHT | wx.TOP, gap)
            box = wx.TextCtrl(self.dialog, value=value, style=style | wx.TE_READONLY)
            box.SetHelpText(help_text)
            root.Add(box, 1 if style else 0, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
            boxes.append(box)
        buttons = self.dialog.CreateButtonSizer(wx.OK | wx.CANCEL)
        if buttons is not None:
            root.Add(buttons, 0, wx.EXPAND | wx.ALL, gap)
        self.dialog.SetSizer(root)
        _affirmative(self.dialog, "Use This Template")
        for child in self.dialog.GetChildren():
            if isinstance(child, wx.Button) and child.GetId() == wx.ID_CANCEL:
                child.SetLabel("Back")
        apply_modal_ids(
            self.dialog,
            affirmative_id=wx.ID_OK,
            affirmative_label="Use This Template",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Back",
        )
        self.boxes = boxes
        boxes[0].SetFocus()

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()


class ResultWindow:
    """Result With Your Answers: what the fill-in form's answers would type."""

    def __init__(self, parent: Any, text: str) -> None:
        self.dialog = wx.Dialog(
            parent,
            title="Result With Your Answers",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 480, 300))
        gap = dip(self.dialog, 8)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self.dialog, label="&Result:"), 0, wx.LEFT | wx.RIGHT | wx.TOP, gap)
        self.box = wx.TextCtrl(self.dialog, value=text, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.box.SetHelpText("Exactly what your answers would type, keys said in words.")
        root.Add(self.box, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
        close = wx.Button(self.dialog, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Goes back to the Template Builder.")
        bind_close_button(self.dialog, close, modeless=False)
        root.Add(close, 0, wx.ALL, gap)
        self.dialog.SetSizer(root)
        apply_modal_ids(self.dialog, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        self.box.SetFocus()

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()


def show_result(parent: Any, text: str, show_modal: ShowModal) -> None:
    """Show what the answers would type, to read at leisure."""
    window = ResultWindow(parent, text)
    try:
        show_modal(window.dialog, "Result With Your Answers")
    finally:
        window.close()


def fill_in_result(
    parent: Any,
    template: str,
    show_modal: ShowModal,
    *,
    lookup: Lookup | None = None,
    now: datetime.datetime | None = None,
) -> str | None:
    """Ask the template's questions in the real fill-in form; what the answers type.

    The form's Add another works as it does when the entry is used. Nothing is
    remembered: this is a try, so a remembered answer is not overwritten by it.
    ``None`` when the form is cancelled.
    """
    from quill.core.expansion.compose import compose
    from quill.core.expansion.template_fill import form_specs
    from quill.ui.fill_in_dialog import _ADD_ROW_BASE, FillInDialog

    composed, _problem = compose(template, lookup)
    answers: dict[str, str] = {}
    if not form_specs(composed):
        return builder.preview(template, lookup=lookup, now=now, answers={})
    while True:
        form = FillInDialog(
            parent, form_specs(composed, answers), title="Try With My Own Answers", values=answers
        )
        try:
            result = show_modal(form.dialog, "Try With My Own Answers")
            answers = form.values
            repeats = list(form.repeats)
        finally:
            form.close()
        if result == wx.ID_OK:
            return builder.preview(template, lookup=lookup, now=now, answers=answers)
        index = int(result) - _ADD_ROW_BASE if isinstance(result, int) else -1
        if not 0 <= index < len(repeats):
            return None
        spec = repeats[index]
        rows = answers.get(spec.key, spec.default)
        answers[spec.key] = str((int(rows) if str(rows).isdigit() else 1) + 1)


def _default_show_modal(dialog: Any, title: str) -> int:
    return show_modal_dialog(dialog, title)


def run_template_builder(
    parent: Any,
    *,
    initial_text: str = "",
    lookup: Lookup | None = None,
    show_modal: Callable[[Any, str], int] | None = None,
) -> str | None:
    """Build a template step by step; the finished template, or None when cancelled.

    *initial_text* is an entry's current text, opened with its pieces already in
    words. *lookup* (``(kind, name) -> text``, as
    :func:`quill.core.expansion.compose.library_lookup` makes) lets the preview
    show another abbreviation's or snippet's text and the problems say when one
    is missing. *show_modal* is the host's modal runner, ``(dialog, title) ->
    result``, so every window here goes through the host's dialog contract; by
    default it is :func:`quill.ui.dialog_contract.show_modal_dialog`.
    """
    runner: ShowModal = show_modal or _default_show_modal
    window = TemplateBuilderDialog(parent, initial_text, lookup=lookup, show_modal=runner)
    try:
        result = runner(window.dialog, TITLE)
        return window.template if result == wx.ID_OK or window.accepted else None
    finally:
        window.close()


__all__ = [
    "TITLE",
    "FinishDialog",
    "TemplateBuilderDialog",
    "ResultWindow",
    "fill_in_result",
    "run_template_builder",
    "show_result",
]
