"""Build the issue menu and its Item mirror from the same immutable snapshot."""

from __future__ import annotations

from dataclasses import replace

from quill.core.github.context_menu import resolve
from quill.core.github.item_actions import TREE_ACTIONS
from quill.ui.workbench_frame_actions import lettered


def snapshot(frame):
    source = getattr(frame, "issue_context", None)
    ctx = source() if callable(source) else None
    if ctx is None:
        return None
    menu = resolve(ctx)
    # These ephemeral window-owned commands additionally need actual local
    # watch state (the pure tree resolver only knows cached GitHub facts).
    verbs = {
        "watch_pull_request",
        "unwatch_pull_request",
        "review_watched_failures",
        "inspect_watched_failure_log",
        "review_local_repair_setup",
    }
    supports = getattr(frame.provider, "supports", None) if hasattr(frame, "provider") else None
    if not callable(supports):
        return menu
    entries = []
    for entry in menu.rows:
        command = entry.action.command_id
        if command.removeprefix("github.workbench.") in verbs and entry.verdict.enabled:
            if not supports(command):
                entry = replace(
                    entry,
                    verdict=replace(
                        entry.verdict, enabled=False, reason=frame.provider.reason(command)
                    ),
                )
        entries.append(entry)
    return replace(menu, rows=tuple(entries))


def decision(frame, command):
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


def popup(frame):
    menu = snapshot(frame)
    if menu is None:
        return False
    native = frame._wx.Menu()
    try:
        frame.hear_greyed(native)
        fill(frame, native, menu)
        frame.list.PopupMenu(native)
    finally:
        native.Destroy()
    return True


def intercept(frame, command):
    """Consume refusals and cancellation before the provider can send anything."""
    from quill.core.github.context_confirm import choice_for
    from quill.core.github.context_menu import Confirm

    if command not in TREE_ACTIONS.commands():
        return False
    ctx = frame.issue_context()
    if ctx is None:
        return False
    choice = choice_for(ctx, command)
    if not choice.enabled:
        frame._say(choice.detail)
        return True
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
