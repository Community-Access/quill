"""Long answers in the AI Conversation window, and Read in QUILL (#2530).

The window is the one QUILL and QUILL Lite share, so what is said for a long
reply and what Read in QUILL hands the editor are tested once, here; the
editors' own halves (opening the copy, Escape coming back) are tested through
QUILL's adapter here and through QUILL Lite's window in
``tests/unit/apps/test_lite_read_in_quill.py``.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from quill.core.ai.gateway_client import GatewayLimits  # noqa: E402

LONG = "The migration ran cleanly. " + "word " * 100 + "\n\n```python\nprint(1)\n```"


@pytest.fixture(scope="module")
def wx_app():
    from quill.ui.app_context_help import ensure_help_provider

    app = shared_wx_app()
    ensure_help_provider()  # SetHelpText stores nothing without one
    yield app


class _Service:
    own_key_active = False

    def __init__(self, reply: str) -> None:
        self.limits = GatewayLimits(max_input_tokens=3000)
        self.reply = reply

    def unavailable_reason(self, _feature: str = "") -> str:
        return ""

    def converse(self, prompt, chunks, history, *, on_done, on_error, **_kw) -> None:  # noqa: ANN001
        on_done(self.reply, SimpleNamespace(monthly_cap=90, daily_cap=19), 0)


def _frame(said: list[str], reply: str = LONG, **kwargs: Any) -> Any:
    from quill.ui.hosted_ai_chat import AiChatFrame

    return AiChatFrame(None, _Service(reply), announce=said.append, **kwargs)


def _say(frame: Any, text: str) -> None:
    frame._message.SetValue(text)
    frame._send()


def _button(frame: Any, label: str) -> Any:
    for child in frame.GetChildren()[0].GetChildren():
        if isinstance(child, wx.Button) and child.GetLabel() == label:
            return child
    return None


def test_a_long_reply_is_announced_by_its_first_sentence_and_length(wx_app) -> None:
    said: list[str] = []
    frame = _frame(said)
    try:
        _say(frame, "Did it work?")
        assert said[-1] == "The migration ran cleanly. And 105 more words."
        # The whole reply is kept, exactly as it arrived, and was not read out.
        assert "print(1)" in frame._transcript.GetValue()
        assert all("word word word" not in line for line in said)
    finally:
        frame.Destroy()


def test_a_short_reply_is_still_read_aloud_whole(wx_app) -> None:
    said: list[str] = []
    frame = _frame(said, reply="Yes, **it did**.")
    try:
        _say(frame, "Did it work?")
        assert said[-1] == "Yes, it did."
    finally:
        frame.Destroy()


def test_alt_1_still_reads_the_whole_long_reply(wx_app) -> None:
    said: list[str] = []
    frame = _frame(said)
    try:
        _say(frame, "Did it work?")
        sentence = frame.recent.read(1)
        assert sentence.startswith("Newest, Message 2 of 2, AI: The migration ran cleanly. word")
        assert sentence.endswith("Code block, Python, 1 line.")
    finally:
        frame.Destroy()


def test_read_in_quill_hands_the_editor_a_heading_per_message(wx_app) -> None:
    from quill.ui.hosted_ai_chat_more import ChatTools

    said: list[str] = []
    opened: list[tuple[Any, str, str, int]] = []

    def read(window: Any, title: str, markdown: str, caret: int) -> bool:
        opened.append((window, title, markdown, caret))
        return True

    frame = _frame(said, tools=ChatTools(product="QUILL", read_document=read))
    try:
        button = _button(frame, "&Read in QUILL")
        assert button is not None and "Escape" in button.GetHelpText()
        _say(frame, "Did it work?")
        frame._read_in_editor()
        window, title, markdown, caret = opened[0]
        assert window is frame and title == "Did it work?"
        assert markdown.startswith("# Did it work?\n\n## Message 1 of 2, You\n\nDid it work?")
        assert markdown[caret:].startswith("## Message 2 of 2, AI\n\nThe migration ran cleanly.")
        assert "print(1)" in markdown  # the document has the code; only speech skips it
    finally:
        frame.Destroy()


def test_read_in_quill_with_nothing_said_yet_says_so_and_opens_nothing(wx_app) -> None:
    from quill.ui.hosted_ai_chat_more import NOTHING_TO_READ, ChatTools

    said: list[str] = []
    opened: list[Any] = []
    tools = ChatTools(read_document=lambda *a: opened.append(a) or True)
    frame = _frame(said, tools=tools)
    try:
        frame._read_in_editor()
        assert opened == [] and said == [NOTHING_TO_READ]
    finally:
        frame.Destroy()


def test_a_copy_that_will_not_open_is_said(wx_app) -> None:
    from quill.ui.hosted_ai_chat_more import ChatTools

    said: list[str] = []
    frame = _frame(said, tools=ChatTools(read_document=lambda *_a: False))
    try:
        _say(frame, "Hello")
        frame._read_in_editor()
        assert said[-1] == "The conversation could not be opened for reading."
    finally:
        frame.Destroy()


def test_a_window_with_no_editor_behind_it_has_no_read_button(wx_app) -> None:
    frame = _frame([])
    try:
        assert _button(frame, "&Read in QUILL") is None
        assert _button(frame, "Close") is not None
    finally:
        frame.Destroy()


def test_the_buttons_tab_in_the_order_they_are_shown(wx_app) -> None:
    """Send first, the second row after the first, Close last."""
    from quill.ui.hosted_ai_chat_more import ChatTools

    frame = _frame([], tools=ChatTools(read_document=lambda *_a: True))
    try:
        labels = [
            child.GetLabel()
            for child in frame.GetChildren()[0].GetChildren()
            if isinstance(child, wx.Button)
        ]
        assert labels[0] == "&Send" and labels[-1] == "Close"
        assert labels.index("&Read in QUILL") > labels.index("E&xport Conversation...")
    finally:
        frame.Destroy()


# -- the messages list -------------------------------------------------------- #


def test_hear_first_sentence_says_only_how_the_message_begins(wx_app) -> None:
    from quill.core.ai.chat_navigation import number_messages
    from quill.ui.ai_conversation_tools import MessageListDialog

    said: list[str] = []
    dialog = MessageListDialog(
        None, number_messages([("You", "Did it work?"), ("AI", LONG)]), announce=said.append
    )
    try:
        # Arrowing to a row reads the whole message: it is the row.
        assert dialog.list.GetString(1).endswith("Code block, Python, 1 line.")
        assert "first sentence" in dialog._first.GetHelpText()
        dialog.hear_first_sentence()
        assert said == ["Message 2 of 2, AI: The migration ran cleanly. And 105 more words."]
        assert dialog.position == 1
    finally:
        dialog.Destroy()


# -- QUILL's half: the shared mixin through QUILL's adapter ------------------ #


class _Window:
    """A conversation window, as far as the way back needs one."""

    def __init__(self) -> None:
        self.raised = 0
        self._closing = False

    def __bool__(self) -> bool:
        return True

    def Raise(self) -> None:  # noqa: N802 - wx spelling
        self.raised += 1

    def SetFocus(self) -> None:  # noqa: N802 - wx spelling
        pass


class _Editor:
    def __init__(self) -> None:
        self.text = ""
        self.caret = 0

    def GetLastPosition(self) -> int:  # noqa: N802 - wx spelling
        return len(self.text)

    def GetInsertionPoint(self) -> int:  # noqa: N802 - wx spelling
        return self.caret

    def SetInsertionPoint(self, where: int) -> None:  # noqa: N802 - wx spelling
        self.caret = where


def _quill(tmp_path: Path) -> Any:
    from quill.ui.main_frame_hosted_ai import HostedAiCommandsMixin

    class _Quill(HostedAiCommandsMixin):
        def __init__(self) -> None:
            self.frame = object()
            self.editor = _Editor()
            self.document = SimpleNamespace(path=None)
            self.said: list[str] = []
            self.opened: list[tuple[Path, bool]] = []
            self._quill_ai_host = SimpleNamespace(data_dir=tmp_path, ai_agent_name="QUILL")

        def _announce(self, message: str) -> None:
            self.said.append(message)

        def open_file(self, path: Path, record_recent: bool = True) -> None:
            self.opened.append((path, record_recent))
            self.document = SimpleNamespace(path=path)
            self.editor.text = path.read_text(encoding="utf-8")

    return _Quill()


def test_quill_opens_the_copy_read_only_with_the_caret_on_the_newest(tmp_path) -> None:
    import os

    from quill.core.ai.reading_copy import conversation_markdown, newest_reply_offset
    from quill.core.file_access import is_read_only
    from quill.ui.hosted_ai_conversation_tools import READING_OPENED

    quill = _quill(tmp_path)
    tools = quill._ai_chat_tools()
    assert tools.product == "QUILL"
    markdown = conversation_markdown([("You", "Hi"), ("AI", "Hello.")], "Hi")
    window = _Window()

    assert tools.read_document(window, "Hi", markdown, newest_reply_offset(markdown)) is True

    (path, record_recent) = quill.opened[0]
    assert path.parent == tmp_path / "ai-reading" and record_recent is False
    assert is_read_only(path) or not os.access(path, os.W_OK)
    assert quill.editor.text[quill.editor.caret :].startswith("## Message 2 of 2, AI")
    assert quill.said == [READING_OPENED]


def test_escape_in_the_copy_goes_back_to_its_conversation(tmp_path) -> None:
    quill = _quill(tmp_path)
    window = _Window()
    quill._ai_read_as_document(window, "Hi", "# Hi\n", 0)

    assert quill._ai_escape_to_conversation() is True
    assert window.raised >= 1


def test_escape_in_any_other_document_is_left_alone(tmp_path) -> None:
    quill = _quill(tmp_path)
    window = _Window()
    quill._ai_read_as_document(window, "Hi", "# Hi\n", 0)
    quill.document = SimpleNamespace(path=tmp_path / "chapter.md")

    assert quill._ai_escape_to_conversation() is False
    assert window.raised == 0


def test_escape_does_nothing_once_the_conversation_window_has_closed(tmp_path) -> None:
    quill = _quill(tmp_path)
    window = _Window()
    quill._ai_read_as_document(window, "Hi", "# Hi\n", 0)
    window._closing = True

    assert quill._ai_escape_to_conversation() is False
    assert quill._ai_reading_copies() == {}


def test_a_copy_that_cannot_be_written_opens_nothing(tmp_path) -> None:
    quill = _quill(tmp_path)
    quill._quill_ai_host.data_dir = None

    assert quill._ai_read_as_document(_Window(), "Hi", "# Hi\n", 0) is False
    assert quill.opened == [] and quill.said == []
