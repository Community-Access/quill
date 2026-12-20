"""Only confirmed hierarchy changes have an inverse."""

from dataclasses import replace
from unittest.mock import Mock

import pytest

from quill.core.github.issue_relations import IssueRef
from quill.core.github.issue_tree_writes import Level, Move, apply_move, outline
from quill.core.github.items_errors import GitHubItemsError

CHILD = IssueRef(2, 2, "Two", "o/r")
ONE = IssueRef(1, 1, "One", "o/r")
THREE = IssueRef(3, 3, "Three", "o/r")
OLD = Level(ONE, (CHILD, THREE), ())
NEW = Level(IssueRef(4, 4, "Four", "o/r"), (), ())
PLAN = Move(CHILD, OLD, NEW, 0, 1)


def test_recheck_before_send_and_only_undo_confirmed_moves():
    api = Mock()
    live = Mock(return_value=replace(PLAN, source=replace(OLD, children=(THREE, CHILD))))
    with pytest.raises(GitHubItemsError, match="changed"):
        apply_move(PLAN, live, api, Mock())
    assert not api.mock_calls
    live.return_value = PLAN
    result = apply_move(PLAN, live, api, Mock())
    api.add_sub_issue.assert_called_once_with("o/r", 4, CHILD, move=True)
    assert result.inverse.source == replace(NEW, children=(CHILD,))
    assert result.inverse.target == replace(OLD, children=(THREE,))
    assert result.inverse.position == 0
    api.add_sub_issue.side_effect = GitHubItemsError("Unconfirmed")
    with pytest.raises(GitHubItemsError, match="Unconfirmed"):
        apply_move(PLAN, live, api, Mock())


@pytest.mark.parametrize(
    "plan",
    [
        replace(PLAN, target=replace(NEW, ancestors=(2,))),
        replace(PLAN, target=replace(NEW, ancestors=tuple(range(10, 18)))),
        replace(
            PLAN,
            target=replace(NEW, children=tuple(replace(ONE, id=n) for n in range(10, 110))),
            position=100,
        ),
        replace(PLAN, height=0),
        replace(PLAN, target=replace(NEW, parent=CHILD)),
        replace(PLAN, source=replace(OLD, children=())),
        replace(PLAN, target=replace(NEW, children=(CHILD,))),
    ],
)
def test_refuses_unsafe_places_before_a_write(plan):
    api = Mock()
    with pytest.raises(GitHubItemsError):
        apply_move(plan, lambda _: plan, api, Mock())
    assert not api.mock_calls


def test_unlink_return_to_original_position_and_partial_failure():
    api = Mock()
    move = replace(PLAN, target=None, position=0)
    outcome = apply_move(move, lambda p: p, api, Mock())
    api.remove_sub_issue.assert_called_once_with("o/r", 1, CHILD)
    assert outcome.inverse.source is None
    order = Mock(side_effect=GitHubItemsError("Refused"))
    partial = apply_move(outcome.inverse, lambda p: p, api, order)
    assert partial.partial
    assert partial.inverse.source.children == (THREE, CHILD)
    api.add_sub_issue.assert_called_once_with("o/r", 1, CHILD, move=False)


def test_sibling_order_and_outline():
    api = Mock()
    order = Mock()
    move = replace(PLAN, target=OLD, position=1)
    result = apply_move(move, lambda p: p, api, order)
    assert not api.mock_calls
    order.assert_called_once_with(OLD, 0, 1)
    assert result.inverse.source.children == (THREE, CHILD)
    assert result.inverse.position == 0
    assert (
        outline([(0, ONE), (1, replace(CHILD, state="closed", title="Two\nlines"))])
        == "- [ ] #1 One\n  - [x] #2 Two lines"
    )


def test_never_report_an_unconfirmed_reorder_as_done():
    from quill.core.github.issue_tree_writes import reorder_level

    client = Mock()
    client.move_sub_issue.return_value = [CHILD, THREE]
    with pytest.raises(GitHubItemsError, match="confirm"):
        reorder_level(client, OLD, 0, 1)
    client.move_sub_issue.return_value = [THREE, CHILD]
    reorder_level(client, OLD, 0, 1)


def test_dry_run_never_sends_a_hierarchy_change():
    from quill.core.github.dry_run import DRY_RUN, DryRunStop

    previous = DRY_RUN.on
    api = Mock()
    try:
        DRY_RUN.set(True)
        with pytest.raises(DryRunStop):
            apply_move(PLAN, lambda p: p, api, Mock())
        assert not api.mock_calls
    finally:
        DRY_RUN.set(previous)
