"""The Workbench frame routes marks only from the issue pane."""

from types import SimpleNamespace
from unittest.mock import Mock

from quill.core.github.issue_tree import IssueNode
from quill.core.github.issue_tree_marks import Marks
from quill.ui.github_workbench_marks import selection_words, tree_key


def test_space_siblings_all_and_escape_leave_the_filter_and_focus_alone():
    root = IssueNode(1, "Root", "open", "one", False, node_id="r")
    child = IssueNode(2, "Row", "open", "two", False, node_id="c", depth=1, ancestors=("r",))
    wx = SimpleNamespace(WXK_SPACE=32, WXK_ESCAPE=27, WXK_DOWN=317, WXK_UP=315)
    frame = SimpleNamespace(
        rows=[root, child], _say=Mock(), _wx=wx, list=object(), selected_row=lambda: child
    )
    state = SimpleNamespace(
        frame=frame, marks=Marks(), current=lambda: True, model=True, paint=Mock()
    )

    def key(n, ctrl=False, focus=frame.list):
        event = SimpleNamespace(
            GetKeyCode=lambda: n,
            ControlDown=lambda: ctrl,
            ShiftDown=lambda: False,
            AltDown=lambda: False,
        )
        return tree_key(state, event, focus)

    assert not key(32, focus=object())
    assert key(32)
    assert state.marks.ids == {"c"}
    assert key(ord("A"), True)
    assert key(ord("A"), True)
    assert selection_words(state) == "2 of 2 marked: 1 at level 1, 1 at level 2."
    assert key(27)
    frame._say.assert_called_with("Marks cleared.")
    assert not key(27)


def test_marked_close_cancel_and_account_failure_preserve_confirmed_results():
    from quill.core.github.permissions import AccessLevel
    from quill.ui.github_workbench_marks import marked_close

    rows = [
        IssueNode(
            n,
            str(n),
            "open",
            str(n),
            False,
            node_id=str(n),
            database_id=n,
            repo="o/r",
            permission="triage",
            can_close=True,
        )
        for n in range(1, 4)
    ]
    provider = SimpleNamespace(
        access_level=lambda: AccessLevel.FULL,
        refused=lambda _: False,
        _confirm=Mock(return_value=False),
        items=Mock(),
        plan_reader=Mock(),
    )
    frame = SimpleNamespace(
        rows=rows,
        selected_row=lambda: rows[0],
        _say=Mock(),
        details=Mock(),
        _run_background=lambda name, work, done, failed: done(work()),
    )
    state = SimpleNamespace(
        frame=frame,
        marks=Marks({"1", "2", "3"}),
        current=lambda: True,
        model=SimpleNamespace(roots=rows.copy(), pages={}),
        paint=Mock(),
        provider=provider,
        token="fixture",
    )
    assert marked_close(state)
    provider.items.update_items.assert_not_called()
    provider._confirm.return_value = True
    provider.items.update_items.side_effect = [[], RuntimeError("unknown")]
    from dataclasses import replace

    provider.plan_reader.side_effect = [[rows[0]], [replace(rows[0], state="closed")], [rows[1]]]
    assert marked_close(state)
    assert provider.items.update_items.call_count == 2
    assert state.model.roots[0].state == "closed"
    assert state.marks.ids == {"2", "3"}
    assert state.model.roots[1:] == rows[1:]
    assert "1 of 3" in frame._say.call_args.args[0]
    assert "untouched" in frame.details.ChangeValue.call_args.args[0].lower()
    assert marked_close(state)
    assert provider.items.update_items.call_count == 2
    assert "refresh" in frame._say.call_args.args[0].lower()


def test_delete_never_turns_focus_into_a_marked_change():
    row = IssueNode(2, "Focused", "open", "two", False, node_id="2")
    frame = SimpleNamespace(
        list=object(),
        _wx=SimpleNamespace(WXK_ESCAPE=27, WXK_DELETE=127, WXK_SPACE=32),
        selected_row=lambda: row,
        _say=Mock(),
        run=Mock(),
    )
    state = SimpleNamespace(frame=frame, current=lambda: True, model=True, marks=Marks({"1"}))
    event = SimpleNamespace(
        GetKeyCode=lambda: 127,
        AltDown=lambda: False,
        ControlDown=lambda: False,
        ShiftDown=lambda: False,
        HasAnyModifiers=lambda: False,
    )
    assert not tree_key(state, event, object())
    assert tree_key(state, event, frame.list)
    frame.run.assert_not_called()
    assert state.marks.ids == {"1"}
    assert "Escape" in frame._say.call_args.args[0]
    state.marks.clear()
    assert not tree_key(state, event, frame.list)
