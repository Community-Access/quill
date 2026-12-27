"""Keep native fork actions in short rows, preserving keyboard traversal order."""

from types import SimpleNamespace

from quill.ui import agent_fork_draft_frame, hosted_ai_dialogs


def test_fork_action_rows_preserve_controls_and_split_long_inherited_row(monkeypatch):
    """The actual window method, using a recording sizer without a display."""
    first = [object() for _ in range(5)]
    extra = [object() for _ in range(3)]
    rows = []
    allocations = {}

    class Row:
        def __init__(self, _orientation):
            self.buttons = []

        def AddStretchSpacer(self, _proportion):
            pass

        def Add(self, button, proportion, flags, *_args):
            self.buttons.append(button)
            allocations[button] = (proportion, flags)

    class Sizer:
        def Add(self, row, *_args):
            rows.append(tuple(row.buttons))

    monkeypatch.setattr(agent_fork_draft_frame.wx, "BoxSizer", Row)
    close = object()
    monkeypatch.setattr(
        hosted_ai_dialogs, "_close_row", lambda _frame, _sizer, button: rows.append((button, close))
    )
    window = SimpleNamespace(_lineage=object(), _more_buttons=lambda _panel: extra)
    agent_fork_draft_frame.ForkDraftFrame._button_rows(window, object(), Sizer(), first)
    assert rows == [
        tuple(first[:3]),
        tuple(first[3:]),
        (extra[0],),
        (extra[1],),
        (extra[-1], close),
    ]
    assert allocations[extra[0]] == (1, agent_fork_draft_frame.wx.EXPAND)
    assert allocations[extra[1]] == (1, agent_fork_draft_frame.wx.EXPAND)
    assert [button for row in rows for button in row] == [*first, *extra, close]
