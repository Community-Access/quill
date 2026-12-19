"""The same cached issue yields the same decision from the menu and a key."""

from dataclasses import replace
from itertools import product

import pytest

from quill.core.github.context_menu import Confirm, Context, MoveSet, NodeKind, resolve
from quill.core.github.permissions import AccessLevel, ViewerContext
from quill.core.workbench.actions import ActionRow, ActionTable

OWNER = ViewerContext(repo_role="admin", viewer={"viewerCanClose": True, "viewerCanReopen": True})
CTX = Context(NodeKind.ISSUE, repo="owner/name", number=5, node_id="a", viewer=OWNER)


def decision(verb, **changes):
    return resolve(replace(CTX, **changes)).by_id("github.workbench." + verb)


def test_close_requires_choice_and_delete_never_targets_a_parent():
    assert decision("close_reopen", children_total=3, children_open=2).confirm == Confirm.ASK
    assert decision("delete_issue", children_total=1).reason
    assert decision("delete_issue").confirm == Confirm.TYPED
    assert not decision("delete_issue", marks=(CTX,)).enabled
    assert decision("transfer", children_total=1).reason
    assert decision("close_reopen", state="closed", parent_closed=True).label == "Reopen..."


def test_first_reason_and_no_unverified_role():
    assert "Safe Mode" in decision("add_sub_issue", safe_mode=True, depth=8).reason
    assert (
        "read only"
        in decision(
            "add_sub_issue", viewer=replace(OWNER, level=AccessLevel.READ_ONLY), depth=8
        ).reason
    )
    reader = ViewerContext(repo_role="read")
    assert "triage" in decision("add_sub_issue", viewer=reader).reason
    assert "Locked" in decision("comment", locked=True, viewer=reader).reason
    assert "9 levels" in decision("add_sub_issue", depth=8).reason
    assert "100" in decision("add_sub_issue", children_total=100).reason
    assert "inside" in decision("paste_sub_issue", cut=MoveSet(("b",)), ancestors=("b",)).reason
    assert "scope" in decision("projects", viewer=replace(OWNER, scopes=())).reason
    assert not decision("close_reopen", viewer=reader).enabled


def test_groups_count_once_and_properties_stays_last():
    rows = (
        ActionRow("open", "Open", default=True),
        *(ActionRow(str(i), str(i), group="Details") for i in range(12)),
        ActionRow("props", "Properties"),
    )
    table = ActionTable({"issue": rows}, properties_command="props")
    top, more = table.menu_for("issue")
    assert top == list(rows) and not more
    assert ActionRow("open", "Open").group == ""
    with pytest.raises(ValueError):
        ActionTable({"issue": rows[:-1]}, properties_command="props")


def test_facet_product():
    for role, level, signed, state, locked, count, depth, blockers, linked, cross, marks in product(
        ("read", "triage", "write", "admin"),
        AccessLevel,
        (False, True),
        ("open", "closed", "merged"),
        (False, True),
        (0, 1, 2, 100),
        (0, 1, 7, 8),
        (0, 1),
        (0, 1),
        (False, True),
        ((), (CTX,), (replace(CTX, kind=NodeKind.PULL_REQUEST),)),
    ):
        viewer = ViewerContext(repo_role=role, level=level, signed_in=signed)
        ctx = replace(
            CTX,
            viewer=viewer,
            state=state,
            locked=locked,
            children_total=count,
            depth=depth,
            open_blockers=blockers,
            linked_prs=linked,
            cross_repo=cross,
            marks=marks,
        )
        menu = resolve(ctx)
        assert menu.rows[0].action.default and menu.rows[0].verdict.enabled
        for entry in menu.rows:
            verdict = entry.verdict
            assert verdict.enabled != bool(verdict.reason)
            if entry.action.command_id.endswith(".delete_issue") and verdict.enabled:
                assert (
                    role == "admin"
                    and level == AccessLevel.FULL
                    and signed
                    and not count
                    and not marks
                )
                assert verdict.confirm == Confirm.TYPED
            if entry.action.command_id.endswith(".add_sub_issue") and verdict.enabled:
                assert (
                    count < 100
                    and depth < 8
                    and role != "read"
                    and signed
                    and level != AccessLevel.READ_ONLY
                )


def test_every_kind_matches_the_matrix_and_reference():
    from quill.tools.github_context_menu_audit import artifacts, problems

    assert not problems()
    for path, text in artifacts().items():
        assert path.read_text(encoding="utf-8") == text


def test_each_kind_keeps_its_own_actions():
    from quill.tools.github_context_menu_audit import examples

    for _title, ctx in examples():
        entries = resolve(ctx).rows
        commands = [entry.action.command_id.rsplit(".", 1)[-1] for entry in entries]
        assert entries[0].action.default
        assert len(set(commands)) == len(commands)
        if ctx.kind == NodeKind.ISSUE:
            assert ("move_sub_issue" in commands) == bool(ctx.depth)
            assert ("expand_issue" in commands) == bool(ctx.children_total)
        else:
            assert "add_sub_issue" not in commands
