"""Ask Aside: the window for a question that is not recorded (#2534).

Opened from **Ask Aside...** in the AI Conversation window both editors share.
What an aside is, and the rule that it records nothing and can change nothing,
is in :mod:`quill.core.ai.aside`; this is the window.

**Top to bottom:** what an aside is and what it uses, in a read-only field;
**Your side question**, where focus starts; **Answer**; **Earlier asides**, the
asides asked from this conversation window since it opened, newest first, each
row the question and the whole answer; then Ask, and Close.

**Focus stays in the question box**, as it does in the conversation: type,
send it, and the answer is announced when it arrives -- all of a short one,
the first sentence and the length of a long one (:func:`spoken_delivery`) --
because it lands in a field that does not have focus, the one case GATE-13 says
to speak. The whole answer is one Tab away.

**The Ask button is never disabled** while a question is being answered: a
button disabled under focus throws focus somewhere else. A second send says
"Still working. Escape stops." instead.

**Escape stops a question that is still being answered**, at once: the request
is cancelled, nothing is shown, and the window stays for the next question.
With nothing on its way, Escape closes the window like any dialog.

**Nothing is recorded.** This window never touches the conversation, the
transcript or the saved session: it is given the conversation only to *read*
what to send. The history lives in the :class:`~quill.core.ai.aside.AsideHistory`
the conversation window holds, and goes when that window closes.

Every control has its F1 sentence at construction; Close has no access key.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai.aside import AsideHistory, aside_prompt
from quill.core.ai.hosted_chat import Conversation
from quill.ui.accessible_names import set_accessible_name
from quill.ui.ai_prompt_box import add_send_key_toggle, make_prompt_box
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.hosted_ai_dialogs import _PAD, _read_only

__all__ = ["STOPPED", "TITLE", "AsideDialog", "ask_aside"]

TITLE = "Ask Aside"
STOPPED = "Stopped. Nothing was kept."
_NO_ASIDES = "No asides yet."


class AsideDialog(wx.Dialog):
    """Ask a side question about *conversation*; record nothing."""

    def __init__(
        self,
        parent: wx.Window | None,
        service: Any,
        conversation: Conversation,
        history: AsideHistory,
        announce: Callable[[str], None],
        *,
        ceiling: int,
        direct: bool = False,
        about: str = "",
        starter: str = "",
        review_current: Callable[[], bool] | None = None,
    ) -> None:
        super().__init__(parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self._service = service
        self._conversation = conversation
        self._history = history
        self._announce = announce
        self._ceiling = ceiling
        self._review_current = review_current
        #: The request on its way, or None. Set means "stop": nothing is delivered.
        self._pending: Any = None

        sizer = wx.BoxSizer(wx.VERTICAL)
        self.SetSizer(sizer)
        uses = (
            "It is sent with your own key or plan, like any message."
            if direct
            else "It uses one of your free requests, like any message."
        )
        description = about or (
            "A side question is sent to the AI with this conversation so far, so it can "
            f"answer about it. {uses} Neither the question nor the answer is added to the "
            "conversation, its transcript or the saved conversation, and an aside cannot "
            "change anything. Asides are kept in this list only until the conversation "
            "window is closed."
        )
        if review_current is not None:
            description += (
                " Review or edit the staged question here. Nothing is sent until you "
                "choose Ask. Your main instruction is unchanged."
            )
        _read_only(
            self,
            sizer,
            "About asides",
            description,
            "What an aside is: what is sent, what it uses, and what is not recorded.",
            grow=False,
        )

        label = wx.StaticText(self, label="Your side &question")
        self.question = make_prompt_box(  # the send key and its rules (#2549)
            self,
            name="Your side question",
            purpose=(
                "Type a question about the conversation so far. It is answered here and "
                "is not added to the conversation. Escape stops a question that is still "
                "being answered"
            ),
            send=lambda: self.ask(),
            announce=announce,
            lines=2,
        )
        if starter:
            self.question.ChangeValue(starter)
            self.question.SetInsertionPointEnd()
        sizer.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        sizer.Add(self.question, 0, wx.EXPAND | wx.ALL, _PAD)
        add_send_key_toggle(self, sizer, border=_PAD)

        self.answer = _read_only(
            self,
            sizer,
            "&Answer",
            "",
            "The answer to your latest side question, exactly as it arrived. It is also "
            "announced when it arrives: all of a short answer, the start of a long one.",
            lines=6,
        )

        list_label = wx.StaticText(self, label="&Earlier asides")
        self.earlier = wx.ListBox(self, style=wx.LB_SINGLE)
        set_accessible_name(self.earlier, "Earlier asides")
        self.earlier.SetHelpText(
            "The side questions asked from this conversation window since it was opened, "
            "newest first, each with its whole answer. They are not saved anywhere, and "
            "they go when the conversation window closes."
        )
        self.earlier.SetMinSize(dip_size(self.earlier, 560, 90))
        sizer.Add(list_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        sizer.Add(self.earlier, 1, wx.EXPAND | wx.ALL, _PAD)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self._ask = wx.Button(self, label="A&sk")
        self._ask.SetHelpText(
            "Sends your side question with the conversation so far. The same as "
            "the send key in the question box."
        )
        self._ask.Bind(wx.EVT_BUTTON, lambda _e: self.ask())
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText(
            "Closes this window and goes back to the conversation, which is as it was."
        )
        buttons.AddStretchSpacer(1)
        buttons.Add(self._ask, 0, wx.RIGHT, _PAD)
        buttons.Add(close, 0)
        sizer.Add(buttons, 0, wx.EXPAND | wx.ALL, _PAD)

        bind_close_button(self, close, modeless=False)
        apply_modal_ids(self, escape_id=wx.ID_CANCEL)
        self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self._show_history()
        self.SetInitialSize(dip_size(self, 640, 520))
        self.question.SetFocus()

    # -- state ------------------------------------------------------------------ #

    @property
    def busy(self) -> bool:
        return self._pending is not None

    def _show_history(self) -> None:
        rows = self._history.rows()
        self.earlier.Set(rows or [_NO_ASIDES])
        self.earlier.SetSelection(0)

    def _on_key(self, event: wx.KeyEvent) -> None:
        if event.GetKeyCode() == wx.WXK_ESCAPE and not event.HasAnyModifiers() and self.busy:
            self.stop()
            return  # consumed: Escape stopped the question, it does not also close
        event.Skip()

    def _on_close(self, event: wx.CloseEvent) -> None:
        self._cancel_pending()  # an answer never arrives in a window that has gone
        event.Skip()

    def _review_is_current(self) -> bool:
        check = getattr(self, "_review_current", None)
        if check is None:
            return True  # ordinary Ask Aside retains its existing contract
        try:
            return bool(check()) and not (
                wx.GetApp()
                and any(
                    dialog is not self and isinstance(dialog, wx.Dialog) and dialog.IsModal()
                    for dialog in wx.GetTopLevelWindows()
                )
            )
        except (AttributeError, RuntimeError):
            return False

    def _review_changed(self) -> None:
        self._say_in_answer(
            "The original conversation changed or is unavailable. Nothing was sent."
        )

    def _discard_stale_answer(self) -> None:
        self._pending = None
        self._announce("The original conversation changed or is unavailable. Nothing was kept.")

    # -- asking ------------------------------------------------------------------ #

    def ask(self) -> None:
        if self.busy:
            self._announce("Still working. Escape stops.")  # not a dead key
            return
        if not self._review_is_current():
            self._review_changed()
            return
        question = self.question.GetValue().strip()
        if not question:
            self._announce("Type a side question first.")
            return
        reason = self._service.unavailable_reason("chat")
        if reason:
            self._say_in_answer(reason)
            return
        prompt = aside_prompt(question)
        # A copy to measure with: history_for records what it left out on the
        # conversation it is asked on, and an aside leaves no trace there.
        view = Conversation(
            excerpts=list(self._conversation.excerpts), turns=list(self._conversation.turns)
        )
        if not view.fits(prompt, self._ceiling):
            self._say_in_answer(
                "That question is more than the limit accepts on its own. Shorten it. "
                "Nothing was sent and nothing was used."
            )
            return
        history = view.history_for(prompt, self._ceiling)
        self._announce("Working. Escape stops.")
        holder: dict[str, Any] = {}
        self._pending = holder  # set before the call: a service may answer at once
        request = self._service.converse(
            prompt,
            list(view.excerpts),
            history,
            on_done=lambda text, _quota, _dropped: self._answered(holder, question, text),
            on_error=lambda problem: self._failed(holder, problem),
            requires=("text",),
            notify=False,  # an aside is not a task: no notification when it ends
        )
        holder["request"] = request

    def _mine(self, holder: dict[str, Any]) -> bool:
        return bool(self) and self._pending is holder

    def _answered(self, holder: dict[str, Any], question: str, text: str) -> None:
        from quill.core.ai.spoken_answer import spoken_delivery

        if not self._mine(holder):
            return  # stopped, or the window closed: nothing is shown or kept
        if not self._review_is_current():
            self._discard_stale_answer()
            return
        self._pending = None
        self._history.add(question, text)
        self.answer.SetValue(text)
        self.answer.SetInsertionPoint(0)
        self._show_history()
        self.question.SetValue("")
        # The answer landed in a field that does not have focus (GATE-13).
        self._announce(spoken_delivery(text))

    def _failed(self, holder: dict[str, Any], problem: str) -> None:
        if not self._mine(holder):
            return
        if not self._review_is_current():
            self._discard_stale_answer()
            return
        self._pending = None
        self._say_in_answer(problem)

    def _say_in_answer(self, message: str) -> None:
        """A refusal or a failure: where it can be read again, and spoken."""
        self.answer.SetValue(message)
        self.answer.SetInsertionPoint(0)
        self._announce(message)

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
            except Exception:  # noqa: BLE001 - the answer is ignored either way
                pass
        elif request is not None and hasattr(request, "set"):
            request.set()
        return True

    def stop(self) -> None:
        """Escape while a question is being answered: stop, keep nothing."""
        if not self._cancel_pending():
            return
        self._announce(STOPPED)


def ask_aside(
    parent: wx.Window | None,
    service: Any,
    conversation: Conversation,
    history: AsideHistory,
    announce: Callable[[str], None],
    *,
    ceiling: int,
    direct: bool = False,
    starter: str = "",
    review_current: Callable[[], bool] | None = None,
) -> None:
    """Show the Ask Aside window over *parent*, with an optional unsent question."""
    dialog = AsideDialog(
        parent,
        service,
        conversation,
        history,
        announce,
        ceiling=ceiling,
        direct=direct,
        starter=starter,
        review_current=review_current,
    )
    try:
        show_modal_dialog(dialog, TITLE)
    finally:
        dialog._cancel_pending()  # noqa: SLF001 - Close while busy: stop the request too
        dialog.Destroy()
