"""What the editor lends the AI Conversation window, shared by both editors.

Mixed into :class:`~quill.ui.hosted_ai_commands.HostedAiMixin`, so QUILL and
QUILL Lite have one implementation and neither adapter has any of it. The
window itself (:mod:`quill.ui.hosted_ai_chat`) knows nothing about documents;
it is handed a :class:`~quill.ui.hosted_ai_chat_more.ChatTools` built here.

**Links and Files** (#2533) is lent the editor's own way of opening a file
(``_ai_open_file``) and the folder relative paths are read against; the safety
rules are all in :mod:`quill.core.ai.reply_links`.

**Read in QUILL** (#2530). The conversation is written to the app's own data
folder as a read-only Markdown file (:mod:`quill.core.ai.reading_copy`) and
opened through the same door every other generated document uses
(``_ai_open_file``). Both editors open a file that cannot be written with their
Read-Only Guard on, so the copy cannot be typed in by accident. The caret is
put on the newest message, and **Escape in that document goes back to the
conversation window** while that window is still open: each editor's Escape
handling asks :meth:`AiConversationToolsMixin._ai_escape_to_conversation`
after its own uses of the key (leaving Extend Selection Mode, dropping an F8
marker), so nothing that already answered Escape changes.

Which window a copy came from is remembered on the host both editors share
(QUILL Lite's app, QUILL's adapter) rather than on the document window: in
QUILL Lite the copy can open in a different window from the one that asked.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

__all__ = ["READING_OPENED", "AiConversationToolsMixin"]

READING_OPENED = "Opened for reading, on the newest message. Escape goes back to the conversation."
NO_SAVED_CONVERSATIONS = "Saved conversations are not kept here, so there is nothing to search."


class AiConversationToolsMixin:
    """Read in QUILL and the way back. Expects the HostedAiMixin hooks."""

    def _ai_chat_tools(self) -> Any:
        """The editor's half of the conversation window's second row."""
        from quill.ui.hosted_ai_chat_more import ChatTools

        host = self._ai_host()  # type: ignore[attr-defined]
        return ChatTools(
            product=str(getattr(host, "ai_agent_name", "") or "QUILL"),
            read_document=self._ai_read_as_document,
            open_file=self._ai_open_file,  # type: ignore[attr-defined]
            base_folder=self._ai_links_base,
        )

    def _ai_links_base(self) -> Path | None:
        """The folder a relative path in a reply is read against (#2533): the
        open project's, else the folder of the document in front."""
        project = getattr(self, "_ai_project", None)
        root = getattr(project() if callable(project) else None, "root", None)
        if root:
            return Path(root)
        path = _document_path(self)
        return Path(path).parent if path else None

    def _ai_reading_folder(self) -> Path | None:
        from quill.core.ai.reading_copy import READING_FOLDER

        data_dir = getattr(self._ai_host(), "data_dir", None)  # type: ignore[attr-defined]
        return Path(data_dir) / READING_FOLDER if data_dir else None

    def _ai_reading_copies(self) -> dict[str, Any]:
        """Reading copies open now, by path: the conversation window each came from."""
        host = self._ai_host()  # type: ignore[attr-defined]
        copies = getattr(host, "_ai_reading_copies", None)
        if copies is None:
            copies = {}
            host._ai_reading_copies = copies
        return copies

    def _ai_read_as_document(self, window: Any, title: str, markdown: str, caret: int) -> bool:
        """Open *markdown* as a read-only document; ``True`` when it opened."""
        from quill.core.ai.reading_copy import write_reading_copy

        folder = self._ai_reading_folder()
        if folder is None:
            return False
        try:
            path = write_reading_copy(folder, title, markdown)
            self._ai_open_file(path)  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 - a copy that will not write or open is a refusal
            return False
        self._ai_reading_copies()[_key(path)] = window
        self._ai_place_reading_caret(path, caret)
        # Focus moved to the document, which the reader says; where the caret
        # was put and how to get back are things only the app knows (GATE-13).
        self._announce(READING_OPENED)  # type: ignore[attr-defined]
        return True

    def _ai_place_reading_caret(self, path: Path, caret: int) -> None:
        """Put the caret on the newest message, in whichever window has the copy."""
        target = self._ai_window_showing(path)
        if target is None:
            return
        try:
            control = target._ai_control()
            control.SetInsertionPoint(max(0, min(int(caret), control.GetLastPosition())))
            show = getattr(control, "ShowPosition", None)
            if callable(show):
                show(control.GetInsertionPoint())
        except Exception:  # noqa: BLE001 - the top of the copy is still the copy
            pass

    def _ai_window_showing(self, path: Path) -> Any:
        """The document window *path* is in front in: this one, or (QUILL Lite)
        whichever window the app opened it in."""
        if _key(_document_path(self)) == _key(path):
            return self
        finder = getattr(self._ai_host(), "_frame_for", None)  # type: ignore[attr-defined]
        if callable(finder):
            try:
                return finder(Path(path))
            except Exception:  # noqa: BLE001 - no window found is no caret move
                return None
        return None

    def _ai_escape_to_conversation(self) -> bool:
        """Escape in a reading copy: go back to the conversation it came from.

        ``False`` -- and Escape goes on to whatever else it does -- when this
        document is not a reading copy, or its conversation window has closed.
        """
        key = _key(_document_path(self))
        if not key:
            return False
        copies = self._ai_reading_copies()
        window = copies.get(key)
        if window is None:
            return False
        try:
            alive = bool(window) and not getattr(window, "_closing", False)
        except Exception:  # noqa: BLE001 - a dead window is a closed one
            alive = False
        if not alive:
            copies.pop(key, None)
            return False
        from quill.ui.hosted_ai_dialogs import take_focus

        window.Raise()
        take_focus(window)
        return True

    # -- Find in Saved Conversations, from the AI menu (#2535) -------------- #

    def cmd_ai_find_conversations(self) -> None:
        """Find in Saved Conversations: search them from the editor, and open
        the one chosen in the AI Conversation window, on the message that matched.

        The same window and the same kept results as the button in the AI
        Conversation window. The search reads this computer's own files and
        sends nothing. The AI is checked first because the match opens in the
        conversation window, which needs it.
        """
        from quill.ui.hosted_ai_chat import _conversation_store, open_for
        from quill.ui.hosted_ai_dialogs import focus_on
        from quill.ui.hosted_ai_find_chats import cache_for, find_in_saved_conversations

        if self._ai_choose_first() or not self._ai_ready():  # type: ignore[attr-defined]
            return
        directory = _conversation_store(self)
        if directory is None:
            self._announce(NO_SAVED_CONVERSATIONS)  # type: ignore[attr-defined]
            return
        found = find_in_saved_conversations(
            self._ai_parent(),  # type: ignore[attr-defined]
            directory,
            self._announce,  # type: ignore[attr-defined]
            cache_for(directory),
        )
        if found is None:
            return

        def on_shown(frame: Any) -> None:
            sentence = frame._place_at(*found)
            focus_on(frame, frame._reading_control())  # match in the active look, not the composer
            # After focus lands: the reader says the window and the line, and
            # only the app knows which conversation and which message it is.
            _after_focus(self._announce, sentence)  # type: ignore[attr-defined]

        # The find window is a modal dialog that closed in this turn of the
        # event loop, so the conversation window waits a turn for the same
        # reason it does after the agreement (HostedAiMixin._after_agreement).
        self._ai_agreement_just_asked = True
        open_for(self, shown=on_shown)


def _after_focus(call: Any, *args: Any) -> None:
    """Run *call* after the focus the window was just given has landed."""
    import wx

    if wx.GetApp() is not None:
        wx.CallAfter(call, *args)
    else:
        call(*args)


def _document_path(editor: Any) -> Any:
    """The path of the document in front: QUILL Lite's window has ``path``,
    QUILL's frame has ``document.path``."""
    path = getattr(editor, "path", None)
    if path is None:
        path = getattr(getattr(editor, "document", None), "path", None)
    return path


def _key(path: Any) -> str:
    if not path:
        return ""
    try:
        return str(Path(path).resolve()).casefold()
    except OSError:
        return str(path).casefold()
