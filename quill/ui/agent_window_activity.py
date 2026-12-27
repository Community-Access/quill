"""A task window's activity stream and its queue of waiting requests (#2576).

Mixed into :class:`~quill.ui.agent_window.AgentWindow`, and so into every
document, app and project task window. The window records what happens as it
happens -- :mod:`quill.core.ai.activity_stream` holds the two records -- and
the **Activity** button (Alt+V) opens them in
:mod:`quill.ui.agent_activity_window`.

**What is recorded, and where from.** What the person asked (``send``), each
step the engine reports (``_on_event``), each approval and its answer
(``_present``), a project's plan, command results, notes and changed files,
and the closing answer and outcome (``_finished``). Each is one call into
:meth:`_stream_add`; nothing is parsed back out of the conversation's text.

**Nothing here speaks.** The records fill in silently and the open Activity
window is brought up to date in place. What a task says aloud is still the
window's own outcome line, once.

**Turn Status** (:meth:`turn_status`) is the one sentence on whether the task
is working, waiting for you, done or stopped, built only from what is known.
"""

from __future__ import annotations

import time
from typing import Any

from quill.core.ai import activity_stream as streams
from quill.core.ai import agent_cues
from quill.core.ai.conversation_model import RecordKind
from quill.core.ai.events import AgentEvent, AgentEventKind
from quill.ui.agent_presenting_output import presenting
from quill.ui.agent_window_cues import AgentWindowCuesMixin

__all__ = ["AgentWindowActivityMixin", "answer_words"]

#: Events whose summary belongs in the transcript as a line of its own.
STEP_EVENTS = frozenset({
    AgentEventKind.AGENT_THINKING_SUMMARY,
    AgentEventKind.TOOL_CALL_REQUESTED,
    AgentEventKind.TOOL_CALL_COMPLETED,
    AgentEventKind.TOOL_CALL_DENIED,
    AgentEventKind.PATCH_APPLIED,
    AgentEventKind.WARNING,
    AgentEventKind.ERROR,
})


_EVENT_KINDS: dict[AgentEventKind, str] = {
    AgentEventKind.AGENT_THINKING_SUMMARY: streams.ACTION,
    AgentEventKind.TOOL_CALL_REQUESTED: streams.ACTION,
    AgentEventKind.TOOL_CALL_COMPLETED: streams.ACTION,
    AgentEventKind.PATCH_APPLIED: streams.ACTION,
    AgentEventKind.TOOL_CALL_DENIED: streams.DECISION,
    AgentEventKind.WARNING: streams.PROBLEM,
    AgentEventKind.ERROR: streams.PROBLEM,
}

_PAD = 8

#: What a row says once an approval question was answered.
_CHOICE_WORDS: dict[str, str] = {
    "once": "Allowed once.",
    "task": "Allowed for this task.",
    "deny": "Not allowed.",
}


def answer_words(value: Any) -> str:
    """What a row says once a project question was answered, whatever its type."""
    if isinstance(value, bool):
        return "You said yes." if value else "You said no."
    text = str(value or "")
    return _CHOICE_WORDS.get(text, f"You chose {text}." if text else "")


#: The one request that is a review of changes: it has its own cue (#2587).
REVIEW_REQUEST = "Review the changes this turn proposes."


class AgentWindowActivityMixin(AgentWindowCuesMixin):
    """The stream, the queue, the Activity button and Turn Status."""

    _hooks: Any
    _running: bool
    _held: str

    # -- the records ------------------------------------------------------------- #

    @property
    def stream(self) -> streams.ActivityStream:
        found = self.__dict__.get("_activity_stream")
        if found is None:
            found = streams.ActivityStream()
            self.__dict__["_activity_stream"] = found
        return found

    @property
    def pending(self) -> streams.PendingQueue:
        found = self.__dict__.get("_activity_pending")
        if found is None:
            found = streams.PendingQueue()
            self.__dict__["_activity_pending"] = found
        return found

    def _stream_begin(self, instruction: str) -> None:
        """A turn starts: what the person asked, and when."""
        self.__dict__["_turn_started_at"] = time.monotonic()
        self.stream.begin_turn(instruction)
        self._activity_changed()
        self._agent_cue(agent_cues.TASK_STARTED)  # what is recorded is what is cued (#2587)

    def _stream_outcome(self, outcome: Any) -> None:
        """A turn ended: its answer, its changes and how it ended. Nothing waits now."""
        self.pending.withdraw_all()
        self._withdraw_model_pending()
        answer = str(getattr(outcome, "answer", "") or "") or "".join(getattr(self, "_reply", []))
        self.stream.add(streams.ANSWER, answer)
        for change in getattr(outcome, "changes", ()) or ():
            self.stream.add(streams.CHANGED_FILE, str(change))
        error = str(getattr(outcome, "error", "") or "")
        summary = f"{getattr(outcome, 'summary', '')} {error}".strip()
        self.stream.add(streams.PROBLEM if error else streams.OUTCOME, summary)
        self._activity_changed()
        status = str(getattr(outcome, "status", "") or "")
        if status == "paused":  # held at a limit: its own falling cue (#2617)
            self._agent_cue(agent_cues.LIMIT_REACHED)
        elif error:
            self._agent_cue(agent_cues.ERROR)
        elif status != "cancelled" and not getattr(
            self, "_plan_running", False
        ):  # plan waits for review
            self._agent_cue(agent_cues.TASK_DONE)

    def _stream_failed(self, said: str) -> None:
        self.pending.withdraw_all()
        self._withdraw_model_pending()
        self.stream.add(streams.PROBLEM, said)
        self._activity_changed()
        self._agent_cue(agent_cues.ERROR)

    def _present(self, request: Any) -> None:
        """The approval question, with its place in the queue of what is waiting.

        Over :class:`~quill.ui.agent_approval.AgentApprovalsMixin`'s, so a
        question kept for later (#2541) and asked again is the same row: it
        stays waiting until it has an answer.
        """
        items = self.__dict__.setdefault("_pending_requests", {})
        futures = self.__dict__.setdefault("_pending_request_futures", {})
        item = items.get(id(request))
        if item is None:
            if getattr(request, "answered", False):
                super()._present(request)  # type: ignore[misc]  # Stop answered it first
                return
            item = items[id(request)] = self._pending_add(request.summary)
            futures[id(request)] = getattr(request, "_future", None)
        model = getattr(self, "_model", None)
        queue = self.pending
        owner = getattr(self, "_runtime_owner", None)
        session_key = getattr(self, "_runtime_key", "")
        record_id = self.__dict__.get("_pending_model_ids", {}).get(item.id)
        future = futures.get(id(request))
        try:
            super()._present(request)  # type: ignore[misc]
        finally:
            settled = future.done() if future is not None else getattr(request, "answered", True)
            if settled:
                if items.get(id(request)) is item:
                    items.pop(id(request))
                    if futures.get(id(request)) is future:
                        futures.pop(id(request), None)
                # A nested modal loop can retire this owner/model. Never settle
                # a reused integer row in a replacement conversation or queue.
                if (
                    self
                    and not getattr(self, "IsBeingDeleted", lambda: False)()
                    and getattr(self, "_model", None) is model
                    and self.pending is queue
                    and getattr(self, "_runtime_owner", None) is owner
                    and getattr(self, "_runtime_key", "") == session_key
                    and any(current is item for current in queue.items())
                    and self.__dict__.get("_pending_model_ids", {}).get(item.id) == record_id
                ):
                    same_future = getattr(request, "_future", None) is future
                    choice = future.result() if future is not None and future.done() else ""
                    if not same_future:
                        choice = "deny"  # only the original row may show the old denial
                    self._pending_done(
                        item,
                        _CHOICE_WORDS.get(str(choice), ""),
                        accepted=str(choice) in ("once", "task"),
                    )

    def _stream_add(self, kind: str, text: str) -> None:
        if self.stream.add(kind, text) is not None:
            self._activity_changed()

    def _stream_event(self, event: AgentEvent) -> None:
        kind = _EVENT_KINDS.get(event.kind)
        if kind and event.summary:
            self._stream_add(kind, event.summary)

    def _stream_plan(self, steps: list[str]) -> None:
        self.stream.add_plan(list(steps))
        self._activity_changed()
        self._agent_cue(agent_cues.PLAN_READY)

    def _stream_note(self, text: str) -> None:
        """A runner's note: a question for the person is a question, the rest notes."""
        kind = streams.QUESTION if text.startswith("Question for you:") else streams.NOTE
        self._stream_add(kind, text.removeprefix("Question for you:").strip())

    def _pending_add(self, sentence: str, *, kind: RecordKind = RecordKind.APPROVAL) -> Any:
        """A request joins the end of the queue; the row is also in the outline."""
        item = self.pending.add(sentence)
        model = getattr(self, "_model", None)
        if model is not None:
            record = model.open_request(kind, item.sentence)
            self.__dict__.setdefault("_pending_model_ids", {})[item.id] = record.id
        self.stream.add(streams.QUESTION, item.sentence)
        self._activity_changed()
        review = sentence == REVIEW_REQUEST
        self._agent_cue(agent_cues.CHANGES_READY if review else agent_cues.NEEDS_YOU)
        return item

    def _pending_done(
        self,
        item: Any,
        outcome: str = "",
        *,
        withdrawn: bool = False,
        accepted: bool = False,
    ) -> None:
        if item is None or not item.waiting:
            return
        self.pending.resolve(item, outcome, withdrawn=withdrawn)
        record_id = self.__dict__.get("_pending_model_ids", {}).pop(item.id, None)
        if record_id is not None:
            self._model.resolve_request(record_id, accepted=accepted and not withdrawn)
        if outcome and item.state == streams.ANSWERED:
            self.stream.add(streams.DECISION, f"{item.sentence} {outcome}")
        self._activity_changed()

    def _pending_withdraw_all(self) -> None:
        """Stop: nothing waits any more; every row keeps its place."""
        self.pending.withdraw_all()
        self._withdraw_model_pending()
        self._activity_changed()

    def _withdraw_model_pending(self) -> None:
        model = getattr(self, "_model", None)
        if model is not None:
            model.withdraw_pending()
        self.__dict__.get("_pending_model_ids", {}).clear()

    def _activity_changed(self) -> None:
        frame = self.__dict__.get("_activity_frame")
        if frame:
            try:
                frame.refresh()
            except RuntimeError:  # the window went away under a late event
                self.__dict__["_activity_frame"] = None

    # -- the button --------------------------------------------------------------- #

    def _add_activity_button(self, panel: Any, row: Any) -> None:
        import wx

        self.activity_button = wx.Button(panel, label="Acti&vity...")
        self.activity_button.SetHelpText(
            "Opens Agent Activity: this task as an outline, one sentence a row, and "
            "every approval or question it is waiting on, which you can answer from there."
        )
        self.activity_button.Bind(wx.EVT_BUTTON, lambda _e: self.show_activity())
        row.Add(self.activity_button, 0, wx.RIGHT, _PAD)

    def show_activity(self, focus: str = "activity") -> None:
        """Open Agent Activity on this task."""
        if presenting(self):
            self._hooks.announce("Exit Presenting before opening unmasked Agent Activity.")
            return
        insight = getattr(self._hooks, "insight", None)
        show = getattr(insight, "show_activity", None)
        if not callable(show):
            from quill.ui.agent_window_insight import NO_INSIGHT

            self._hooks.announce(NO_INSIGHT)
            return
        show(self, focus)

    def attach_activity_frame(self, frame: Any) -> None:
        """The open Activity window, kept so it is brought up to date in place."""
        self.__dict__["_activity_frame"] = frame

    # -- answering from the list ---------------------------------------------------- #

    def answer_pending(self, item: Any) -> None:
        """Open *item*'s own question. A window whose questions open at once has none queued."""
        from quill.ui.agent_activity_window import ALREADY_ANSWERED

        answer = getattr(self, "_answer_parked", None)
        if callable(answer) and answer(item):
            return
        self._hooks.announce(ALREADY_ANSWERED)

    def focus_instruction(self) -> None:
        """Redirect: come to this window's instruction field."""
        from quill.ui.hosted_ai_dialogs import focus_on, take_focus

        focus_on(self, self.instruction)  # type: ignore[arg-type, attr-defined]
        take_focus(self)  # type: ignore[arg-type]

    # -- Turn Status ----------------------------------------------------------------- #

    def _status_extra(self) -> tuple[str, ...]:
        """Further true sentences for Turn Status; a window adds what it knows."""
        return ()

    def turn_status(self) -> str:
        """Where this task stands, in one sentence group. Facts that exist, only."""
        if presenting(self):
            count = len(self.pending.waiting())
            return (
                "Working. " if self._running else "Not running. "
            ) + f"{count} requests waiting."
        started = self.__dict__.get("_turn_started_at")
        elapsed = time.monotonic() - started if started is not None and self._running else None
        return streams.turn_status(
            self.stream,
            self.pending,
            running=bool(self._running),
            held=bool(getattr(self, "_held", "")) and not self._running,
            elapsed=elapsed,
            extra=self._status_extra(),
        )
