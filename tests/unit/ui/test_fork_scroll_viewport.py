"""Only forks opt in to the canonical scrollable viewport; keep hosted chat unchanged."""

from types import SimpleNamespace

from quill.ui import agent_fork_draft_frame, dpi, hosted_ai_chat, read_only_text


def test_ordinary_hosted_chat_still_creates_plain_panel_and_uses_original_sizing(monkeypatch):
    frame = object()
    panel = object()
    sized = []
    monkeypatch.setattr(
        hosted_ai_chat.wx, "Panel", lambda parent: panel if parent is frame else None
    )
    monkeypatch.setattr(hosted_ai_chat, "size_window_for_reading", sized.append)
    assert hosted_ai_chat.AiChatFrame._chat_panel(frame) is panel
    hosted_ai_chat.AiChatFrame._fit_chat_panel(frame, panel)
    assert sized == [frame]


def test_fork_fits_native_scrolling_frame_without_touching_reader_or_draft(monkeypatch):
    calls = []

    class Panel:
        def __init__(self, parent):
            calls.append(("create", parent))

        def InvalidateBestSize(self):
            calls.append("invalidate panel")

        def enable_scrolling(self):
            calls.append("enable scrolling")

    class Outer:
        def __init__(self, orientation):
            calls.append(("outer", orientation))

        def Add(self, panel, proportion, flags):
            calls.append(("add", panel, proportion, flags))

    frame = SimpleNamespace(
        SetSizer=lambda sizer: calls.append(("set", sizer)),
        InvalidateBestSize=lambda: calls.append("invalidate frame"),
        Layout=lambda: calls.append("layout frame"),
    )
    monkeypatch.setattr(agent_fork_draft_frame, "ProjectTaskPanel", Panel)
    monkeypatch.setattr(agent_fork_draft_frame.wx, "BoxSizer", Outer)
    monkeypatch.setattr(
        read_only_text, "size_window_for_reading", lambda window: calls.append(("size", window))
    )
    monkeypatch.setattr(dpi, "fit_to_work_area", lambda window: calls.append(("fit", window)))
    panel = agent_fork_draft_frame.ForkDraftFrame._chat_panel(frame)
    agent_fork_draft_frame.ForkDraftFrame._fit_chat_panel(frame, panel)
    assert calls[:3] == [
        ("create", frame),
        ("outer", agent_fork_draft_frame.wx.VERTICAL),
        ("add", panel, 1, agent_fork_draft_frame.wx.EXPAND),
    ]
    assert calls[3][0] == "set"
    assert calls[4:] == [
        "invalidate panel",
        "invalidate frame",
        ("size", frame),
        ("fit", frame),
        "layout frame",
        "enable scrolling",
    ]
