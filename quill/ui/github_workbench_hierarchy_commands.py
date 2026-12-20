"""Build menu facts from the current occurrence, without a network request."""

from quill.core.github.context_menu import Context, NodeKind
from quill.core.github.issue_housekeeping import GitHubIssueHousekeeping
from quill.core.github.issue_relations import GitHubIssueRelations, IssueRef
from quill.core.github.issue_tree import IssueNode
from quill.core.github.issue_tree_writes import Level, Move, apply_move, reorder_level
from quill.core.github.items_errors import GitHubItemsError
from quill.core.github.permissions import ViewerContext, safe_mode_on


def selected_context(frame):
    state = frame.provider.issue_browser
    if not state or not state.model or not state.current():
        return None
    row = frame.selected_row()
    if not isinstance(row, IssueNode):
        return None
    kind = NodeKind.PULL_REQUEST if row.is_pr else NodeKind.ISSUE
    if row.placeholder == "more":
        kind = NodeKind.LOAD_MORE
    elif row.placeholder or row.leaf_reason:
        kind = NodeKind.PLACEHOLDER
    parent = next((p for p in frame.rows if p.path == row.ancestors), None)
    siblings = [p for p in frame.rows if p.ancestors == row.ancestors and not p.placeholder]
    position = siblings.index(row) + 1 if row in siblings else 1
    page = state.model.pages.get(row.node_id)
    return Context(
        kind,
        repo=row.repo,
        node_id=row.node_id,
        number=row.number,
        parent_id=row.parent_id or None,
        parent_number=row.parent_number,
        parent_closed=bool(parent and parent.state == "closed"),
        depth=row.depth,
        ancestors=row.ancestors,
        expanded=row.path in state.model.expanded,
        children_total=row.total,
        children_open=max(row.total - row.done, 0),
        children_loaded=bool(page and not page.cursor),
        position=position,
        siblings=len(siblings),
        state=row.state,
        locked=row.locked,
        closed_reason=row.state_reason,
        open_blockers=int(row.blocked),
        linked_prs=row.linked,
        repo_archived=row.archived,
        safe_mode=safe_mode_on(),
        loading=row.path in state.model.pending,
        stale=not row.permission,
        busy=bool(getattr(state, "writing", False)),
        viewer=ViewerContext(
            signed_in=bool(state.token),
            repo_role=row.permission,
            viewer={"viewerCanClose": row.can_close, "viewerCanReopen": row.can_reopen},
            level=frame.provider.access_level(),
        ),
    )


def read_level(token, parent):
    from quill.core.github.issue_tree_queries import children, enrich
    from quill.core.github.permissions import check

    live = enrich(token, parent.repo, [parent])[0]
    if (live.node_id, live.parent_id) != (parent.node_id, parent.parent_id) or live.archived:
        raise GitHubItemsError("The parent changed, so refresh the issue tree.")
    if check("repo:triage", ViewerContext(repo_role=live.permission)):
        raise GitHubItemsError("Check your permission to reorder this parent's children.")
    page = children(token, live, "")
    if page.cursor or len(page.nodes) != live.total:
        raise GitHubItemsError("Load the whole level before changing its order.")
    return page


def issue_ref(row):
    if not row.database_id or row.is_pr or row.leaf_reason:
        raise GitHubItemsError("Refresh the complete issue list before moving a child.")
    return IssueRef(row.database_id, row.number, row.title, row.repo, row.state)


def sibling_move(frame, command):
    state = frame.provider.issue_browser
    verb = command.rsplit(".", 1)[-1]
    undo = verb == "undo_change"
    saved = getattr(state, "last_order", None)
    if undo and not saved:
        return False
    if not undo and verb not in {"move_sub_issue", "move_sub_issue_down"}:
        return False
    if frame.provider.refused(command):
        return True
    row = frame.selected_row()
    if not isinstance(row, IssueNode) or not state.current() or getattr(state, "writing", False):
        frame._say("Wait for the current change and select the child again.")
        return True
    parent = next((p for p in frame.rows if p.path == row.ancestors), None)
    if not parent or not state.token or state.model.open_only or parent.path in state.model.pending:
        frame._say("Load the complete sibling list before changing the order.")
        return True
    page = state.model.pages.get(parent.node_id)
    if not page or page.cursor or len(page.nodes) != parent.total:
        frame._say("Load all the children before changing their order.")
        return True

    def level(value):
        return Level(issue_ref(parent), tuple(issue_ref(c) for c in value.nodes), ())

    try:
        shown = level(page)
        child = issue_ref(row)
        old = shown.children.index(child)
        if undo:
            if saved.child != child or saved.source != shown:
                frame._say("Select the last moved child and check its siblings before Undo.")
                return True
            move = saved
        else:
            move = Move(child, shown, shown, old + (1 if verb.endswith("_down") else -1), 1)
        move.check()
    except (GitHubItemsError, ValueError):
        frame._say("Refresh the full sibling list before moving this issue.")
        return True
    ctx = frame.issue_context()
    if not frame.provider._confirm(
        "Reorder sub-issues",
        f"Move #{row.number} to position {move.position + 1} under #{parent.number}?",
    ):
        return True
    if not state.current() or ctx != frame.issue_context():
        frame._say("The selection changed, so review the issue and try again.")
        return True
    if frame.provider.refused(command):
        return True
    state.writing = True

    def work():
        def fresh(plan):
            current = level(read_level(state.token, parent))
            if not state.current() or safe_mode_on():
                raise GitHubItemsError("Check the account and refresh before moving this issue.")
            return Move(child, current, current, plan.position, 1)

        result = apply_move(
            move,
            fresh,
            GitHubIssueRelations(state.token),
            lambda group, start, end: reorder_level(
                GitHubIssueHousekeeping(state.token), group, start, end
            ),
        )
        current = read_level(state.token, parent)
        if level(current) != result.inverse.source:
            raise GitHubItemsError("Check the changed order on GitHub before trying again.")
        return result, current

    def done(value):
        state.writing = False
        if not state.current():
            return
        result, current = value
        state.last_order = None if undo else result.inverse
        state.cache.invalidate(parent.node_id)
        state.model.pages[parent.node_id] = current
        state.paint(row.path)
        frame._say(f"#{row.number} is now {move.position + 1} of {len(current.nodes)}.")

    def failed(exc):
        state.writing = False
        if not state.current():
            return
        state.cache.invalidate(parent.node_id)
        state.last_order = None
        state.expand(parent)
        from quill.core.github.dry_run import DryRunStop

        frame._say(
            exc.sentence
            if isinstance(exc, DryRunStop)
            else "The order is unconfirmed, so check the refreshed children before retrying."
        )

    frame._run_background("Reorder sub-issues", work, done, failed)
    return True
