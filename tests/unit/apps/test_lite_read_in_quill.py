"""Read in QUILL Lite (#2530): QUILL Lite's half of the shared Read in QUILL.

The behaviour is the shared mixin's (quill/ui/hosted_ai_conversation_tools.py);
this checks it through QUILL Lite's window, so the small editor is shown to
have what the big one has, from the same code.
"""

from __future__ import annotations

from pathlib import Path


class _Window:
    _closing = False

    def __init__(self) -> None:
        self.raised = 0

    def __bool__(self) -> bool:
        return True

    def Raise(self) -> None:  # noqa: N802 - wx spelling
        self.raised += 1

    def SetFocus(self) -> None:  # noqa: N802 - wx spelling
        pass


def test_lite_opens_the_conversation_as_a_read_only_copy(lite_window) -> None:
    from quill.core.file_access import is_read_only
    from quill.ui.hosted_ai_conversation_tools import READING_OPENED

    win = lite_window("My chapter.")
    win.app.ai_agent_name = "QUILL Lite"
    tools = win._ai_chat_tools()
    assert tools.product == "QUILL Lite"

    assert tools.read_document(_Window(), "Plan", "# Plan\n\n## Message 1 of 1, You\n\nHi\n", 8)

    ((path,), _kwargs) = win.app.opened[-1]
    assert Path(path).parent == win.app.data_dir / "ai-reading"
    assert Path(path).read_text(encoding="utf-8").startswith("# Plan")
    assert is_read_only(path)
    assert win.announcements[-1] == READING_OPENED
    assert win.control.GetValue() == "My chapter."  # the document asked from is untouched


def test_escape_in_the_copy_goes_back_from_whichever_window_has_it(lite_window) -> None:
    """QUILL Lite may open the copy in another window: the way back is kept on
    the app, which every window shares."""
    asked_from = lite_window("My chapter.")
    conversation = _Window()
    asked_from._ai_read_as_document(conversation, "Plan", "# Plan\n", 0)
    ((path,), _kwargs) = asked_from.app.opened[-1]

    reading = lite_window("# Plan\n")
    reading.app = asked_from.app
    reading.path = Path(path)

    assert reading._ai_escape_to_conversation() is True
    assert conversation.raised >= 1
    assert asked_from._ai_escape_to_conversation() is False  # an ordinary document
