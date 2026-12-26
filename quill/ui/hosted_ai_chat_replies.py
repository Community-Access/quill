"""Which conversation a reply belongs to, and what happens to a late one.

Mixed into :class:`quill.ui.hosted_ai_chat.AiChatFrame`, the one AI
Conversation window QUILL and QUILL Lite share. Split from that module under
GATE-11 when it gained the rule below (#4705 rows 2 and 14).

A reply takes seconds, and the window stays live while it is on its way. Three
things can happen first:

* **New Conversation**, or a saved conversation opened: the reply used to be
  added to whichever conversation was showing when it arrived -- an answer to
  a question that conversation never asked, saved into its file as well.
* **The window is closed**: the reply used to be read aloud and then thrown
  away, although every other reply is saved as it goes.

One rule covers both. Each request remembers the conversation it was sent from
(:class:`Asked`), and a reply is only ever added to that conversation:

* still showing -- the ordinary case, handled by the window;
* replaced -- saved with the conversation it answers, never shown in the new
  one, and said in one short sentence so a spent request is not a mystery;
* window closed -- saved with its conversation and read aloud once, as before.
  What was heard can now be found again in Saved Conversations;
* replaced *and* closed -- saved, and not spoken: it was walked away from twice.

A sentence about a reply is only ever spoken when it says truthfully what
became of it: nothing is announced and then silently dropped.

**A decline is not a failure, and not an answer** (#2612). A reply that is a
refusal or empty, or a failure that is the provider refusing on a content or
safety policy (:mod:`quill.core.ai.provider_refusals`), is kept as its own row
the transcript names "AI, declined", saved with the conversation like any
reply, and said once: "Declined", the AI's own reason, and that it was not
sent again. Nothing is retried and no other AI is asked. Every failure and
decline is also remembered, raw words and all, for the diagnostic bundle
(:mod:`quill.core.ai.failure_record`).
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.ai.hosted_chat import Conversation, reads_as_declined

__all__ = [
    "Asked",
    "ChatRepliesMixin",
    "LATE_NOT_KEPT",
    "LATE_SAVED",
    "LATE_SAME",
    "declined_failure",
    "remember_failure",
]

LATE_SAVED = (
    "A reply to the earlier conversation arrived. It is saved with that conversation, "
    "in Saved Conversations."
)
LATE_NOT_KEPT = "A reply to the earlier conversation arrived and was not kept."
LATE_SAME = "A reply to your earlier message arrived and was added to this conversation."

_CODE_TAIL = re.compile(r"\s*Error code QUILL-[A-Z0-9-]+\.\s*$")


def declined_failure(problem: str) -> str:
    """The provider's refusal sentence when a failure was a decline, else "".

    The error code a failure sentence ends with is left off: the row is a
    decline, and the code is in the diagnostic bundle.
    """
    from quill.core.ai.task_failures import Layer, explain

    if explain(problem).layer is not Layer.DECLINED:
        return ""
    return _CODE_TAIL.sub("", problem).strip()


def remember_failure(problem: str, status: str = "error") -> None:
    """Keep an Ask failure for the diagnostic bundle (never raises)."""
    from quill.core.ai.failure_record import remember
    from quill.core.ai.task_failures import explain

    found = explain(problem)
    remember("Ask", status, layer=str(found.layer), code=found.code, detail=problem)


@dataclass(frozen=True, slots=True)
class Asked:
    """The conversation a request was sent from."""

    generation: int
    conversation: Conversation
    session: Any


class ChatRepliesMixin:
    """Reply ownership and saving for the AI Conversation window."""

    _announce: Callable[[str], None]
    _conversation: Conversation
    _session: Any
    _store: Path | None
    _busy: bool
    _send_button: Any
    _generation: int = 0

    def _asked(self) -> Asked:
        """This moment's conversation, for the request about to be sent."""
        return Asked(self._generation, self._conversation, self._session)

    def _watch_close(self) -> None:
        """Know the moment the window is closed. Close destroys a frame at the
        next idle, not at once, and a reply can land in between."""
        import wx

        self.Bind(wx.EVT_CLOSE, self._on_closing)  # type: ignore[attr-defined]

    def _on_closing(self, event: Any) -> None:
        self._closing = True
        self._views.close()  # type: ignore[attr-defined]
        event.Skip()

    def _gone(self) -> bool:
        """Whether the window is closed: destroyed, or closed and waiting to be."""
        return bool(getattr(self, "_closing", False)) or not self

    def _is_current(self, asked: Asked) -> bool:
        return asked.generation == self._generation

    # -- a decline, and a failure --------------------------------------------- #

    def _take_sent(self, message: str) -> None:
        """Only what was sent leaves the message box: anything said or typed
        while waiting stays."""
        box = self._message  # type: ignore[attr-defined]
        current = box.GetValue().strip()
        if current.startswith(message):
            box.SetValue(current[len(message) :].strip())
        box.SetInsertionPointEnd()

    def _declined(self, message: str, words: str, *, detail: str = "") -> None:
        """The AI declined *message*: its own row, said once, never sent again."""
        from quill.core.ai.picture_declines import declined_reason
        from quill.core.ai.provider_refusals import EMPTY_SENTENCE
        from quill.core.ai.task_failures import DECLINED_REMEDY

        words = words.strip() or EMPTY_SENTENCE.format(name="The AI")
        self._busy = False
        self._conversation.add("user", message)
        self._conversation.add("assistant", words, declined=True)
        from quill.core.ai.conversation_model import SessionState

        self._conversation.model.set_state(SessionState.DONE)
        self._save_exchange(message, words)
        self._take_sent(message)
        self._send_button.Enable()
        self._status.SetValue("Declined.")  # type: ignore[attr-defined]
        remember_failure(detail or words, "declined")
        self._announce(f"Declined. {declined_reason(words)} {DECLINED_REMEDY}")

    def _failed(self, message: str, asked: Any = None, sent: str = "") -> None:
        """A request failed: said where the person is, unless it was a decline."""
        if asked is not None and not self._is_current(asked):
            return  # the conversation it failed in was left: nothing to report here
        refusal = declined_failure(message)
        if refusal and sent and not self._gone():
            self._declined(sent, refusal, detail=message)  # declined, not broken
            return
        remember_failure(message)
        self._conversation.model.finish("error", error=True)
        self._busy = False
        if self._gone():
            self._announce(message)
            return
        from quill.ui.hosted_ai_dialogs import show_problem

        self._send_button.Enable()
        show_problem(self, self._status, message, self._announce)  # type: ignore[attr-defined]

    def _leave_pending_behind(self) -> None:
        """The conversation is being replaced: whatever is on its way belongs
        to the one before, and this one may send straight away."""
        self._generation += 1
        if self._busy:
            self._busy = False
            self._send_button.Enable()

    # -- saving -------------------------------------------------------------- #

    def _record(self, conversation: Conversation, session: Any, message: str, text: str) -> Any:
        """Save one exchange of *conversation* into *session* (the store Ask
        Quill uses). Returns the session it is now in; never raises."""
        if self._store is None:
            return session
        from quill.core.ai.sessions import record_exchange

        try:
            if session is None:
                # A Follow Up starts with the question and answer it came
                # from: they open the saved conversation too.
                earlier = conversation.turns[:-2]
                for asked, answered in zip(earlier[::2], earlier[1::2], strict=False):
                    session = record_exchange(
                        session, asked.text, answered.text, directory=self._store
                    )
            session = record_exchange(session, message, text, directory=self._store)
        except Exception:  # noqa: BLE001 - a disk that will not write costs the copy only
            pass
        return session

    def _save_exchange(self, message: str, text: str) -> None:
        """Save this exchange of the conversation showing. Never fails the reply."""
        self._session = self._record(self._conversation, self._session, message, text)

    # -- a reply whose conversation is no longer showing ---------------------- #

    def _late_reply(self, asked: Asked, message: str, text: str, *, closed: bool) -> None:
        """A reply arrived after its conversation was replaced or its window closed."""
        from quill.core.ai.spoken_answer import spoken_delivery

        replaced = not self._is_current(asked)
        if replaced and not closed and self._same_saved(asked):
            # The same saved conversation, opened again while its reply was on
            # the way: it is the conversation showing, so that is where it goes
            # (and one session object keeps writing the file).
            self._conversation.add("user", message)
            self._conversation.add("assistant", text, declined=reads_as_declined(text))
            self._conversation.model.finish("completed")
            self._save_exchange(message, text)
            self._announce(f"{LATE_SAME} {spoken_delivery(text)}")
            return
        asked.conversation.add("user", message)
        asked.conversation.add("assistant", text, declined=reads_as_declined(text))
        asked.conversation.model.finish("completed")
        before = asked.session
        after = self._record(asked.conversation, before, message, text)
        saved = self._store is not None and after is not None and after is not before
        if not replaced:
            self._session = after  # the window is gone, but keep one truth
            self._announce(spoken_delivery(text))  # closed while waiting: still said, once
        elif not closed:
            self._announce(LATE_SAVED if saved else LATE_NOT_KEPT)

    def _same_saved(self, asked: Asked) -> bool:
        mine = getattr(self._session, "session_id", None)
        return bool(mine) and mine == getattr(asked.session, "session_id", None)
