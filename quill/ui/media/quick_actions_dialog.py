"""Quick Actions... -- put the actions you use at the top. Shared by both apps.

The reorder pattern is the one QUILL uses everywhere a list is rearranged by
keyboard: a real ``wx.ListBox`` plus Move Up / Move Down / Make Default buttons,
never checkboxes inside a list control. A checkbox in a list is a state a screen
reader has to be asked for; a list position is a place you land on, and the
announcement after a move says where you are now.

One list per context, chosen with a combobox above it, so the whole dialog is
one tab stop deeper rather than several panels wide.

**Nothing in here knows what an episode or a station is.** The catalogue, the
labels and the store all arrive as arguments, so Cast and Radio share one dialog
rather than two that drift -- which is what happened to the transcript reader and
to the search-within-a-folder knowledge before somebody noticed.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from quill.core.quick_actions import DIRECT_KEY_COUNT, QuickAction, QuickActionOrders
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name


def position_text(index: int, count: int, direct_keys: bool = True) -> str:
    """Where a row sits, and -- only where the app honours it -- the key it has.

    Pure, so the promise the description line makes is testable without wx.
    """
    text = f"Position {index + 1} of {count}"
    if not direct_keys:
        return text
    if index == 0:
        return text + " -- this is what Enter does"
    if index < DIRECT_KEY_COUNT:
        return text + f" -- Ctrl+{index + 1}"
    return text


class QuickActionsDialog:
    """Returns the edited :class:`QuickActionOrders`, or ``None`` on Cancel."""

    def __init__(
        self,
        parent: object,
        *,
        orders: QuickActionOrders,
        context_labels: Sequence[tuple[str, str]],
        announce_cb: Callable[[str], None] | None = None,
        title: str = "Quick Actions",
        direct_keys: bool = True,
    ) -> None:
        """*direct_keys* says whether the app honours the order with Enter and
        Ctrl+1..9 as well as the context menu. Cast does; Radio does not --
        Enter on a row always plays or opens it, and Ctrl+1..9 are the window
        keys there -- so Radio passes False and the dialog promises only what
        Radio does (2026-09-25: the text promised both keys, and neither
        worked).
        """
        import wx

        self._wx = wx
        self._announce = announce_cb or (lambda _m: None)
        self._labels = list(context_labels)
        self._title = title
        self._direct_keys = direct_keys
        # Edit a copy: Cancel has to mean cancel, and the caller is holding the
        # live record its menus are already built from.
        self._orders = orders.copy()
        self._result: QuickActionOrders | None = None
        self._context = self._labels[0][0] if self._labels else ""

        self.dialog = wx.Dialog(
            parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 560, 520))
        root = wx.BoxSizer(wx.VERTICAL)

        intro = wx.StaticText(
            self.dialog,
            label=(
                "The first action in each list is what Enter does. The first "
                f"{DIRECT_KEY_COUNT} also answer to Ctrl+1 through "
                f"Ctrl+{DIRECT_KEY_COUNT}, and the whole list is the order of "
                "the right-click menu."
                if direct_keys
                else "Each list is the order of the right-click menu (Shift+F10 "
                "or the Applications key) for that kind of row, so the actions "
                "you use most come first. Enter on a row still does what it "
                "always has."
            ),
        )
        intro.Wrap(520)
        root.Add(intro, 0, wx.EXPAND | wx.ALL, 10)

        context_row = wx.BoxSizer(wx.HORIZONTAL)
        context_row.Add(
            wx.StaticText(self.dialog, label="Actions &for:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            6,
        )
        self._context_choice = wx.Choice(
            self.dialog, choices=[label for _cid, label in self._labels]
        )
        set_spoken_name(self._context_choice, "Actions for")
        self._context_choice.SetHelpText(
            "Which list of actions to reorder. Each place keeps its own order; "
            "the list below shows this one's."
        )
        self._context_choice.SetSelection(0)
        context_row.Add(self._context_choice, 1, wx.EXPAND)
        root.Add(context_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        body = wx.BoxSizer(wx.HORIZONTAL)
        list_col = wx.BoxSizer(wx.VERTICAL)
        list_col.Add(
            wx.StaticText(
                self.dialog,
                label="&Order (first is the default):"
                if direct_keys
                else "&Order (first is at the top of the menu):",
            ),
            0,
            wx.BOTTOM,
            4,
        )
        self._list = wx.ListBox(self.dialog, choices=[], style=wx.LB_SINGLE)
        set_spoken_name(self._list, "Order")
        self._list.SetHelpText(
            "The actions in their order, first at the top. Move Up and "
            "Move Down, or Alt+Up and Alt+Down, rearrange them."
        )
        list_col.Add(self._list, 1, wx.EXPAND)
        self._description = wx.StaticText(self.dialog, label="")
        self._description.SetName("What the selected action does")
        list_col.Add(self._description, 0, wx.EXPAND | wx.TOP, 6)
        body.Add(list_col, 1, wx.EXPAND | wx.RIGHT, 10)

        button_col = wx.BoxSizer(wx.VERTICAL)
        self._up_btn = wx.Button(self.dialog, label="Move &Up")
        self._up_btn.SetHelpText(
            "Move the selected action one place earlier in the list. "
            "Alt+Up in the list does the same."
        )
        self._down_btn = wx.Button(self.dialog, label="Move &Down")
        self._down_btn.SetHelpText(
            "Move the selected action one place later in the list. "
            "Alt+Down in the list does the same."
        )
        self._top_btn = wx.Button(
            self.dialog, label="Make Defaul&t" if direct_keys else "Move to &Top"
        )
        self._top_btn.SetHelpText(
            "Move the selected action to the top, making it what Enter does."
            if direct_keys
            else "Move the selected action to the top of the menu."
        )
        reset_btn = wx.Button(self.dialog, label="&Reset This List")
        reset_btn.SetHelpText(
            "Put this one list back in the order it shipped with. The other lists are left alone."
        )
        for widget in (self._up_btn, self._down_btn, self._top_btn, reset_btn):
            button_col.Add(widget, 0, wx.EXPAND | wx.BOTTOM, 6)
        body.Add(button_col, 0)
        root.Add(body, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)

        btn_row = wx.BoxSizer(wx.HORIZONTAL)
        ok_btn = wx.Button(self.dialog, wx.ID_OK, "OK")
        ok_btn.SetHelpText(
            "Keep the new order for every list edited here. It is saved and "
            + (
                "shapes Enter, the Ctrl number keys, and the right-click menu "
                if direct_keys
                else "shapes the right-click menu "
            )
            + "from now on."
        )
        cancel_btn = wx.Button(self.dialog, wx.ID_CANCEL, "Cancel")
        cancel_btn.SetHelpText(
            "Close without keeping anything. Every list stays in the order "
            "it had before this dialog opened."
        )
        btn_row.AddStretchSpacer()
        btn_row.Add(ok_btn, 0, wx.RIGHT, 6)
        btn_row.Add(cancel_btn)
        root.Add(btn_row, 0, wx.EXPAND | wx.ALL, 10)

        self.dialog.SetSizer(root)

        self._context_choice.Bind(wx.EVT_CHOICE, self._on_context_choice)
        self._list.Bind(wx.EVT_LISTBOX, lambda _e: self._describe_selection())
        self._list.Bind(wx.EVT_KEY_DOWN, self._on_list_key)
        self._up_btn.Bind(wx.EVT_BUTTON, lambda _e: self._move(-1))
        self._down_btn.Bind(wx.EVT_BUTTON, lambda _e: self._move(1))
        self._top_btn.Bind(wx.EVT_BUTTON, lambda _e: self._move_to_top())
        reset_btn.Bind(wx.EVT_BUTTON, lambda _e: self._reset())
        ok_btn.Bind(wx.EVT_BUTTON, self._on_ok)

        self._refill()

    def show(self) -> QuickActionOrders | None:
        self.dialog.CentreOnParent()
        apply_modal_ids(
            self.dialog,
            affirmative_id=self._wx.ID_OK,
            affirmative_label="OK",
            cancel_id=self._wx.ID_CANCEL,
            escape_id=self._wx.ID_CANCEL,
        )
        from quill.ui.dialog_contract import show_modal_dialog

        try:
            answer = show_modal_dialog(self.dialog, self._title, announce=self._announce)
            return self._result if answer == self._wx.ID_OK else None
        finally:
            self.dialog.Destroy()

    # -- list ------------------------------------------------------------

    def _actions(self) -> list[QuickAction]:
        return self._orders.actions(self._context)

    def _refill(self, *, select: int = 0) -> None:
        actions = self._actions()
        self._list.Set([action.label for action in actions])
        if actions:
            index = max(0, min(select, len(actions) - 1))
            self._list.SetSelection(index)
        self._describe_selection()

    def _describe_selection(self) -> None:
        index = self._list.GetSelection()
        actions = self._actions()
        if not (0 <= index < len(actions)):
            self._description.SetLabel("")
            return
        action = actions[index]
        self._description.SetLabel(
            f"{action.description} {position_text(index, len(actions), self._direct_keys)}."
        )

    def _on_context_choice(self, _event: object) -> None:
        index = max(0, self._context_choice.GetSelection())
        self._context = self._labels[index][0]
        self._refill()
        self._announce(f"{self._labels[index][1]}: {len(self._actions())} actions")

    def _on_list_key(self, event: object) -> None:
        wx = self._wx
        code = event.GetKeyCode()
        if event.AltDown() and code == wx.WXK_UP:
            self._move(-1)
            return
        if event.AltDown() and code == wx.WXK_DOWN:
            self._move(1)
            return
        event.Skip()

    def _move(self, delta: int) -> None:
        index = self._list.GetSelection()
        order = self._orders.order(self._context)
        target = index + delta
        if not (0 <= index < len(order)) or not (0 <= target < len(order)):
            self._announce("Already at the end of the list.")
            return
        order[index], order[target] = order[target], order[index]
        self._orders.set_order(self._context, order)
        self._refill(select=target)
        actions = self._actions()
        self._announce(f"{actions[target].label} is now number {target + 1}")

    def _move_to_top(self) -> None:
        index = self._list.GetSelection()
        order = self._orders.order(self._context)
        if not (0 <= index < len(order)) or index == 0:
            return
        moved = order.pop(index)
        order.insert(0, moved)
        self._orders.set_order(self._context, order)
        self._refill(select=0)
        tail = "the default action" if self._direct_keys else "first in the menu"
        self._announce(f"{self._actions()[0].label} is now {tail}")

    def _reset(self) -> None:
        self._orders.reset(self._context)
        self._refill()
        label = dict(self._labels).get(self._context, "This list")
        self._announce(f"{label} reset to the shipped order")

    def _on_ok(self, _event: object) -> None:
        # Repair once more on the way out: nothing here can produce an invalid
        # order, but the record is about to be written to disk and read back by
        # a future build, and that is the file that has to be trustworthy.
        for context, _label in self._labels:
            self._orders.set_order(context, self._orders.order(context))
        self._result = self._orders
        self.dialog.EndModal(self._wx.ID_OK)
