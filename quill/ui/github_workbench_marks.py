"""Tree-only mark keys never move focus for a toggle or select all."""

from collections import Counter

from quill.core.github.issue_tree import IssueNode
from quill.core.github.issue_tree_marks import markable


def selection_words(state):
    rows = state.marks.visible(state.frame.rows)
    counts = Counter(r.depth + 1 for r in rows)
    words = [f"{n} at level {level}" for level, n in sorted(counts.items())]
    total = len(state.marks.ids)
    if len(rows) < total:
        words.append(f"{total - len(rows)} hidden")
    suffix = ": " + ", ".join(words) if words else ""
    loaded = sum(markable(r) for r in state.frame.rows) + total - len(rows)
    return f"{total} of {loaded} marked{suffix}."


def tree_key(state, event, focus):
    if not state or not state.model or not state.current():
        return False
    frame = state.frame
    if focus is not frame.list or event.AltDown():
        return False
    code = event.GetKeyCode()
    ctrl, shift = event.ControlDown(), event.ShiftDown()
    wx = frame._wx
    row = frame.selected_row()
    marks = state.marks
    if marks.ids and code == getattr(wx, "WXK_DELETE", None) and not event.HasAnyModifiers():
        frame._say("Press Escape to clear the marks before using Delete on the focused issue.")
        return True
    target = None
    if code == wx.WXK_ESCAPE and not ctrl and not shift and marks.ids:
        words = marks.clear()
    elif not isinstance(row, IssueNode):
        return False
    elif not ctrl and not shift and code == wx.WXK_SPACE:
        words = marks.toggle(row)
    elif ctrl and not shift and code == ord("A"):
        words = marks.select(frame.rows, row)
    elif not ctrl and shift and code in (wx.WXK_DOWN, wx.WXK_UP) and markable(row):
        marks.ids.add(row.node_id)
        marks.last_group = None
        words = f"{len(marks.ids)} marked."
        target = frame.rows.index(row) + (1 if code == wx.WXK_DOWN else -1)
    else:
        return False
    state.paint()
    if target is not None:
        frame.rows_view.focus_index(target)
    frame._say(words)
    return True


def marked_close(state):
    """Preview one explicit state change for each visible marked issue."""
    from dataclasses import replace

    from quill.core.github.context_menu import Context, NodeKind
    from quill.core.github.dry_run import DRY_RUN
    from quill.core.github.issue_tree_marks import apply_preview, preview
    from quill.core.github.issue_tree_queries import enrich
    from quill.core.github.permissions import ViewerContext, safe_mode_on

    provider, frame = state.provider, state.frame
    command = "github.workbench.close_reopen"
    if getattr(state, "needs_reconciliation", False):
        frame._say("Refresh after the partial result before changing more marked issues.")
        return True
    rows = state.marks.visible(frame.rows)
    if not rows or len(rows) != len(state.marks.ids) or any(r.is_pr for r in rows):
        frame._say("Expand the marked branches and select only issues before changing state.")
        return True
    if getattr(state, "writing", False) or not state.current():
        frame._say("Wait for the current change and review the selection again.")
        return True
    if provider.refused(command):
        return True
    by_id = {row.node_id: row for row in rows}

    def facts(row):
        return Context(
            NodeKind.ISSUE,
            repo=row.repo,
            number=row.number,
            node_id=row.node_id,
            state=row.state,
            repo_archived=row.archived,
            safe_mode=safe_mode_on(),
            viewer=ViewerContext(
                signed_in=bool(state.token),
                repo_role=row.permission,
                level=provider.access_level(),
                viewer={"viewerCanClose": row.can_close, "viewerCanReopen": row.can_reopen},
            ),
        )

    plan = preview([facts(r) for r in rows], command)
    closing = rows[0].state == "open"
    desired = "closed" if closing else "open"
    verb = "Close" if closing else "Reopen"

    def label(ctx):
        return f"{ctx.repo}#{ctx.number}"

    changes = [label(r.ctx) for r in plan if not r.reason]
    skipped = [f"{label(r.ctx)}: {r.reason}" for r in plan if r.reason]
    if not changes:
        frame._say(plan[0].reason)
        return True
    question = f"{verb} only these issues? Unmarked children stay as they are.\n" + "\n".join(
        changes
    )
    if skipped:
        question += "\nSkip:\n" + "\n".join(skipped)
    if not provider._confirm(verb + " marked issues", question):
        return True
    if (
        not state.current()
        or state.marks.visible(frame.rows) != rows
        or getattr(state, "writing", False)
    ):
        frame._say("The marked selection changed, so review it and try again.")
        return True
    if provider.refused(command):
        return True
    if DRY_RUN.on:
        frame._say("Dry run. No marked issues changed.")
        return True
    state.writing = True
    read = getattr(provider, "plan_reader", enrich)
    items = provider.items

    def send(ctx):
        row = by_id[ctx.node_id]
        fresh = read(state.token, ctx.repo, [row])[0]
        if (
            not state.current()
            or provider.items is not items
            or safe_mode_on()
            or DRY_RUN.on
            or provider.access_level() != ctx.viewer.level
        ):
            raise RuntimeError("Account or mode changed")
        if (
            fresh.node_id != ctx.node_id
            or fresh.state != ctx.state
            or fresh.archived
            or (not fresh.can_close if closing else not fresh.can_reopen)
        ):
            return False
        errors = items.update_items(ctx.repo, [ctx.number], state=desired)
        if errors:
            raise RuntimeError("Unconfirmed change")
        actual = read(state.token, ctx.repo, [row])[0]
        if actual.node_id != ctx.node_id or actual.state != desired:
            raise RuntimeError("Unconfirmed state")
        return True

    def done(result):
        state.writing = False
        if not state.current():
            return
        changed = {ctx.node_id for ctx in result.confirmed}

        state.marks.ids.difference_update(changed)
        state.marks.last_group = None

        def update(row):
            return (
                replace(row, state=desired, can_close=False, can_reopen=False)
                if row.node_id in changed
                else row
            )

        state.model.roots = [update(r) for r in state.model.roots]
        for key, page in list(state.model.pages.items()):
            if any(r.node_id in changed for r in page.nodes):
                state.model.pages[key] = replace(page, nodes=tuple(update(r) for r in page.nodes))
                state.cache.invalidate(key)
        state.paint()
        lines = [f"{label(ctx)}: {desired}" for ctx in result.confirmed]
        lines.extend(f"{label(row.ctx)}: {row.reason}" for row in result.failed)
        lines.extend(f"{label(ctx)}: untouched" for ctx in result.untouched)
        frame.details.ChangeValue("\n".join(lines))
        said = f"{'Closed' if closing else 'Reopened'} {len(changed)} of {len(rows)}"
        if len(changed) != len(rows):
            state.needs_reconciliation = True
            said += ", so check Details before retrying"
        frame._say(said + ".")

    def failed(exc):
        state.writing = False
        state.needs_reconciliation = True
        if state.current():
            frame._say("Refresh the marked issues before trying again.")

    frame._run_background(
        "Change marked issues", lambda: apply_preview(plan, send, approved=True), done, failed
    )
    return True
