"""Build the issue menu and its Item mirror from the same immutable snapshot."""

from __future__ import annotations

from quill.core.github.context_menu import resolve
from quill.core.github.item_actions import TREE_ACTIONS
from quill.ui.workbench_frame_actions import lettered


def snapshot(frame):
    source = getattr(frame, "issue_context", None)
    ctx = source() if callable(source) else None
    if ctx is None:
        return None
    return resolve(ctx)


def browser_refusal(frame, command):
    if getattr(getattr(frame, "provider", None), "__dict__", {}).get("issue_browser"):
        from quill.ui.github_workbench_issue_tree import row_refusal

        return row_refusal(frame, command)
    return ""


def decision(frame, command):
    if reason := browser_refusal(frame, command):
        from quill.core.github.context_menu import Confirm, Verdict

        return Verdict(True, False, reason, Confirm.NONE, "")
    if not getattr(frame, "issue_context", None) or command not in TREE_ACTIONS.commands():
        return None
    menu = snapshot(frame)
    return menu.by_id(command) if menu else None


def access(label, used):
    before = len(used)
    shown = lettered(label, used)
    if len(used) == before:
        for key in "1234567890abcdefghijklmnopqrstuvwxyz":
            if key not in used:
                used.add(key)
                return f"{shown} (&{key.upper()})"
    return shown


def fill(frame, menu, resolved, *, flat=False):
    """Give each submenu its own letters and announce disabled help through the frame."""
    wx = frame._wx
    groups = {}
    letters = {"": set()}
    for entry in resolved.rows:
        action, verdict = entry.action, entry.verdict
        if verdict.enabled and (reason := browser_refusal(frame, action.command_id)):
            from dataclasses import replace

            verdict = replace(verdict, enabled=False, reason=reason)
        group = "" if flat else action.group
        if group and group not in groups:
            sub = wx.Menu()
            frame.hear_greyed(sub)
            groups[group] = sub
            letters[group] = set()
            menu.AppendSubMenu(sub, access(group, letters[""]))
        target = groups.get(group, menu)
        if action.command_id.endswith(".transfer") and target.GetMenuItemCount():
            target.AppendSeparator()
        shown = access(verdict.label, letters[group])
        chord = "" if flat else getattr(frame, "_keys", {}).get(action.command_id, "")
        help_text = f"{verdict.reason} {action.help}".strip()
        item = target.Append(wx.ID_ANY, f"{shown}\t{chord}" if chord else shown, help_text)
        item.Enable(verdict.enabled)
        target.Bind(wx.EVT_MENU, lambda event, key=action.command_id: frame.run(key), item)


def menu_target(frame, event):
    """Resolve pointer selection before building the menu and anchor keyboard menus locally."""
    view = frame.rows_view
    control = frame.list
    items = getattr(view, "items", None)
    point = event.GetPosition()
    if point != frame._wx.DefaultPosition:
        if items is not None:
            item, _ = control.HitTest(control.ScreenToClient(point))
            if not item or not item.IsOk():
                return False, None
            index = control.GetItemData(item)
            if not isinstance(index, int) or not 0 <= index < len(items) or items[index] != item:
                return False, None
            view.focus_index(index)
            if view.focused_index() != index:
                return False, None
            state = getattr(frame.provider, "issue_browser", None)
            ids = getattr(getattr(state, "marks", None), "ids", None)
            if ids and getattr(frame.selected_row(), "node_id", None) not in ids:
                frame._say("Press Escape to clear the marks before opening this issue's menu.")
                return False, None
        return True, None
    index = view.focused_index()
    if not 0 <= index < len(frame.rows):
        return True, None
    rect = (
        control.GetBoundingRect(items[index], True)
        if items is not None
        else control.GetItemRect(index)
    )
    return True, (max(0, rect.x), rect.y + rect.height) if rect else None


def popup(frame, position=None):
    menu = snapshot(frame)
    if menu is None:
        return False
    native = frame._wx.Menu()
    try:
        frame.hear_greyed(native)
        fill(frame, native, menu)
        if position is None:
            frame.list.PopupMenu(native)
        else:
            frame.list.PopupMenu(native, position)
    finally:
        native.Destroy()
    return True


def intercept(frame, command):
    """Consume refusals and cancellation before the provider can send anything."""
    from quill.core.github.context_confirm import choice_for
    from quill.core.github.context_menu import Confirm

    if reason := browser_refusal(frame, command):
        frame._say(reason)
        return True
    if getattr(getattr(frame, "provider", None), "__dict__", {}).get("issue_browser"):
        from quill.ui.github_workbench_issue_tree import handle_row

        state = frame.provider.issue_browser
        if command.endswith(".close_reopen") and getattr(
            getattr(state, "marks", None), "ids", None
        ):
            from quill.ui.github_workbench_marks import marked_close

            return marked_close(state)
        if command.endswith(".undo_change"):
            from quill.ui.github_workbench_hierarchy_commands import sibling_move

            if sibling_move(frame, command):
                return True
        if handle_row(frame, command):
            return True
    if command not in TREE_ACTIONS.commands():
        return False
    ctx = frame.issue_context()
    if ctx is None:
        return False
    choice = choice_for(ctx, command)
    if not choice.enabled:
        frame._say(choice.detail)
        return True
    if getattr(getattr(frame, "provider", None), "__dict__", {}).get("issue_browser"):
        from quill.ui.github_workbench_outline import run_outline

        if run_outline(frame.provider.issue_browser, command.rsplit(".", 1)[-1]):
            return True
    if command.endswith((".move_sub_issue", ".move_sub_issue_down")):
        from quill.ui.github_workbench_hierarchy_commands import sibling_move

        return sibling_move(frame, command)
    if choice.confirm == Confirm.NONE:
        return False
    if choice.confirm == Confirm.TYPED:
        answer = frame.provider._ask_text_or_none("Delete issue", choice.detail)
        if answer != str(ctx.number):
            if answer is not None:
                frame._say("The number did not match, so check the issue and try again.")
            return True
    elif choice.choices:
        index = frame.provider._choose("Choose scope", choice.detail, list(choice.choices))
        if choice.preview_required(index):
            frame._say("The full preview is unavailable, so choose one issue at a time.")
            return True
        if not choice.selection(index):
            return True
    else:
        frame._say("The full preview is unavailable, so choose one item at a time.")
        return True
    if frame.issue_context() != ctx:
        frame._say("The selection or permissions changed, so review the row and try again.")
        return True
    return False
