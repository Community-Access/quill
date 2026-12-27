"""Native read-only Terminal look over the existing conversation, not a shell."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import wx

from quill.core.ai.agent_terminal_commands import PromptHistory, SlashCommand, complete_slash
from quill.core.ai.answer_list import chat_message_for
from quill.core.ai.conversation_model import ConversationModel, ModelEvent, Record, RecordKind
from quill.ui.agent_look_position import restore_text_range, text_chars
from quill.ui.agent_publication_scope import PUBLICATION_HELD
from quill.ui.agent_terminal_history import (
    HISTORY_HELD,
    HistoryReviewLease,
    recall_history,
    retire_history_dialog,
)
from quill.ui.agent_views_host import ViewPosition
from quill.ui.ai_conversation_tools import read_message_as_text
from quill.ui.conversation_read_privacy import ReadReviewScope, owner_protected
from quill.ui.read_only_text import reading_field

_TAGS = {
    RecordKind.PLAN: "plan",
    RecordKind.STEP: "run",
    RecordKind.TOOL_CALL: "run",
    RecordKind.COMMAND: "run",
    RecordKind.FILE_CHANGE: "edit",
    RecordKind.QUESTION: "ask",
    RecordKind.APPROVAL: "ask",
    RecordKind.ANSWER: "done",
    RecordKind.ERROR: "error",
    RecordKind.LIMIT: "limit",
    RecordKind.NOTE: "note",
}


def terminal_line(record: Record) -> str:
    tag = "you" if record.speaker == "You" else _TAGS[record.kind]
    # The exact content is retained in the model; Alt F2 opens it without
    # interpreting markup. Only the console representation is one event/line.
    body = " ".join(record.full_text.splitlines())
    return f"{tag}> [{record.state.value}] {body}\n"


@dataclass(frozen=True, slots=True)
class _Span:
    identity: str
    start: int
    end: int


class AgentTerminalPanel(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        model: ConversationModel,
        *,
        composer: Callable[[], wx.TextCtrl | None],
        announce: Callable[[str], None],
        available: Callable[[], set[SlashCommand]],
    ) -> None:
        super().__init__(parent, style=wx.TAB_TRAVERSAL)
        self._model = model
        self._composer = composer
        self._announce = announce
        self._available = available
        self._history = PromptHistory()
        self._draft_selection = (0, 0)
        self._seen: dict[str, str] = {}
        self._spans: list[_Span] = []
        self._length = 0
        self._history_turns: set[int] = set()
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(wx.StaticText(self, label="Terminal output"), 0, wx.LEFT | wx.TOP, 8)
        self.output = reading_field(
            self,
            "",
            name="Terminal output",
            monospace=True,
            wrap=False,
            min_lines=10,
            min_chars=55,
        )
        self.output.SetHelpText(
            "Read-only event lines. Arrow to read; Alt F2 opens full record. "
            "Escape returns to the same prompt. Shift Up from prompt returns here. "
            "Prompt Up and Down recall instruction history; Control R searches; "
            "Tab completes available local slash commands. This is not a shell. "
            "Where available, /btw followed by a question opens Ask Aside for review. "
            "The side question is not sent until Ask, and your main draft stays here."
        )
        sizer.Add(self.output, 1, wx.EXPAND | wx.ALL, 8)
        self.SetSizer(sizer)
        self.output.Bind(wx.EVT_CHAR_HOOK, self._output_key)

    def reset(self, model: ConversationModel) -> None:
        self._model = model
        self._history = PromptHistory()
        self._seen.clear()
        self._spans.clear()
        self._length = 0
        self._history_turns.clear()
        self.output.ChangeValue("")

    def _append(self, identity: str, line: str) -> None:
        start = self._length
        self._length += len(line)
        self._spans.append(_Span(identity, start, self._length))
        selection = self.output.GetSelection()
        caret = self.output.GetInsertionPoint()
        end = self.output.GetLastPosition()
        reading = wx.Window.FindFocus() is self.output
        self.output.AppendText(line)
        if reading or selection != (end, end):
            if selection[0] == selection[1]:
                self.output.SetInsertionPoint(caret)
            else:
                self.output.SetSelection(*selection)
        else:
            self.output.SetInsertionPointEnd()

    def on_model_event(self, event: ModelEvent) -> None:
        for turn in self._model.turns:
            if turn.number and turn.number not in self._history_turns:
                self._history.remember(turn.instruction)
                self._history_turns.add(turn.number)
        for identity in event.record_ids:
            row = self._model.record(identity)
            line = terminal_line(row)
            if self._seen.get(identity) == line:
                continue
            self._seen[identity] = line
            self._append(identity, line)

    def focus_messages(self) -> None:
        self.output.SetFocus()

    def _at(self, offset: int) -> _Span | None:
        return next(
            (span for span in self._spans if span.start <= offset < span.end),
            self._spans[-1] if self._spans and offset == self._length else None,
        )

    def capture(self, focus: Any = None) -> ViewPosition:
        focus = wx.Window.FindFocus() if focus is None else focus
        if focus is not self.output:
            return ViewPosition()
        caret = text_chars(self.output, self.output.GetInsertionPoint())
        span = self._at(caret)
        selection = tuple(text_chars(self.output, n) for n in self.output.GetSelection())
        return ViewPosition(
            span.identity if span else "", "terminal", caret, (selection[0], selection[1])
        )

    def restore(self, position: ViewPosition) -> None:
        if not position.pane:
            return
        if position.pane == "terminal":
            restore_text_range(self.output, position.caret, position.selection)
        else:
            span = next((span for span in self._spans if span.identity == position.record_id), None)
            if span is not None:
                restore_text_range(self.output, span.start, (span.start, span.start))
        self.focus_messages()

    def accessible_view(self) -> None:
        position = self.capture(self.output)
        if not position.record_id:
            self._announce("No terminal record selected.")
            return
        previous = wx.Window.FindFocus()
        completed = read_message_as_text(self, chat_message_for(self._model, position.record_id))
        if completed and previous and previous.IsShownOnScreen():
            previous.SetFocus()

    def _output_key(self, event: Any) -> None:
        if event.GetKeyCode() == wx.WXK_ESCAPE:
            composer = self._composer()
            if composer is not None:
                composer.SetFocus()
                return
        event.Skip()

    def handle_prompt_key(self, event: Any) -> bool:
        composer = self._composer()
        if composer is None or wx.Window.FindFocus() is not composer:
            return False
        key = event.GetKeyCode()
        if event.AltDown():
            return False
        if event.ShiftDown() and not event.ControlDown() and key == wx.WXK_UP:
            self.focus_messages()
            return True
        if event.ShiftDown():
            return False
        if event.ControlDown() and key == ord("R"):
            self._search(composer)
            return True
        if event.ControlDown():
            return False
        value = composer.GetValue()
        if key in (wx.WXK_UP, wx.WXK_DOWN):
            if "\n" in value or composer.GetSelection()[0] != composer.GetSelection()[1]:
                return False
            return recall_history(self, composer, previous=key == wx.WXK_UP)
        if key == wx.WXK_TAB:
            choices = complete_slash(value, self._available())
            if len(choices) == 1 and choices[0] != value.casefold():
                composer.ChangeValue(choices[0])
                composer.SetInsertionPointEnd()
                return True
            if len(choices) > 1:
                self._announce(", ".join(choices))
            # Complete, ambiguous or unavailable: Tab remains ordinary navigation.
            return False
        if key not in (wx.WXK_LEFT, wx.WXK_RIGHT, wx.WXK_HOME, wx.WXK_END):
            self._history.reset_navigation()
        return False

    def _search(self, composer: wx.TextCtrl) -> None:
        from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog

        if owner_protected(self):
            self._announce(HISTORY_HELD)
            return
        lease = HistoryReviewLease.capture(self, composer)
        if lease is None:
            self._announce(PUBLICATION_HELD)
            return
        try:
            query = wx.TextEntryDialog(
                self, "Literal text to find in history", "Search instructions"
            )
            scope = ReadReviewScope(self)
            try:
                query.SetHelpText(
                    "Type part of a previous instruction. Escape keeps the current draft."
                )
                apply_modal_ids(
                    query,
                    affirmative_id=wx.ID_OK,
                    affirmative_label="OK",
                    cancel_id=wx.ID_CANCEL,
                    cancel_label="Cancel",
                )
                scope.bind_native(query, lambda: retire_history_dialog(query))
                if not lease.valid or not scope.check():
                    return
                if show_modal_dialog(query, "Search instructions") != wx.ID_OK:
                    return
                if not lease.valid or not scope.check():
                    return
                literal = query.GetValue()
            finally:
                scope.close()
                if query:
                    query.Destroy()
            if not lease.valid:
                self._announce(PUBLICATION_HELD)
                return
            rows = lease.history.search(literal)
            if not lease.valid:
                self._announce(PUBLICATION_HELD)
                return
            if not rows:
                self._announce("No matching previous instructions.")
                return
            choose = wx.SingleChoiceDialog(
                self, "Select an instruction", "Instruction history", list(rows)
            )
            scope = ReadReviewScope(self)
            try:
                choose.SetHelpText("Enter recalls the chosen instruction. Nothing is sent.")
                apply_modal_ids(
                    choose,
                    affirmative_id=wx.ID_OK,
                    affirmative_label="OK",
                    cancel_id=wx.ID_CANCEL,
                    cancel_label="Cancel",
                )
                scope.bind_native(choose, lambda: retire_history_dialog(choose))
                if not lease.valid or not scope.check():
                    return
                if show_modal_dialog(choose, "Instruction history") != wx.ID_OK:
                    return
                if not lease.valid or not scope.check():
                    return
                index = choose.GetSelection()
                if (
                    0 <= index < len(rows)
                    and lease.history.search(literal) == rows
                    and lease.valid
                    and scope.check()
                ):
                    composer.ChangeValue(rows[index])
                    if lease.source_current and composer.GetValue() == rows[index]:
                        composer.SetInsertionPointEnd()
                        self._history.reset_navigation()
                elif not lease.valid or not scope.check():
                    self._announce(PUBLICATION_HELD)
            finally:
                scope.close()
                if choose:
                    choose.Destroy()
        finally:
            lease.close()
