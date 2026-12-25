"""The Workbench bar's rebuilt rows: pins, favorites, searches, Commands for This Row.

Split from ``workbench_frame_commands`` (GATE-11) with #4712 rows 10 and 11.
These rows are deleted and made again as their menu opens. Each one used to be
bound to the frame with a handler of its own, on a fresh id, every time, and
nothing ever unbound them: an afternoon of opening menus left thousands of dead
handlers in the frame's table. Now the rows live in one table,
``_dynamic_actions``, keyed by the item's id and emptied as the row is deleted,
and the frame has one handler that looks the id up.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.menu_text import escape_mnemonic

__all__ = ["WorkbenchDynamicMenusMixin"]


class WorkbenchDynamicMenusMixin:
    """Filling and running the dynamic submenus of the Workbench menu bar."""

    _wx: Any
    provider: Any
    frame: Any
    current: Any
    _dynamic_menus: dict[str, Any]
    _dynamic_parent: dict[str, Any]
    _dynamic_actions: dict[int, Callable[[], None]]
    selected_row: Callable[[], Any]
    row_actions: Callable[..., Any]
    toggle_words: Callable[..., str]
    can_run: Callable[[str], bool]
    reason: Callable[[str], str]
    run: Callable[..., Any]

    def _on_dynamic_row(self, event: Any) -> None:
        """Run a rebuilt row from the one table; any other menu row is not ours."""
        action = self._dynamic_actions.get(event.GetId())
        if action is None:
            event.Skip()
            return
        action()

    def fill_dynamic_menus(self, opened: Any = None) -> None:
        """Fill the dynamic submenus (pins, favorites, searches) of *opened*, or all of them."""
        wx = self._wx
        hook = getattr(self.provider, "dynamic_menu", None)
        for key, sub in getattr(self, "_dynamic_menus", {}).items():
            if opened is not None and self._dynamic_parent.get(key) is not opened:
                continue
            for item in list(sub.GetMenuItems()):
                self._dynamic_actions.pop(item.GetId(), None)
                sub.Delete(item)
            if key == "row_actions":
                self._fill_row_actions(sub)
                continue
            entries = list(hook(key)) if callable(hook) else []
            if not entries:
                empty = sub.Append(wx.ID_ANY, "(None yet)")
                empty.Enable(False)
                continue
            for index, (label, action) in enumerate(entries[:9], start=1):
                item = sub.Append(wx.ID_ANY, f"&{index} {escape_mnemonic(label)}")
                self._dynamic_actions[item.GetId()] = action

    def _fill_row_actions(self, sub: Any) -> None:
        """Item > Commands for This Row: all the context menu has, More included (item 31)."""
        wx = self._wx
        if getattr(self, "issue_context", None):
            from quill.ui.github_workbench_context import fill, snapshot

            resolved = snapshot(self)
            if resolved is not None:
                fill(self, sub, resolved, flat=True)
                return
        row = self.selected_row() if self.current is not None else None
        if row is not None:
            top, more = self.row_actions(row)
        else:
            top, more = self.provider.actions.menu_for("node")
        from quill.core.workbench.menus import keep_access_key

        used: set[str] = set()
        rows = [*top, *more]
        if not rows:
            empty = sub.Append(wx.ID_ANY, "(Nothing for this row)")
            empty.Enable(False)
            return
        for action in rows:
            label = self.toggle_words(action.command_id, action.label)
            letter = next((c for c in label.lower() if c.isalnum() and c not in used), "")
            used.add(letter)
            shown = keep_access_key(f"&{letter}", label) if letter else label
            # No chord in the label: the bar's own row already claims it, and a second
            # claim would be a key two items share. The access letter is the route.
            item = sub.Append(wx.ID_ANY, shown, action.help)
            able = self.can_run(action.command_id)
            item.Enable(able)
            if not able:
                item.SetHelp(f"{self.reason(action.command_id)} {action.help}".strip())
            self._dynamic_actions[item.GetId()] = lambda c=action.command_id: self.run(c)
