"""The AI Conversation window's second row: what else can be done with a conversation.

Mixed into :class:`quill.ui.hosted_ai_chat.AiChatFrame`, the one conversation
window QUILL and QUILL Lite share, so both editors get every button here in the
same change. Split from that module under GATE-11.

The first row is the conversation itself: Send, New Conversation, Copy Last
Reply, Messages, Export, Saved Conversations, Insert Last Reply Below. This row
is everything that takes the conversation somewhere else, with Close last:

* **Read in QUILL** (#2530) -- the whole conversation opened in the editor as a
  read-only document, a heading per message, the caret on the newest message.
  Heading navigation, Find, bookmarks, braille and read aloud all work there,
  because it is an ordinary document. Escape in that document comes back here.
* **Links and Files...** (#2533) -- every path and web link the replies named,
  with Open, Open Folder and Copy, each asked about and checked again at the
  moment of use (:mod:`quill.ui.hosted_ai_reply_links`). In every window,
  editor or not: without an editor Open still opens folders and web links.
* **Ask Aside...** (#2534) -- a question about this conversation that is
  answered in its own window and is not added to the conversation, its
  transcript or the saved conversation (:mod:`quill.ui.hosted_ai_aside`). The
  asides asked from this window are kept here, in memory, until it closes.
* **Find in Saved Conversations...** (#2535) -- search every saved
  conversation, every branch, and open one on the message that matched
  (:mod:`quill.ui.hosted_ai_find_chats`). Built only where conversations are
  saved.
* **Second Opinion...** (#2537) -- the last question and answer sent, after
  the person has read exactly what goes and picked where, to one other AI
  that is set up, for a review that is shown labelled and goes nowhere else
  (:mod:`quill.ui.hosted_ai_second_opinion`).

What the editor lends the window is one object, :class:`ChatTools`. A window
with no editor behind it (an app's Ask) is given none, and the buttons that
need one are not built -- never built and disabled, because a disabled button
is a row a listener has to hear on every pass and can do nothing about.

Every control has its F1 sentence at construction.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import wx

from quill.ui.agent_publication_scope import PUBLICATION_HELD, ConversationPublicationLease
from quill.ui.conversation_read_privacy import owner_protected
from quill.ui.hosted_ai_dialogs import _PAD, _close_row

__all__ = ["ChatMoreMixin", "ChatTools", "NOTHING_TO_READ"]

NOTHING_TO_READ = "There is nothing in this conversation to read yet."


@dataclass(slots=True)
class ChatTools:
    """What the editor lends the conversation window.

    *read_document* ``(window, title, markdown, caret)`` opens *markdown* in
    the editor as a read-only document with the caret at *caret*, and returns
    whether it did. *product* is the editor's name, for the button's label.
    *open_file* opens a path as a document, and *base_folder* answers which
    folder a relative path in a reply is read against (the open project, else
    the document's folder), or ``None`` (#2533).
    """

    product: str = "QUILL"
    read_document: Callable[[Any, str, str, int], bool] | None = None
    open_file: Callable[[Path], None] | None = None
    base_folder: Callable[[], Path | None] | None = None


class ChatMoreMixin:
    """The second button row, and what its buttons do."""

    _tools: ChatTools | None
    _announce: Callable[[str], None]
    _session: Any

    def _button_rows(self, panel: wx.Window, sizer: wx.Sizer, first: list[wx.Button]) -> None:
        """Lay out the conversation's buttons: *first* on one row, then this
        module's with Close last. With none of its own, one row as before."""
        more = self._more_buttons(panel)
        if not more:
            _close_row(self, sizer, *first)  # type: ignore[arg-type]
            return
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.AddStretchSpacer(1)  # never ALIGN_RIGHT: a narrow window clips it (A11Y-4)
        for index, button in enumerate(first):
            row.Add(button, 0, wx.RIGHT if index < len(first) - 1 else 0, _PAD)
        sizer.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        _close_row(self, sizer, *more)  # type: ignore[arg-type]

    def _more_buttons(self, panel: wx.Window) -> list[wx.Button]:
        buttons: list[wx.Button] = []
        tools = self._tools
        if tools is not None and tools.read_document is not None:
            read = wx.Button(panel, label=f"&Read in {tools.product}")
            read.SetHelpText(
                f"Opens this whole conversation in {tools.product} as a read-only document, "
                "with a heading for each message and the cursor on the newest one, so you "
                "can move by heading, use Find, set bookmarks and read it in braille. "
                "Escape in that document comes back to this window. Nothing is sent."
            )
            read.Bind(wx.EVT_BUTTON, lambda _e: self._read_in_editor())
            buttons.append(read)
        found = wx.Button(panel, label="Lin&ks and Files...")
        found.SetHelpText(
            "Lists every file path and web link the AI's replies named, so you can open "
            "one, open its folder, or copy it, without retyping it. Opening always asks "
            "first, and programs, scripts and shortcuts are never opened."
        )
        found.Bind(wx.EVT_BUTTON, lambda _e: self._links_and_files())
        buttons.append(found)
        aside = wx.Button(panel, label="Ask &Aside...")
        aside.SetHelpText(
            "Asks a side question about this conversation, such as what was the second "
            "option again, and shows the answer in its own window. Neither the question "
            "nor the answer is added to the conversation, and an aside cannot change "
            "anything."
        )
        aside.Bind(wx.EVT_BUTTON, lambda _e: self._ask_aside())
        buttons.append(aside)
        if getattr(self, "_store", None) is not None:
            find = wx.Button(panel, label="&Find in Saved Conversations...")
            find.SetHelpText(
                "Searches the text of every saved conversation for words you remember, "
                "and opens the one you choose on the message that matched. Nothing is "
                "sent: the conversations are on this computer."
            )
            find.Bind(wx.EVT_BUTTON, lambda _e: self._find_in_saved())
            buttons.append(find)
        opinion = wx.Button(panel, label="Second &Opinion...")
        opinion.SetHelpText(
            "Asks a different AI you have set up to review the last answer and say "
            "where it disagrees. You choose which AI and read exactly what will be sent "
            "before anything is sent. The review is shown labelled as that AI's words "
            "and is not added to the conversation."
        )
        opinion.Bind(wx.EVT_BUTTON, lambda _e: self._second_opinion())
        buttons.append(opinion)
        return buttons

    # -- Second Opinion (#2537) ------------------------------------------------ #

    def _second_opinion(self) -> None:
        from quill.ui.hosted_ai_second_opinion import ask_second_opinion

        ask_second_opinion(
            self,  # type: ignore[arg-type]
            self._service,  # type: ignore[attr-defined]
            self._conversation.turns,  # type: ignore[attr-defined]
            self._announce,
        )

    # -- Find in Saved Conversations (#2535) ---------------------------------- #

    def _find_in_saved(self) -> None:
        from quill.ui.hosted_ai_find_chats import cache_for, find_in_saved_conversations

        directory = getattr(self, "_store", None)
        if directory is None or getattr(self, "_busy", False):
            return
        found = find_in_saved_conversations(
            self,  # type: ignore[arg-type]
            directory,
            self._announce,
            cache_for(directory),
        )
        if found is not None:
            self._open_at(*found)

    def _open_at(self, session: Any, index: int) -> None:
        """Show *session* with the caret, and focus, on message *index*."""
        # Said before focus moves, so it does not cut off the reader reading the
        # line the caret is on, which is the message that matched.
        self._announce(self._place_at(session, index))
        self._reading_control().SetFocus()

    def _reading_control(self) -> Any:
        views = getattr(self, "_views", None)
        return views.reading_control if views is not None else self._transcript

    def _place_at(self, session: Any, index: int) -> str:
        """Load *session* with the caret on message *index*, saying nothing;
        returns the sentence that says where that is."""
        announce = self._announce
        # load_session says "Opened ..., N messages"; here one sentence names
        # the message instead, so the two are not both spoken.
        self._announce = lambda _text: None
        try:
            self.load_session(session)  # type: ignore[attr-defined]
        finally:
            self._announce = announce
        turns = self._conversation.turns  # type: ignore[attr-defined]
        transcript = self._transcript  # type: ignore[attr-defined]
        views = getattr(self, "_views", None)
        if views is None or not views.place_hosted_message(index):
            # Messages are a blank line apart; a message may itself run over lines.
            line = sum(turn.text.count("\n") + 2 for turn in turns[:index])
            position = transcript.XYToPosition(0, line)
            if position >= 0:
                transcript.SetInsertionPoint(position)
                transcript.ShowPosition(position)
        self._list_position = index  # type: ignore[attr-defined]
        return f"Opened {session.title}, on message {index + 1} of {len(turns)}."

    # -- Ask Aside (#2534) ---------------------------------------------------- #

    def stage_terminal_aside(self, question: str, review_current: Callable[[], bool]) -> None:
        """Stage the terminal spelling in the same native side-question dialog."""
        self._ask_aside(starter=question, review_current=review_current)

    def _ask_aside(
        self, *, starter: str = "", review_current: Callable[[], bool] | None = None
    ) -> None:
        from quill.core.ai.aside import AsideHistory
        from quill.ui.hosted_ai_aside import ask_aside

        history = getattr(self, "_asides", None)
        if history is None:
            history = self._asides = AsideHistory()
        ask_aside(
            self,  # type: ignore[arg-type]
            self._service,  # type: ignore[attr-defined]
            self._conversation,  # type: ignore[attr-defined]
            history,
            self._announce,
            ceiling=self._ceiling(),  # type: ignore[attr-defined]
            direct=self._direct(),  # type: ignore[attr-defined]
            **(
                {"starter": starter, "review_current": review_current}
                if review_current is not None
                else {}
            ),
        )

    # -- Read in QUILL (#2530) ---------------------------------------------- #

    def _reading_title(self) -> str:
        """What the reading copy is called: the saved conversation's title,
        else how the conversation began."""
        title = str(getattr(self._session, "title", "") or "").strip()
        if title:
            return title
        for _speaker, text in self._pairs():  # type: ignore[attr-defined]
            words = " ".join(text.split())
            if words:
                return words[:60].rstrip()
        return "AI conversation"

    def _read_in_editor(self) -> None:
        if owner_protected(self):
            self._announce("Exit Presenting before opening a conversation in the editor.")
            return
        from quill.core.ai.reading_copy import conversation_markdown, newest_reply_offset

        tools = self._tools
        if tools is None or tools.read_document is None:
            return
        read = tools.read_document
        lease = ConversationPublicationLease.capture(
            self,
            lambda: self._conversation.model,  # type: ignore[attr-defined]
        )
        if lease is None:
            self._announce(PUBLICATION_HELD)
            return
        try:
            pairs = self._pairs()  # type: ignore[attr-defined]
            if not pairs:
                self._announce(NOTHING_TO_READ)
                return
            title = self._reading_title()
            markdown = conversation_markdown(pairs, title)
            caret = newest_reply_offset(markdown)
            if not lease.valid or self._tools is not tools or tools.read_document is not read:
                self._announce(PUBLICATION_HELD)
                return
            if not read(self, title, markdown, caret):
                # Focus did not move, so nothing else says the press did nothing.
                self._announce("The conversation could not be opened for reading.")
        finally:
            lease.close()

    # -- Links and Files (#2533) --------------------------------------------- #

    def _links_and_files(self) -> None:
        from quill.core.ai.hosted_chat import TRANSCRIPT_SPEAKERS
        from quill.ui.hosted_ai_reply_links import LinkActions, show_reply_links

        tools = self._tools
        ai = TRANSCRIPT_SPEAKERS["assistant"]
        # Only what the AI wrote: a path the person typed is one they already have.
        replies = [text for speaker, text in self._pairs() if speaker == ai]  # type: ignore[attr-defined]
        base: Path | None = None
        if tools is not None and tools.base_folder is not None:
            try:
                base = tools.base_folder()
            except Exception:  # noqa: BLE001 - no folder means relative paths are not listed
                base = None
        actions = LinkActions(
            product=tools.product if tools is not None else "QUILL",
            open_document=tools.open_file if tools is not None else None,
        )
        show_reply_links(self, replies, actions, self._announce, base=base)  # type: ignore[arg-type]
