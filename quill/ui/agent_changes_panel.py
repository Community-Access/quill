"""Read-only change reader; the live review broker alone may accept or apply."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai.agent_row_projection import reconcile_rows
from quill.core.ai.chat_navigation import ChatMessage
from quill.core.ai.conversation_changes_view import (
    ChangeFileRow,
    ChangeHunkRow,
    DiffStyle,
    change_file_rows,
    change_hunk_rows,
    review_hunk,
)
from quill.core.ai.conversation_model import ConversationModel, ModelEvent
from quill.ui.accessible_names import set_accessible_name
from quill.ui.agent_answer_list_panel import _report, _StableReport
from quill.ui.agent_views_host import ViewPosition
from quill.ui.ai_conversation_tools import read_message_as_text
from quill.ui.dpi import dip


class AgentChangesPanel(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        model: ConversationModel,
        *,
        composer: Callable[[], wx.TextCtrl | None],
        announce: Callable[[str], None],
    ) -> None:
        super().__init__(parent, style=wx.TAB_TRAVERSAL)
        self._model = model
        self._composer = composer
        self._announce = announce
        self._turn: int | None = None
        self._files: tuple[ChangeFileRow, ...] = ()
        self._hunks: tuple[ChangeHunkRow, ...] = ()
        self._reviewing: wx.Window | None = None
        self._pending_review: Callable[[ConversationModel, str], bool] | None = None
        self._review_button: wx.Button | None = None
        sizer = wx.BoxSizer(wx.VERTICAL)
        self.caption = wx.StaticText(self, label="No recorded file review decisions.")
        sizer.Add(self.caption, 0, wx.ALL, dip(self, 8))
        self.files = _report(
            self,
            "Changed files",
            "Review decisions, not proof of a write. Enter moves to hunks; "
            "Alt F2 reviews the current decision.",
            height=100,
        )
        self.reading_control = self.files
        self.hunks = _report(
            self,
            "Change hunks",
            "Enter or Alt F2 opens read-only review. No changes are applied here.",
            height=130,
        )
        self._file_rows = _StableReport(self.files)
        self._hunk_rows = _StableReport(self.hunks)
        sizer.Add(self.files, 1, wx.EXPAND | wx.ALL, dip(self, 8))
        sizer.Add(self.hunks, 1, wx.EXPAND | wx.ALL, dip(self, 8))
        sizer.Add(wx.StaticText(self, label="Diff style"), 0, wx.LEFT | wx.TOP, dip(self, 8))
        self.style = wx.Choice(self, choices=[str(style) for style in DiffStyle])
        self.style.SetSelection(0)
        set_accessible_name(self.style, "Diff style")
        self.style.SetHelpText(
            "Choose words, symbols, or before and after. Original review decisions are unchanged."
        )
        sizer.Add(self.style, 0, wx.EXPAND | wx.ALL, dip(self, 8))
        self.SetSizer(sizer)
        self.files.Bind(wx.EVT_LIST_ITEM_SELECTED, self._selected_file)
        self.files.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _event: self._focus_hunks())
        self.hunks.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _event: self._review_hunk())
        self.style.Bind(wx.EVT_CHAR_HOOK, self._style_key)
        for control in (self.files, self.hunks, self.style):
            control.Bind(wx.EVT_KILL_FOCUS, self._blur)

    def install_pending_review(self, review: Callable[[ConversationModel, str], bool]) -> None:
        """Project host only: opt in to reopening its real pending review."""
        self._pending_review = review
        button = wx.Button(self, label="Review pending changes...")
        button.SetHelpText(
            "Opens the existing Review Changes dialog for the selected file's waiting "
            "request. Review all changes in that request there, and choose Apply, Reject "
            "All, or Answer later. Recorded or settled changes cannot be applied here."
        )
        button.Bind(wx.EVT_BUTTON, lambda _event: self._open_pending_review())
        self.GetSizer().Add(button, 0, wx.ALL, dip(self, 8))
        self._review_button = button
        self.Layout()

    def _open_pending_review(self) -> None:
        record_id = self._file_rows.selected()
        if (
            self._pending_review is None
            or not record_id
            or self._reviewing is not None
            or not self.IsShownOnScreen()
            or self._review_button is None
            or not self._review_button.IsShownOnScreen()
        ):
            self._announce("Select a file with a waiting review first.")
            return
        button = self._review_button
        model = self._model
        self._reviewing = self.files
        try:
            opened = self._pending_review(model, record_id)
        finally:
            self._reviewing = None
        if not opened:
            self._announce("That file has no available pending review.")
        if (
            self
            and model is self._model
            and button
            and button.IsShownOnScreen()
            and wx.Window.FindFocus() is not button
            and wx.GetTopLevelParent(self).IsActive()
        ):
            focus = wx.Window.FindFocus()
            if focus is None or self.IsDescendant(focus):
                button.SetFocus()

    def reset(self, model: ConversationModel) -> None:
        self._model = model
        self._turn = None
        self._files = self._hunks = ()
        self._file_rows.clear()
        self._hunk_rows.clear()
        self._refresh_files()

    def _focus(self) -> wx.Window | None:
        return self._reviewing or wx.Window.FindFocus()

    def on_model_event(self, event: ModelEvent) -> None:
        self._refresh_files()

    def _blur(self, event: Any) -> None:
        wx.CallAfter(self._after_blur)
        event.Skip()

    def _after_blur(self) -> None:
        if self and self.IsShownOnScreen() and self._reviewing is None:
            self._refresh_files()

    def _refresh_files(self, *, explicit: bool = False) -> None:
        selected = self._file_rows.selected()
        focus = self._focus()
        controls = tuple(
            c for c in (self.files, self.hunks, self.style, self._review_button) if c is not None
        )
        if not explicit:
            if focus in controls and selected:
                try:
                    self._turn = self._model.record(selected).turn
                except KeyError:
                    self._turn = None
            elif focus not in controls:
                self._turn = None
        rows = change_file_rows(self._model, turn=self._turn)
        delta = reconcile_rows(
            self._files, rows, focused_id=selected if focus is self.files else ""
        )
        self._files = delta.rows
        self._file_rows.apply(delta)
        caption = (
            f"{len(rows)} recorded file review decisions."
            if rows
            else "No recorded file review decisions."
        )
        if self._turn is not None:
            caption += f" Turn {self._turn}."
        if self.caption.GetLabel() != caption:
            self.caption.SetLabel(caption)
        self._refresh_hunks()

    def _refresh_hunks(self) -> None:
        desired = change_hunk_rows(self._model, self._file_rows.selected())
        delta = reconcile_rows(
            self._hunks,
            desired,
            focused_id=self._hunk_rows.selected() if self._focus() is self.hunks else "",
        )
        self._hunks = delta.rows
        self._hunk_rows.apply(delta)

    def _selected_file(self, event: Any) -> None:
        if not self._file_rows.applying:
            self._refresh_hunks()
        event.Skip()

    def _focus_hunks(self) -> None:
        self._refresh_hunks()
        self.hunks.SetFocus()
        if self._hunk_rows.ids and not self._hunk_rows.selected():
            self._hunk_rows.select(self._hunk_rows.ids[0])

    def focus_messages(self) -> None:
        self.files.SetFocus()
        if self._file_rows.ids and not self._file_rows.selected():
            self._file_rows.select(self._file_rows.ids[0])
            self._refresh_hunks()

    def _style_key(self, event: Any) -> None:
        if (
            event.GetKeyCode() == wx.WXK_TAB
            and not (event.ControlDown() or event.AltDown() or event.ShiftDown())
            and self._review_button is None
            and (composer := self._composer()) is not None
        ):
            composer.SetFocus()
        else:
            event.Skip()

    def capture(self, focus: Any = None) -> ViewPosition:
        focus = wx.Window.FindFocus() if focus is None else focus
        if self._review_button is not None and focus is self._review_button:
            return ViewPosition(self._file_rows.selected(), "changes_review")
        if focus in (self.files, self.style):
            return ViewPosition(
                self._file_rows.selected(),
                "changes_style" if focus is self.style else "changes_files",
            )
        if focus is self.hunks:
            selected = self._hunk_rows.selected()
            row = next((row for row in self._hunks if row.id == selected), None)
            if row is not None:
                return ViewPosition(row.record_id, f"changes_hunk:{row.hunk_index}")
            return ViewPosition(self._file_rows.selected(), "changes_hunk")
        return ViewPosition()

    def restore(self, position: ViewPosition) -> None:
        if not position.pane:
            return
        try:
            self._turn = self._model.record(position.record_id).turn
        except KeyError:
            self._turn = None
        self._refresh_files(explicit=True)
        self._file_rows.select(position.record_id)
        if position.pane.startswith("changes_hunk"):
            self._refresh_hunks()
            _, _, index = position.pane.partition(":")
            self._hunk_rows.select(f"{position.record_id}:hunk:{index}")
            self.hunks.SetFocus()
        elif position.pane == "changes_review" and self._review_button is not None:
            self._review_button.SetFocus()
        elif position.pane == "changes_style":
            self.style.SetFocus()
        else:
            self.focus_messages()

    def _read(self, title: str, text: str, control: wx.Window) -> None:
        model = self._model
        self._reviewing = control
        try:
            completed = read_message_as_text(self, ChatMessage(1, 1, title, text))
        finally:
            self._reviewing = None
        if completed and self and model is self._model and control.IsShownOnScreen():
            control.SetFocus()

    def _review_hunk(self) -> None:
        selected = self._hunk_rows.selected()
        row = next((row for row in self._hunks if row.id == selected), None)
        if row is None:
            self._announce("No hunk selected.")
            return
        try:
            text = review_hunk(
                self._model,
                row.record_id,
                row.hunk_index,
                tuple(DiffStyle)[max(0, self.style.GetSelection())],
            )
        except KeyError:
            self._announce("That hunk is no longer recorded.")
            return
        self._read("Change hunk", text, self.hunks)

    def accessible_view(self) -> None:
        if wx.Window.FindFocus() is self.hunks:
            self._review_hunk()
            return
        row = next(
            (
                row
                for row in change_file_rows(self._model, turn=self._turn)
                if row.id == self._file_rows.selected()
            ),
            None,
        )
        if row is None:
            self._announce("No recorded file review decision selected.")
        else:
            self._read("File review decision", row.label, self.files)
