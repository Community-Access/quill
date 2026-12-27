"""The conversation window: talk back and forth with AI help.

Shared by both editors, like the pad (:mod:`quill.ui.hosted_ai_pad`), and built
from the same furniture (:mod:`quill.ui.hosted_ai_dialogs`): a modeless frame,
Close bound by hand, every sentence in a read-only field Tab can reach.

**Where focus lives.** In the message box, the whole time. Type, send (Enter
unless changed, :mod:`quill.ui.ai_prompt_box`), and keep typing: the reply is
read aloud when it arrives in the transcript, which does not have focus -- the
one case GATE-13 says the app must speak. Supported transcription setup
questions are offered the setup window locally, before anything is sent.

Nothing here edits the document without a button press, and that edit goes
through the ordinary undo stack like every other AI edit.

**Talking to it** (dict.md 3.2): Ctrl+F11 in the message box dictates there,
with dictation's **Talking to AI** profile -- its own pause, fillers and
punctuation -- and by default the message is sent at the pause, the reply is
read aloud as always, and the microphone is muted while it is read, so the
reply is not heard as the next message. Dictation Settings can make it wait
for Enter instead.

**Saved conversations** (2026-10-15): every exchange is saved on this computer
the way QUILL's Ask Quill has always saved its own -- a writing session in the
app's ``ai-sessions`` folder, through the one recorder both use
(:func:`quill.core.ai.sessions.record_exchange`). **Saved Conversations** lists
them (:mod:`quill.ui.hosted_ai_saved_chats`) and opens one here to carry on.

**Reading back and exporting** (2026-10-17, todo item 44): Alt+1 reads the
newest message aloud and Alt+0 the tenth newest, without moving focus;
**Messages...** lists every message and opens one with its headings and
tables intact, coming back to the same row; **Export Conversation...** writes
the whole conversation to a Word or text file. All three are the shared
:mod:`quill.ui.ai_conversation_tools`, the same as Ask Quill's. A reply that
arrives while the transcript is being read leaves the reading position where
it was.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import wx

from quill.core.ai.conversation_model import SessionState
from quill.core.ai.hosted_chat import Conversation, reads_as_declined
from quill.ui.ai_conversation_tools import (
    RecentMessageReader,
    bind_recent_message_keys,
    export_conversation_to_file,
    show_message_list,
)
from quill.ui.ai_prompt_box import add_send_key_toggle, make_prompt_box, remember_host
from quill.ui.hosted_ai_chat_more import ChatMoreMixin
from quill.ui.hosted_ai_chat_replies import ChatRepliesMixin
from quill.ui.hosted_ai_choose_commands import choose_first
from quill.ui.hosted_ai_dialogs import _PAD, _read_only, focus_on, show_problem
from quill.ui.native_agent_views import hosted_chat_views
from quill.ui.outcome_announce import CLIPBOARD_FAILED, write_clipboard_text
from quill.ui.read_only_text import size_window_for_reading
from quill.ui.update_apply import hold_chat_while_open

__all__ = ["AiChatFrame", "follow_up_seed", "open_for"]


class AiChatFrame(ChatMoreMixin, ChatRepliesMixin, wx.Frame):
    """A conversation with AI help."""

    def __init__(
        self,
        parent: wx.Window,
        service: Any,
        *,
        announce: Callable[[str], None],
        on_insert: Callable[[str], None] | None = None,
        conversation: Conversation | None = None,
        first_message: str = "",
        store: Path | None = None,
        context: Callable[[], list[str]] | None = None,
        tools: Any = None,
    ) -> None:
        super().__init__(parent, title="AI Conversation")
        self._tools = tools  # what the editor lends: Read in QUILL (hosted_ai_chat_more)
        #: Ask's facts, read fresh for every turn (codex.md 10C.3), or None.
        self._context = context
        #: Told each reply as it is read aloud: dictation mutes its microphone.
        self.on_reply: Callable[[str], None] | None = None
        self._service = service
        self._announce = announce
        self._on_insert = on_insert
        self._conversation = conversation or Conversation()
        self._told_set_aside = False
        self._busy = False
        #: Where exchanges are saved (an ``ai-sessions`` folder), or None.
        self._store = store
        #: The saved session this conversation is being written to.
        self._session: Any = None
        #: The row Messages... was left on, so it opens there again.
        self._list_position: int | None = None

        panel = wx.Panel(self)
        sizer = wx.BoxSizer(wx.VERTICAL)
        panel.SetSizer(sizer)

        self._about = _read_only(
            panel,
            sizer,
            "About this conversation",
            self._about_text(),
            "What is sent with each message, and what it uses.",
            grow=False,
        )

        self._transcript = _read_only(
            panel,
            sizer,
            "Conversation",
            self._conversation.transcript(),
            "Everything said so far, newest at the end. Read-only. A short reply is read "
            "aloud as it arrives; a long one by its first sentence and its length.",
            lines=10,
        )

        self._add_before_message(panel, sizer)  # an app's quick list (hosted_ai_app_ask)
        self._views = hosted_chat_views(
            self, panel, sizer, ask=context is not None or type(self).__name__ == "AppAskFrame"
        )
        label = wx.StaticText(panel, label="Your &message")
        self._message = make_prompt_box(  # Enter, Shift+Enter, code blocks (#2549)
            panel,
            name="Your message",
            purpose="Type what you want to say. The reply is added to the conversation above",
            send=lambda: self._send(),
            announce=announce,
        )
        sizer.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        sizer.Add(self._message, 0, wx.EXPAND | wx.ALL, _PAD)
        add_send_key_toggle(panel, sizer, border=_PAD)

        self._send_button = wx.Button(panel, label="&Send")
        self._send_button.SetHelpText(
            "Sends your message, with as much of the conversation so far as fits."
        )
        self._send_button.Bind(wx.EVT_BUTTON, lambda _e: self._send())

        fresh = wx.Button(panel, label="&New Conversation")
        fresh.SetHelpText("Forgets this conversation and starts again. Nothing is sent.")
        fresh.Bind(wx.EVT_BUTTON, lambda _e: self._start_over())

        copy = wx.Button(panel, label="Copy &Last Reply")
        copy.SetHelpText("Puts the most recent reply on the clipboard.")
        copy.Bind(wx.EVT_BUTTON, lambda _e: self._copy_last())

        messages = wx.Button(panel, label="Messa&ges...")
        messages.SetHelpText(
            "Lists every message in this conversation. Enter opens one with its "
            "headings and tables; closing it comes back to the same row. Alt+1 reads "
            "the newest message aloud without leaving the message box, Alt+2 the one "
            "before, up to Alt+0 for the tenth newest."
        )
        messages.Bind(wx.EVT_BUTTON, lambda _e: self._list_messages())
        export = wx.Button(panel, label="E&xport Conversation...")
        export.SetHelpText(
            "Saves the whole conversation, every message with who said it, to a Word "
            "or text file you choose. Your document is not changed."
        )
        export.Bind(wx.EVT_BUTTON, lambda _e: self._export())
        extra = [self._send_button, fresh, copy, messages, export]
        if store is not None:
            saved = wx.Button(panel, label="Saved Con&versations...")
            saved.SetHelpText(
                "Lists the conversations saved on this computer, newest first, so you "
                "can open one and carry on, or delete one."
            )
            saved.Bind(wx.EVT_BUTTON, lambda _e: self._open_saved())
            extra.append(saved)
        if on_insert is not None:
            insert = wx.Button(panel, label="&Insert Last Reply Below")
            insert.SetHelpText(
                "Puts the most recent reply into your document underneath the "
                "current paragraph. Control Z takes it back."
            )
            insert.Bind(wx.EVT_BUTTON, lambda _e: self._insert_last())
            extra.append(insert)
        self._button_rows(panel, sizer, extra)

        self._status = _read_only(
            panel,
            sizer,
            "Status",
            "Ready.",
            "What happened to the last message: working, used, or what went wrong.",
            grow=False,
        )

        self.recent = RecentMessageReader(self._pairs, self._announce)
        self._watch_close()  # after the Close row: this handler runs first and skips
        bind_recent_message_keys(self, self.recent)
        size_window_for_reading(self)
        focus_on(self, self._message)
        hold_chat_while_open(self, busy=lambda: self._busy, draft=self._message)  # #2560
        if first_message.strip():
            self._message.SetValue(first_message)
            # Sent once the window is on screen, so the reader has arrived in
            # it before the reply is read out.
            wx.CallAfter(self._send)

    def _add_before_message(self, panel: wx.Panel, sizer: wx.BoxSizer) -> None:
        """Controls above the message box; an app's Ask adds its quick list."""

    # -- what the window says ---------------------------------------------- #

    def _direct(self) -> bool:
        """Whether this conversation skips QUILL's service: an own key, or a ChatGPT plan."""
        direct = getattr(self._service, "direct", None)
        if direct is None:  # a service that predates the ChatGPT route
            return bool(getattr(self._service, "own_key_active", False))
        return bool(direct)

    def _about_text(self) -> str:
        if self._context is not None:
            return self._asking_line() + " " + self._plain_about_text()
        return self._plain_about_text()

    def _asking_line(self) -> str:
        """The first line of Ask: which connection is being asked (10C.2)."""
        from quill.core.ai.connection_words import asking_sentence

        return asking_sentence(str(getattr(self._service, "connection_in_use", "") or ""))

    def _plain_about_text(self) -> str:
        if self._context is not None:
            excerpts = (
                " With each message go the selection, else the paragraph or section the "
                "cursor is in, the document's title and its headings, read fresh each time."
            )
        elif self._conversation.excerpts:
            excerpts = (
                " Excerpts from your document go with every message, as they did with "
                "your question."
            )
        else:
            excerpts = " Nothing from your document is sent."
        excerpts += (
            " Alt+1 reads the newest message aloud, Alt+2 the one before it, up to "
            "Alt+0; Messages lists them all."
        )
        if self._store is not None:
            excerpts += (
                " The conversation is saved on this computer as it goes; Saved "
                "Conversations opens it again."
            )
        note = getattr(self._service, "conversation_note", None)
        if callable(note):
            return str(note()) + excerpts
        if self._direct():
            return (
                "This conversation uses your own API key: no limits, billed to "
                "your own account. The whole conversation goes with each message, "
                "so a long one costs more per reply." + excerpts
            )
        return (
            "Each message uses one of your free requests. The conversation so far "
            "goes with it as far as the free size limit allows, so a long "
            "conversation gradually forgets its beginning; this window says when "
            "that starts." + excerpts
        )

    # -- sending ------------------------------------------------------------ #

    def _send(self, *, local_commands: bool = True) -> None:
        if not self:
            return
        raw = self._message.GetValue()
        views = getattr(self, "_views", None)
        if local_commands and views is not None and views.handle_terminal_command(raw):
            return
        if self._busy:
            return
        message = raw.strip()
        if not message:
            self._status.SetValue("Type a message first.")
            self._announce("Type a message first.")
            return
        from quill.ui.cloud_transcription_setup import offer_setup_in_ask

        if offer_setup_in_ask(self, message):
            return
        reason = self._service.unavailable_reason("chat")
        if reason:
            show_problem(self, self._status, reason, self._announce)
            return
        limit = self._ceiling()
        if not self._conversation.fits(message, limit):
            show_problem(
                self,
                self._status,
                "That message is more than the free limit accepts on its own. "
                "Shorten it, or send it in parts. Nothing was sent and nothing was used.",
                self._announce,
            )
            return
        if self._context is not None:
            try:
                self._conversation.excerpts = list(self._context())
            except Exception:  # noqa: BLE001 - a closed document sends no facts
                self._conversation.excerpts = []
        history = self._conversation.history_for(message, limit)
        self._busy = True
        self._conversation.model.set_state(SessionState.WORKING)
        self._send_button.Disable()
        self._status.SetValue("Working...")
        self._announce("Working.")
        asked = self._asked()  # a reply only ever joins the conversation it answers
        self._service.converse(
            message,
            list(self._conversation.excerpts),
            history,
            on_done=lambda text, quota, dropped: self._reply(message, text, quota, dropped, asked),
            on_error=lambda problem: self._failed(problem, asked, message),
            requires=("text",),
        )

    def _ceiling(self) -> int:
        if self._direct():
            from quill.core.ai.own_key import CONTEXT_WARNING_TOKENS

            return CONTEXT_WARNING_TOKENS
        return int(self._service.limits.max_input_tokens)

    def _reply(self, message: str, text: str, quota: Any, dropped: int, asked: Any = None) -> None:
        from quill.core.ai.spoken_answer import spoken_delivery

        asked = asked or self._asked()
        if self._gone() or not self._is_current(asked):
            # Closed, or the conversation replaced, while the reply was on its
            # way: it goes with the conversation it answers (hosted_ai_chat_replies).
            self._late_reply(asked, message, text, closed=self._gone())
            return
        if reads_as_declined(text):  # a refusal is its own row, never an answer (#2612)
            self._declined(message, text)
            return
        self._busy = False
        self._conversation.add("user", message)
        self._conversation.add("assistant", text)
        self._conversation.model.set_state(SessionState.DONE)
        self._save_exchange(message, text)
        self._conversation.set_aside += max(0, int(dropped or 0))
        self._take_sent(message)
        self._send_button.Enable()
        used = "Ready."
        if quota is not None:
            used = (
                f"Used 1 request. {quota.monthly_cap} left this month, "
                f"{quota.daily_cap} left today."
            )
        self._status.SetValue(used)
        # The transcript keeps the reply as it came; the listener hears words,
        # not Markdown, and only the start of a long reply (spoken_answer.py).
        spoken = spoken_delivery(text)
        if self._conversation.set_aside and not self._told_set_aside:
            self._told_set_aside = True
            spoken += " " + self._set_aside_sentence()
        # The transcript does not have focus, so the reader will not read the
        # reply on its own: this is the one thing here the app must say.
        if self.on_reply is not None:
            self.on_reply(spoken)
        self._announce(spoken)

    def _append_classic(self, line: str) -> None:
        if self._gone():
            return
        selection = self._transcript.GetSelection()
        end = self._transcript.GetLastPosition()
        reading = wx.Window.FindFocus() is self._transcript
        prefix = "\n\n" if end else ""
        self._transcript.AppendText(prefix + line)
        if reading or selection != (end, end):
            self._transcript.SetSelection(*selection)
        else:
            self._transcript.SetInsertionPointEnd()

    def _pairs(self) -> list[tuple[str, str]]:
        """The conversation as ``(speaker, text)``, as the transcript names them."""
        return [(turn.speaker, turn.text) for turn in self._conversation.turns]

    def _list_messages(self) -> None:
        self._list_position = show_message_list(
            self, self._pairs(), self._announce, start=self._list_position
        )

    def _export(self) -> None:
        export_conversation_to_file(self, self._pairs(), self._announce)

    @property
    def message_box(self) -> wx.TextCtrl:
        """Where a message is written -- and dictated (Ctrl+F11)."""
        return self._message

    def send_dictated(self) -> None:
        """Dictation wrote a phrase and paused: send it (Talking to AI)."""
        if self._message.GetValue().strip():
            self._send(local_commands=False)

    def _set_aside_sentence(self) -> str:
        if self._direct():
            return (
                "This conversation is now longer than the model can read at once, "
                "so its beginning is no longer sent."
            )
        return (
            "The beginning of this conversation is no longer sent, to stay within "
            "the free limit. New Conversation starts fresh."
        )

    # -- the other buttons -------------------------------------------------- #

    def _open_saved(self) -> None:
        """Saved Conversations: choose one, and carry on with it here."""
        if self._store is None or self._busy:
            return
        from quill.ui.hosted_ai_saved_chats import choose_saved_conversation

        session = choose_saved_conversation(self, self._store, self._announce)
        if session is not None:
            self.load_session(session)

    def load_session(self, session: Any) -> None:
        """Show a saved conversation here; new messages are added to it.

        Only the branch it was last on, which is the conversation as it was
        last read. Said aloud, because the transcript changing is not where
        focus is.
        """
        from quill.core.ai.sessions import current_path

        self._leave_pending_behind()
        conversation = Conversation()
        for turn in current_path(session):
            if turn.role in ("user", "assistant") and turn.text.strip():
                refused = turn.role == "assistant" and reads_as_declined(turn.text)
                conversation.add(turn.role, turn.text, declined=refused)
        self._conversation = conversation
        self._views.reset_model(conversation.model)
        self._session = session
        self._list_position = None
        self._told_set_aside = False
        self._transcript.SetValue(conversation.transcript())
        self._transcript.SetInsertionPointEnd()
        self._about.SetValue(self._about_text())
        self._status.SetValue("Ready.")
        self._message.SetFocus()
        count = len(conversation.turns)
        self._announce(
            f"Opened {session.title}, {count} message{'' if count == 1 else 's'}. "
            "Your next message carries it on."
        )

    def _start_over(self) -> None:
        self._leave_pending_behind()
        self._conversation = Conversation()
        self._views.reset_model(self._conversation.model)
        self._session = None
        self._list_position = None
        self._told_set_aside = False
        self._transcript.SetValue("")
        self._about.SetValue(self._about_text())
        self._status.SetValue("Ready.")
        self._message.SetFocus()
        self._announce("New conversation.")

    def _copy_last(self) -> None:
        answer = self._conversation.last_answer()
        if not answer:
            self._announce("There is no reply yet.")
            return
        if write_clipboard_text(wx, answer):
            self._announce("Copied.")
        else:
            self._announce(CLIPBOARD_FAILED)

    def _insert_last(self) -> None:
        answer = self._conversation.last_answer()
        if not answer:
            self._announce("There is no reply yet.")
            return
        if self._on_insert is not None:
            self._on_insert(answer)
            self._announce("Inserted. Press Control Z to undo.")


# --------------------------------------------------------------------------- #
# Opening one -- the editors' half, kept here so HostedAiMixin stays one line
# --------------------------------------------------------------------------- #


def open_for(
    host: Any,
    *,
    first_message: str = "",
    seed: Conversation | None = None,
    context: Callable[[], list[str]] | None = None,
    shown: Callable[[AiChatFrame], None] | None = None,
) -> None:
    """Open the AI Conversation window from either editor's HostedAiMixin.

    Reached from the pad's **Have a conversation** row, **Follow Up** in a
    result window, **Ask** on Ctrl+6 (*context* is the editor's facts for each
    turn) and the AI menu's Find (*shown* runs once the window is up). Readiness
    is the pad's: Choose Your AI when not connected, then the agreement.
    """
    if choose_first(host) or not host._ai_ready():
        return
    remember_host(host)  # the send key is kept in this editor's settings (#2549)
    service = host._ai_service()
    if not _direct_service(service) and not service.signed_in:
        host._announce(
            "This computer is not connected to QUILL's free AI. "
            "Choose Connect or Sign Out in the AI menu to connect it."
        )
        (getattr(host, "_ai_open_connect", None) or host.cmd_ai_sign_in)()
        return
    service.refresh_limits()
    frame = AiChatFrame(
        host._ai_parent(),
        service,
        announce=host._announce,
        on_insert=host._insert_below,
        conversation=seed,
        first_message=first_message,
        store=_conversation_store(host),
        context=context,
        tools=host._ai_chat_tools() if hasattr(host, "_ai_chat_tools") else None,
    )
    _talk_to_it(frame, host)

    def show() -> None:
        host._show_ai_window(frame)
        if shown is not None:  # Find in Saved Conversations, from the AI menu (#2535)
            shown(frame)

    host._after_agreement(show)


def _conversation_store(host: Any) -> Path | None:
    """The editor's ``ai-sessions`` folder: QUILL's is the one Ask Quill writes."""
    from quill.core.ai.sessions import SESSIONS_FOLDER

    data_dir = getattr(host._ai_host(), "data_dir", None)
    return Path(data_dir) / SESSIONS_FOLDER if data_dir else None


def _talk_to_it(frame: AiChatFrame, host: Any) -> None:
    """Dictation in the message box, on the Talking to AI profile (dict.md 3.2)."""
    frame._setup_recordings = getattr(host, "cmd_cloud_transcription_setup", None)
    if not callable(getattr(host, "cmd_dictation_into", None)):
        return
    from quill.ui.windows_dictation_tools import bind_field_dictation

    box = frame.message_box
    box._quill_dictation_profile = "ai"  # type: ignore[attr-defined]
    box._quill_dictation_after_phrase = frame.send_dictated  # type: ignore[attr-defined]
    bind_field_dictation(frame, [box], host)
    mute = getattr(host, "_dictation_mute_for_reply", None)
    if callable(mute):
        frame.on_reply = lambda text: mute(text, box)


def _direct_service(service: Any) -> bool:
    """Whether *service* skips QUILL's service, read either way it can say so."""
    direct = getattr(service, "direct", None)
    if direct is None:
        return bool(getattr(service, "own_key_active", False))
    return bool(direct)


def follow_up_seed(request: tuple[str, str, list[str] | None], answer: str) -> Conversation:
    """A conversation that starts where an answer left off.

    The first turn says what was asked in words the model reads as a request
    ("Summarize this: ..."), the second is the answer. A question about the
    document keeps its excerpts attached, so the follow-ups can keep asking
    about the same passages.
    """
    from quill.core.ai.writing_tools import label_for

    feature, prompt, chunks = request
    conversation = Conversation()
    if feature == "document_qna":
        conversation.excerpts = list(chunks or [])
        asked = prompt
    elif feature == "ask":
        asked = prompt
    else:
        asked = f"{label_for(feature)} this:\n\n{prompt}"
    conversation.add("user", asked)
    conversation.add("assistant", answer)
    return conversation
