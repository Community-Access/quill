"""Bound and cancel expansion of the focused branch without changing selection."""

from quill.core.github.issue_relations import IssueRef
from quill.core.github.issue_tree import IssueNode
from quill.core.github.issue_tree_queries import levels
from quill.core.github.issue_tree_writes import outline


def cancel(state):
    tickets = getattr(state, "expanding", None)
    if tickets is None:
        return False
    state.expanding = None
    for ticket in tickets:
        if state.model.pending.get(ticket.path) == ticket:
            del state.model.pending[ticket.path]
            state.model.expanded.discard(ticket.path)
    if state.current():
        state.paint()
        state.frame._say("Expansion stopped.")
    return True


def run_outline(state, verb):
    if verb not in {"expand_issue", "collapse_below", "expand_below", "copy_outline"}:
        return False
    model = state.model
    frame = state.frame
    root = frame.selected_row()
    if not state.current() or not isinstance(root, IssueNode) or not root.has_children:
        frame._say("Select an issue with sub-issues and try again.")
        return True

    def branch():
        return [r for r in model.visible() if r.path[: len(root.path)] == root.path]

    if verb == "copy_outline":
        frame.copy_text(
            outline(
                (r.depth - root.depth, IssueRef(r.database_id, r.number, r.title, r.repo, r.state))
                for r in branch()
                if not r.placeholder and not r.leaf_reason
            )
        )
        return True
    cancel(state)
    if verb == "expand_issue":
        if root.path in model.expanded:
            state.collapse(root)
        else:
            state.expand(root)
        return True
    if verb == "collapse_below":
        model.collapse(root)
        state.paint()
        return True
    if not state.token or model.rate_low:
        frame._say("Open one issue at a time until signed-in reads are available.")
        return True
    visited = set()
    approved = False

    def advance():
        nonlocal approved
        if not state.current():
            return
        visible = branch()
        candidates = [
            r
            for r in visible
            if r.has_children and r.path not in visited and r.path not in model.pending
        ]
        if not candidates or model.rate_low or model.truncated:
            state.expanding = None
            if model.rate_low:
                frame._say("GitHub's rate limit is nearly used up, so open one issue at a time.")
            return
        if not approved and sum(r.total for r in visible) > 50:
            approved = True
            if not state.provider._confirm(
                "Expand below", "Read more than 50 issues? Escape stops loading."
            ):
                state.expanding = None
                return
            if not state.current() or frame.selected_row() != root:
                state.expanding = None
                return
        rows = candidates[:10]
        tickets = [model.begin(r) for r in rows]
        state.expanding = tickets
        visited.update(r.path for r in rows)

        def done(pages):
            if not state.current() or state.expanding is not tickets:
                return
            failed = False
            for row, ticket in zip(rows, tickets, strict=True):
                if row.node_id in pages:
                    model.finish(ticket, pages[row.node_id])
                else:
                    failed |= model.fail(ticket)
            state.expanding = None
            state.paint()
            if failed:
                frame._say("Some levels could not load, so press Enter on Retry.")
            else:
                advance()

        read = getattr(state.provider, "plan_levels", levels)
        frame._run_background(
            "Read issue levels", lambda: read(state.token, rows), done, lambda exc: done({})
        )

    advance()
    return True
