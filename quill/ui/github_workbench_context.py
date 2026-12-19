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
