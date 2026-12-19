"""A mark follows an issue across changes of focus and visibility."""

from dataclasses import replace

from quill.core.github.context_menu import Context, NodeKind
from quill.core.github.issue_tree import IssueNode
from quill.core.github.issue_tree_marks import Marks, apply_preview, preview
from quill.core.github.permissions import ViewerContext

ROOT = IssueNode(1, "Parent", "open", "one", False, node_id="r")
A = replace(ROOT, number=2, node_id="a", ancestors=("r",), depth=1)
B = replace(A, number=3, node_id="b")
MORE = replace(A, node_id="more", placeholder="more")
ROWS = [ROOT, A, B, MORE]


def test_siblings_then_all_and_collapse_retains_hidden_marks():
    marks = Marks()
    assert marks.toggle(A) == "Marked. 1 marked."
    assert marks.select(ROWS, A) == "Marked 2 siblings."
    assert marks.select(ROWS, A) == "Marked all 3 loaded."
    assert marks.visible([ROOT]) == [ROOT]
    assert marks.visible(ROWS) == [ROOT, A, B]
    assert marks.reconcile([ROOT, A]) == 1
    assert marks.clear() == "Marks cleared."
    assert not marks.ids


def test_preview_and_result_keep_skips_stops_and_confirmations_separate():
    command = "github.workbench.close_reopen"
    base = Context(
        NodeKind.ISSUE,
        repo="o/r",
        number=1,
        node_id="1",
        viewer=ViewerContext(repo_role="triage", viewer={"viewerCanClose": True}),
    )
    items = [replace(base, number=i, node_id=str(i), safe_mode=i == 2) for i in range(1, 6)]
    plan = preview(items, command)
    assert [r.ctx.number for r in plan if r.reason] == [2]
    seen = []

    def send(ctx):
        seen.append(ctx.number)
        if ctx.number == 3:
            raise RuntimeError("unconfirmed")
        return True

    result = apply_preview(plan, send, approved=False)
    assert not result.confirmed and not seen
    result = apply_preview(plan, send, approved=True)
    assert seen == [1, 3]
    assert [r.number for r in result.confirmed] == [1]
    assert [r.number for r in result.untouched] == [4, 5]
    assert [r.ctx.number for r in result.failed] == [2, 3]
