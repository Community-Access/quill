"""Find in Saved Conversations from the AI menu (#2535), through QUILL Lite.

The command is the shared mixin's
(``quill/ui/hosted_ai_conversation_tools.py``), so this is QUILL Lite shown to
have what QUILL has from the same code. The find window itself is tested in
``tests/unit/ui/test_ai_find_conversations.py``; here it is replaced where the
command looks it up, and the handler is **called** in a lambda so the coverage
scan can see it (``quill.tools.lite_command_coverage``).
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest


class _Chat:
    """Stands in for the AI Conversation window where ``open_for`` builds it."""

    last: Any = None
    answer_list = False

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        type(self).last = self
        self.kwargs = kwargs
        self.steps: list[str] = []
        self.placed: tuple[Any, int] | None = None
        self._transcript = object()
        self._answer_list = object()

    def _reading_control(self) -> Any:
        return self._answer_list if self.answer_list else self._transcript

    def Show(self) -> None:  # noqa: N802 - wx spelling
        self.steps.append("shown")

    def Raise(self) -> None:  # noqa: N802 - wx spelling
        pass

    def SetFocus(self) -> None:  # noqa: N802 - wx spelling
        pass

    def _place_at(self, session: Any, index: int) -> str:
        self.steps.append("placed")
        self.placed = (session, index)
        return f"Opened {session.title}, on message {index + 1} of 4."


class _Service:
    signed_in = True
    own_key_active = False
    direct = False

    def refresh_limits(self, on_done: Any = None) -> None:
        pass

    def unavailable_reason(self, _feature: str = "") -> str:
        return ""


@pytest.fixture
def chat(monkeypatch):
    import quill.ui.hosted_ai_chat as module
    from quill.ui.hosted_ai_commands import HostedAiMixin

    cls = type("AiChatFrame", (_Chat,), {"last": None})
    monkeypatch.setattr(module, "AiChatFrame", cls)
    monkeypatch.setattr(module, "_talk_to_it", lambda _frame, _host: None)
    monkeypatch.setattr(HostedAiMixin, "_ai_privacy_accepted", lambda _self: True)
    return cls


def _finds(monkeypatch, result: Any) -> list[tuple[Any, ...]]:
    """Replace the find window: it answers *result* and records how it was asked."""
    import quill.ui.hosted_ai_find_chats as module

    asked: list[tuple[Any, ...]] = []

    def find(parent: Any, directory: Any, announce: Any, cache: Any) -> Any:
        asked.append((parent, directory, cache))
        return result

    monkeypatch.setattr(module, "find_in_saved_conversations", find)
    return asked


@pytest.mark.parametrize("answer_list", [False, True])
def test_the_menu_command_opens_the_conversation_on_the_message_that_matched(
    lite_window, chat, monkeypatch, wx_call_after, answer_list
) -> None:
    import wx

    from quill.ui.hosted_ai_dialogs import take_focus
    from quill.ui.hosted_ai_find_chats import cache_for

    win = lite_window("My chapter.")
    chat.answer_list = answer_list
    monkeypatch.setattr(win, "_ai_service", lambda: _Service())
    session = SimpleNamespace(title="Plot notes")
    asked = _finds(monkeypatch, (session, 3))
    later: list[tuple[Any, tuple[Any, ...]]] = []
    wx_call_after(lambda fn, *args, **_kw: later.append((fn, args)))
    # This fake window deliberately tests the queued native event-loop path.
    # On a headless run it has no actual App; simulate only App presence.
    if wx.GetApp() is None:
        monkeypatch.setattr(wx, "GetApp", lambda: object())

    (lambda w: w.cmd_ai_find_conversations())(win)

    # The search is over QUILL Lite's own saved conversations, with the results
    # the conversation window's Find button keeps for the same folder.
    ((parent, directory, cache),) = asked
    assert parent is win._ai_parent()
    assert directory == win.app.data_dir / "ai-sessions"
    assert cache is cache_for(directory)
    # A modal window has just closed, so the conversation window waits a turn.
    frame = chat.last
    assert frame is not None and frame.steps == []
    assert win.announcements == []
    show, _args = later.pop(0)
    show()
    # Shown, then put on the match, with focus asked for on the transcript.
    assert frame.steps == ["shown", "placed"]
    assert frame.placed == (session, 3)
    assert frame._focus_target is (frame._answer_list if answer_list else frame._transcript)
    # Focus first, and only then the one thing the reader cannot know.
    assert [fn for fn, _a in later][0] is take_focus
    assert win.announcements == []
    for fn, args in later:
        if fn is not take_focus:
            fn(*args)
    assert win.announcements == ["Opened Plot notes, on message 4 of 4."]


def test_escape_in_the_find_window_opens_nothing_and_says_nothing(
    lite_window, chat, monkeypatch
) -> None:
    win = lite_window("My chapter.")
    monkeypatch.setattr(win, "_ai_service", lambda: _Service())
    _finds(monkeypatch, None)

    (lambda w: w.cmd_ai_find_conversations())(win)

    assert chat.last is None
    assert win.announcements == []
    assert win.control.GetValue() == "My chapter."


def test_with_ai_switched_off_it_says_so_and_no_window_opens(
    lite_window, chat, monkeypatch
) -> None:
    win = lite_window("My chapter.")
    monkeypatch.setattr(win, "_ai_service", lambda: _Service())
    monkeypatch.setattr(win.app, "feature_enabled", lambda _area: False)
    asked = _finds(monkeypatch, None)

    (lambda w: w.cmd_ai_find_conversations())(win)

    assert asked == [] and chat.last is None
    assert win.announcements[-1].startswith("AI help is switched off.")


def test_it_is_in_the_ai_menu_and_quill_has_it_on_the_leader() -> None:
    from quill.core.keymap import DEFAULT_KEYMAP
    from quill.core.lite.commands import COMMANDS
    from quill.core.lite.parity import COMMAND_EQUIVALENTS

    (row,) = [row for row in COMMANDS if row[3] == "cmd_ai_find_conversations"]
    assert row[0] == "&Tools|&AI" and row[1] == "&Find in Saved Conversations..."
    quill_id = COMMAND_EQUIVALENTS["cmd_ai_find_conversations"]
    assert quill_id == "tools.hosted_ai_find_conversations"
    # No plain chord is free in both editors: QUILL's leader, and the menu here.
    assert row[2] == "" and DEFAULT_KEYMAP[quill_id] == "Ctrl+Shift+Grave, J"
