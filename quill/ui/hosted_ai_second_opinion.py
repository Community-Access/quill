"""Second Opinion: ask a different AI to review the last answer (#2537).

Opened from **Second Opinion...** in the AI Conversation window both editors
share. The rule -- what is sent, to whom, and that a forwarded review is never
the person and is never relayed -- is the wx-free
:mod:`quill.core.ai.second_opinion`; this is the window.

**Top to bottom:** Review with, the list of other AIs that are set up, where
focus starts; Before you send, the consent sentence for the AI chosen; What
will be sent, the exact text; Send for Review; The first answer; Second
opinion; Close.

**Nothing is sent by opening the window.** Send for Review is the only thing
that sends, it is never the default button, and it sends the text in What will
be sent -- the same string, taken from the same variable -- to the one AI
chosen in the list. Where it is going is spoken as it goes. If that AI fails,
the failure is said and nothing is tried anywhere else.

**The review is shown, labelled, and goes nowhere.** It lands in Second
opinion under a line that says which AI wrote it and that these are not your
words. It is not added to the conversation, not sent back to the first AI and
not saved. It is announced when it arrives (first sentence and length when
long), because it lands in a field that does not have focus (GATE-13).

**Escape stops a review that is on its way**; with none on its way it closes
the window.

Every control has its F1 sentence at construction; Close has no access key.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import wx

from quill.core.ai import second_opinion as rule
from quill.core.ai.second_opinion import ForwardedReview, Reviewer
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.hosted_ai_dialogs import _PAD, _read_only

__all__ = ["STOPPED", "TITLE", "SecondOpinionDialog", "ask_second_opinion"]

TITLE = "Second Opinion"
STOPPED = "Stopped. No review was kept."


class SecondOpinionDialog(wx.Dialog):
    """Review *answer* (to *question*) with one of *choices*."""

    def __init__(
        self,
        parent: wx.Window | None,
        service: Any,
        question: str,
        answer: str,
        choices: Sequence[Reviewer],
        announce: Callable[[str], None],
    ) -> None:
        super().__init__(parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self._service = service
        self._question = question
        self._answer = answer
        self._choices = list(choices)
        self._announce = announce
        #: The one text that is both shown and sent.
        self._outgoing = rule.review_prompt(question, answer)
        self._pending: Any = None
        #: The review, once one has arrived. Shown here and nowhere else.
        self.review: ForwardedReview | None = None

        sizer = wx.BoxSizer(wx.VERTICAL)
        self.SetSizer(sizer)

        label = wx.StaticText(self, label="Review &with")
        self.who = wx.ListBox(self, style=wx.LB_SINGLE)
        set_accessible_name(self.who, "Review with")
        self.who.SetHelpText(
            "The other AIs you have set up. Choose the one to ask for a review of the "
            "last answer. The AI that wrote the answer is not listed, and nothing is "
            "sent by choosing."
        )
        self.who.Set([choice.name for choice in self._choices])
        self.who.SetSelection(0)
        self.who.SetMinSize(dip_size(self.who, 560, 70))
        self.who.Bind(wx.EVT_LISTBOX, lambda _e: self._show_consent())
        sizer.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        sizer.Add(self.who, 0, wx.EXPAND | wx.ALL, _PAD)

        self.consent = _read_only(
            self,
            sizer,
            "&Before you send",
            "",
            "What Send for Review will send, how much, and to which AI. It names the AI "
            "chosen in the list above.",
            grow=False,
        )
        self.outgoing = _read_only(
            self,
            sizer,
            "What will be s&ent",
            self._outgoing,
            "The exact text that Send for Review sends, all of it: one instruction, your "
            "last question, and the AI's last answer. Nothing else is sent.",
            lines=5,
        )

        send_row = wx.BoxSizer(wx.HORIZONTAL)
        # No access key, on purpose: the button is reached by Tab, past Before
        # you send and What will be sent, so the consent is met before it is.
        self._send = wx.Button(self, label="Send for Review")
        self._send.SetHelpText(
            "Sends the text in What will be sent to the AI chosen in the list, and to no "
            "other. The review appears in Second opinion. If that AI fails, nothing is "
            "tried anywhere else."
        )
        self._send.Bind(wx.EVT_BUTTON, lambda _e: self.send())
        send_row.Add(self._send, 0)
        sizer.Add(send_row, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)

        self.first = _read_only(
            self,
            sizer,
            "The &first answer",
            answer,
            "The answer being reviewed, as the first AI wrote it, so you can read the two "
            "one after the other.",
            lines=5,
        )
        self.second = _read_only(
            self,
            sizer,
            "Second &opinion",
            "",
            "The review, under a line saying which AI wrote it and that these are not "
            "your words. It is shown here only: it is not added to the conversation and "
            "not sent to the first AI.",
            lines=7,
        )

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText(
            "Closes this window and goes back to the conversation, which is as it was. "
            "The review is not kept."
        )
        buttons.AddStretchSpacer(1)
        buttons.Add(close, 0)
        sizer.Add(buttons, 0, wx.EXPAND | wx.ALL, _PAD)

        bind_close_button(self, close, modeless=False)
        apply_modal_ids(self, escape_id=wx.ID_CANCEL)
        self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self._show_consent()
        self.SetInitialSize(dip_size(self, 680, 640))
        self.who.SetFocus()

    # -- state ------------------------------------------------------------------ #

    @property
    def busy(self) -> bool:
        return self._pending is not None

    def chosen(self) -> Reviewer | None:
        index = self.who.GetSelection()
        return self._choices[index] if 0 <= index < len(self._choices) else None

    def _show_consent(self) -> None:
        reviewer = self.chosen()
        if reviewer is not None and not self.busy:  # never renamed under a request
            self.consent.SetValue(rule.consent_text(reviewer.name, self._question, self._answer))

    def _on_key(self, event: wx.KeyEvent) -> None:
        if event.GetKeyCode() == wx.WXK_ESCAPE and not event.HasAnyModifiers() and self.busy:
            self.stop()
            return  # consumed: Escape stopped the review, it does not also close
        event.Skip()

    def _on_close(self, event: wx.CloseEvent) -> None:
        self._cancel_pending()
        event.Skip()

    # -- sending ----------------------------------------------------------------- #

    def send(self) -> None:
        reviewer = self.chosen()
        if reviewer is None:
            self._announce("Choose an AI in Review with first.")  # not a dead key
            return
        if self.busy:
            self._announce("Still working. Escape stops.")  # not a dead key
            return
        self.review = None  # an earlier review is not left beside a new request
        self.second.SetValue("")
        self._announce(rule.destination_sentence(reviewer.name))
        holder: dict[str, Any] = {}
        self._pending = holder  # set before the call: a service may answer at once
        holder["request"] = self._service.converse(
            self._outgoing,  # exactly what What will be sent shows
            None,  # no document excerpts
            [],  # no conversation history
            on_done=lambda text, _quota, _dropped: self._reviewed(holder, reviewer, text),
            on_error=lambda problem: self._failed(holder, problem),
            requires=("text",),
            notify=False,
            connection=reviewer.connection,  # this one, and no other
        )

    def _mine(self, holder: dict[str, Any]) -> bool:
        return bool(self) and self._pending is holder

    def _settle(self) -> None:
        self._pending = None
        self._show_consent()  # the list may have moved while the request was out

    def _reviewed(self, holder: dict[str, Any], reviewer: Reviewer, text: str) -> None:
        from quill.core.ai.spoken_answer import spoken_delivery

        if not self._mine(holder):
            return  # stopped, or the window closed: nothing is shown or kept
        self._settle()
        self.review = ForwardedReview(reviewer.name, text)
        self.second.SetValue(self.review.labelled())
        self.second.SetInsertionPoint(0)
        # Landed in a field that does not have focus (GATE-13). Who wrote it first.
        self._announce(f"Second opinion from {reviewer.name}. {spoken_delivery(text)}")

    def _failed(self, holder: dict[str, Any], problem: str) -> None:
        if not self._mine(holder):
            return
        self._settle()
        # Labelled, so reading the field later cannot be taken for an AI's words.
        self.second.SetValue(f"No review. {problem}")
        self.second.SetInsertionPoint(0)
        self._announce(problem)

    # -- stopping ---------------------------------------------------------------- #

    def _cancel_pending(self) -> bool:
        holder = self._pending
        if holder is None:
            return False
        self._pending = None
        request = holder.get("request")
        cancel = getattr(self._service, "cancel", None)
        if callable(cancel):
            try:
                cancel(request)
            except Exception:  # noqa: BLE001 - the review is ignored either way
                pass
        return True

    def stop(self) -> None:
        """Escape while a review is on its way: stop, keep nothing."""
        if not self._cancel_pending():
            return
        self._show_consent()
        self._announce(STOPPED)


def ask_second_opinion(
    parent: wx.Window | None,
    service: Any,
    turns: Sequence[Any],
    announce: Callable[[str], None],
) -> None:
    """Second Opinion on the last answer in *turns*. With no answer yet, or no
    other AI set up, one sentence and no window; nothing is sent either way."""
    exchange = rule.last_exchange(turns)
    if exchange is None:
        announce(rule.NO_ANSWER_YET)
        return
    try:
        rows = list(service.connection_rows())
        wrote_it = str(getattr(service, "connection_in_use", "") or "")
        if wrote_it == "auto":
            wrote_it = str(service.auto_connection(("text",)) or "")
    except Exception:  # noqa: BLE001 - a service with no connections offers none
        rows, wrote_it = [], ""
    choices = rule.reviewers(rows, wrote_it)
    if not choices:
        announce(rule.NO_OTHER_AI)
        return
    dialog = SecondOpinionDialog(parent, service, exchange[0], exchange[1], choices, announce)
    try:
        show_modal_dialog(dialog, TITLE)
    finally:
        dialog._cancel_pending()  # noqa: SLF001 - Close while busy: stop the request too
        dialog.Destroy()
