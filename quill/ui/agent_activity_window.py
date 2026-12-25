"""Agent Activity: what a task has done, and what it is waiting on (#2576).

One window for every AI task window in the family, opened by **Agent
Activity** (Alt+Shift+7) and **Answer Waiting Request** (Alt+Shift+3) in both
editors and by the **Activity** button (Alt+V) of the task window itself.

**The controls, in tab order.**

- **Waiting for you**: every approval and question of this task, oldest
  first, one sentence a row. Enter, or **Answer**, opens the selected
  request's own question -- the same dialog it would have opened in the task
  window, with the same buttons, so nothing is ever approved without its
  sentence having been read. An answered request keeps its row and says
  "Answered"; a new one joins the end. **The list never reorders**, so the row
  under the cursor is never moved.
- **Activity**: the task as an outline, one sentence a row: what you asked,
  each plan item, action, permission decision, question, changed file, answer
  and outcome. Rows are only ever added at the end.
- **Pending Decision** puts focus on the oldest request still waiting,
  **Latest Answer** on the newest answer, **Repeat Status** says in one
  sentence whether the task is working, waiting, done or stopped, and **Open
  as Document** opens the whole outline as a document with a heading for each
  turn and each part, for heading keys.
- **Stop** stops the task; **Redirect** goes to the task's instruction field,
  where what you type is sent to the running task.
- **Go Back** returns to the control you were on when you pressed Answer
  Waiting Request. Pressing that key again here does the same.

**Spoken (GATE-13).** Opening says nothing: the reader says the window and the
focused row, which is the request's sentence. This window says only what the
reader cannot know: the status sentence you asked for, and that there is
nothing waiting or no answer yet. Each goes through the editor's announcement
service, so it is brailled too (GATE-BRAILLE). The lists fill in silently.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import wx

from quill.core.ai import activity_stream as streams
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_listbox_activation
from quill.ui.dpi import dip_size
from quill.ui.hosted_ai_dialogs import _PAD, _close_row, focus_on

__all__ = ["ALREADY_ANSWERED", "NO_ANSWER_YET", "TITLE", "ActivityFrame", "ActivityHooks"]

TITLE = "Agent Activity"

ALREADY_ANSWERED = "That request is no longer waiting."
NO_ANSWER_YET = "There is no answer yet in this task."
FOCUS_WAITING = "waiting"
FOCUS_ACTIVITY = "activity"


@dataclass
class ActivityHooks:
    """What the window needs from the task window and the editor."""

    announce: Callable[[str], None]
    #: ``() -> ActivityStream`` and ``() -> PendingQueue``: the task's own records.
    stream: Callable[[], Any]
    pending: Callable[[], Any]
    #: ``(PendingItem) -> None``: open that request's own question.
    answer: Callable[[Any], None]
    #: ``() -> str``: one sentence on where the turn stands.
    status: Callable[[], str]
    stop: Callable[[], None]
    #: ``() -> None``: go to the task's instruction field.
    redirect: Callable[[], None]
    #: ``(title, markdown) -> None``: open the outline as a document.
    open_document: Callable[[str, str], None]
    #: ``() -> None``: return to where Answer Waiting Request was pressed.
    go_back: Callable[[], None]
    #: The task's name, for the document's title.
    task: str = "AI task"
    #: Answer Waiting Request's chord, so a second press here goes back.
    back_key: str = ""
    #: ``() -> bool``: whether Answer Waiting Request left somewhere to go back to.
    can_go_back: Callable[[], bool] = lambda: True


class ActivityFrame(wx.Frame):
    """Waiting for you, Activity, and the keys that move through them."""

    def __init__(self, parent: Any, hooks: ActivityHooks, *, focus: str = FOCUS_ACTIVITY) -> None:
        super().__init__(parent, title="Agent Activity")  # TITLE
        self._hooks = hooks
        self.SetHelpText(
            "Shows what the AI task has done so far as an outline, and every approval "
            "or question it is waiting on, so you can answer from here."
        )
        panel = wx.Panel(self)
        sizer = wx.BoxSizer(wx.VERTICAL)
        panel.SetSizer(sizer)

        waiting_label = wx.StaticText(panel, label="&Waiting for you")
        self.waiting = wx.ListBox(panel, style=wx.LB_SINGLE)
        set_accessible_name(self.waiting, "Waiting for you")
        self.waiting.SetHelpText(
            "Every approval and question this task has asked, oldest first, one "
            "sentence each. Press Enter on one that is waiting to open its question. "
            "An answered one stays in its place and says Answered, so the list never "
            "moves under you."
        )
        apply_listbox_activation(self.waiting, lambda _e: self.answer())
        sizer.Add(waiting_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        sizer.Add(self.waiting, 1, wx.EXPAND | wx.ALL, _PAD)

        activity_label = wx.StaticText(panel, label="Acti&vity")
        self.activity = wx.ListBox(panel, style=wx.LB_SINGLE)
        set_accessible_name(self.activity, "Activity")
        self.activity.SetHelpText(
            "The task as an outline, one sentence a row, oldest first: what you "
            "asked, each plan item, action, permission decision, question, changed "
            "file, answer and outcome. New rows are added at the end."
        )
        sizer.Add(activity_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        sizer.Add(self.activity, 3, wx.EXPAND | wx.ALL, _PAD)

        row = wx.BoxSizer(wx.HORIZONTAL)
        self.answer_button = wx.Button(panel, label="&Answer...")
        self.answer_button.SetHelpText(
            "Opens the selected request's own question, with its own buttons. "
            "Nothing is allowed until you choose there."
        )
        self.answer_button.Bind(wx.EVT_BUTTON, lambda _e: self.answer())
        pending = wx.Button(panel, label="&Pending Decision")
        pending.SetHelpText(
            "Puts the cursor on the oldest request still waiting for you, in the "
            "Waiting for you list."
        )
        pending.Bind(wx.EVT_BUTTON, lambda _e: self.go_to_pending())
        latest = wx.Button(panel, label="&Latest Answer")
        latest.SetHelpText("Puts the cursor on the task's newest answer, in the Activity list.")
        latest.Bind(wx.EVT_BUTTON, lambda _e: self.go_to_latest_answer())
        status = wx.Button(panel, label="Repeat Stat&us")
        status.SetHelpText(
            "Says in one sentence whether the task is working, waiting for you, "
            "finished or stopped."
        )
        status.Bind(wx.EVT_BUTTON, lambda _e: self.repeat_status())
        document = wx.Button(panel, label="Open as &Document")
        document.SetHelpText(
            "Opens the whole outline as a document, with a heading for each turn and "
            "each part of it, so heading keys move through it."
        )
        document.Bind(wx.EVT_BUTTON, lambda _e: self.open_document())
        for button in (self.answer_button, pending, latest, status, document):
            row.Add(button, 0, wx.RIGHT, _PAD)
        sizer.Add(row, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)

        stop = wx.Button(panel, label="S&top")
        stop.SetHelpText(
            "Stops the task now, and answers every request still waiting with no. "
            "Changes already applied stay."
        )
        stop.Bind(wx.EVT_BUTTON, lambda _e: self.stop())
        redirect = wx.Button(panel, label="&Redirect")
        redirect.SetHelpText(
            "Goes to the task's instruction field. What you type there and send goes "
            "to the running task as a follow-up."
        )
        redirect.Bind(wx.EVT_BUTTON, lambda _e: self._hooks.redirect())
        back = wx.Button(panel, label="Go &Back")
        back.SetHelpText(
            "Returns to the control you were on when you pressed Answer Waiting "
            "Request. Pressing that key again does the same. If you opened this "
            "window another way, it goes to the oldest request still waiting."
        )
        back.Bind(wx.EVT_BUTTON, lambda _e: self.go_back())
        _close_row(self, sizer, stop, redirect, back)
        #: The task window whose Activity button opened this; closing returns there.
        self.return_to: Any = None
        self.Bind(wx.EVT_CLOSE, self._on_close)

        self._bind_back_key(hooks.back_key)
        self.SetInitialSize(dip_size(self, 760, 600))
        self.Centre()
        self.refresh()
        self.show_list(focus)

    def _bind_back_key(self, chord: str) -> None:
        """Answer Waiting Request's own chord, here, goes back (a second press)."""
        entry = wx.AcceleratorEntry()
        if not chord or not entry.FromString(chord):
            return
        if entry.GetFlags() == wx.ACCEL_ALT and chr(entry.GetKeyCode() & 0xFF).isalpha():
            return  # a rebind to Alt+letter would swallow one of this window's access keys
        self._back_id = wx.NewIdRef()  # kept: a dropped reference lets wx reissue the id
        entry.Set(entry.GetFlags(), entry.GetKeyCode(), self._back_id)
        self.SetAcceleratorTable(wx.AcceleratorTable([entry]))
        self.Bind(wx.EVT_MENU, lambda _e: self.go_back(), id=self._back_id)

    def go_back(self) -> None:
        """Return to where Answer Waiting Request was pressed; else to what is waiting."""
        if self._hooks.can_go_back():
            self._hooks.go_back()
        else:
            self.go_to_pending()

    def stop(self) -> None:
        """Stop the task, and say where it now stands: the press is otherwise silent."""
        self._hooks.stop()
        self._hooks.announce(self._hooks.status())

    def _on_close(self, event: Any) -> None:
        """Closing goes back to the task window that opened this, not to the editor."""
        event.Skip()
        target, self.return_to = self.return_to, None
        if target:
            wx.CallAfter(_raise, target)

    # -- the lists ------------------------------------------------------------------ #

    def refresh(self) -> None:
        """Bring both lists up to date in place: rows change words or are added, never moved."""
        pending_rows = list(self._hooks.pending().rows())
        for index, text in enumerate(pending_rows):
            if index >= self.waiting.GetCount():
                self.waiting.Append(text)
            elif self.waiting.GetString(index) != text:
                self.waiting.SetString(index, text)
        activity_rows = list(self._hooks.stream().rows())
        for text in activity_rows[self.activity.GetCount() :]:
            self.activity.Append(text)
        # A list with rows always has one selected, so Enter and Answer have a
        # row to act on however the window was opened. Silent while unfocused.
        if self.waiting.GetCount() and self.waiting.GetSelection() == wx.NOT_FOUND:
            index = self._hooks.pending().first_waiting_index()
            self.waiting.SetSelection(index if index >= 0 else 0)

    def show_list(self, focus: str) -> None:
        """Put focus on one of the lists the next time this window takes focus."""
        if focus == FOCUS_WAITING and self.waiting.GetCount():
            index = self._hooks.pending().first_waiting_index()
            self.waiting.SetSelection(index if index >= 0 else self.waiting.GetCount() - 1)
            focus_on(self, self.waiting)
            return
        if self.activity.GetCount() and self.activity.GetSelection() == wx.NOT_FOUND:
            self.activity.SetSelection(self.activity.GetCount() - 1)
        focus_on(self, self.activity if self.activity.GetCount() else self.waiting)

    # -- what the person does --------------------------------------------------------- #

    def answer(self) -> None:
        """Open the selected request's own question. Never answers by itself."""
        items = self._hooks.pending().items()
        index = self.waiting.GetSelection()
        if not 0 <= index < len(items):
            self.go_to_pending()  # to the request, or "Nothing is waiting for you."
            return
        item = items[index]
        if not item.waiting:
            self._hooks.announce(ALREADY_ANSWERED)
            return
        self._hooks.answer(item)
        if self:
            self.refresh()

    def go_to_pending(self) -> None:
        """Jump to the oldest request still waiting."""
        index = self._hooks.pending().first_waiting_index()
        if index < 0:
            self._hooks.announce(streams.NOTHING_WAITING)
            return
        self.waiting.SetSelection(index)
        self.waiting.SetFocus()  # the reader says the row, which is the request

    def go_to_latest_answer(self) -> None:
        """Jump to the newest answer in the outline."""
        index = self._hooks.stream().latest_index(streams.ANSWER)
        if not 0 <= index < self.activity.GetCount():
            self._hooks.announce(NO_ANSWER_YET)
            return
        self.activity.SetSelection(index)
        self.activity.SetFocus()

    def repeat_status(self) -> None:
        """Say where the turn stands, in one sentence."""
        self._hooks.announce(self._hooks.status())

    def open_document(self) -> None:
        title = f"{self._hooks.task}: activity"
        self._hooks.open_document(title, self._hooks.stream().render_markdown(title))


def _raise(window: Any) -> None:
    if window:  # it may have closed in the meantime
        window.Raise()
