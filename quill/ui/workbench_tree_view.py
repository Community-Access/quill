"""Native controls for the row pane. Navigation remains in the other tree."""

from __future__ import annotations

from typing import Any, Protocol

from quill.core.workbench.list_place import landing_index, row_identities, row_identity
from quill.ui.workbench_list_fill import fill_rows


class RowView(Protocol):
    control: Any

    def bind(self, frame): ...
    def set_rows(self, rows, cells, landing=None, *, ours=True) -> str: ...
    def update_in_place(self, rows, cells) -> bool: ...
    def selected_indices(self) -> list[int]: ...
    def selected_row(self): ...
    def focus_row(self, identity): ...
    def focused_index(self) -> int: ...
    def focus_index(self, index): ...
    def ensure_visible(self, index): ...


class _Rows:
    def __init__(self, control):
        self.control = control
        self.rows = []
        self.cells = []
        self.keys = []

    def selected_row(self):
        indices = self.selected_indices()
        return self.rows[indices[0]] if indices else None

    def selected_indices(self):
        raise NotImplementedError

    def focus_row(self, identity):
        if identity in self.keys:
            self.focus_index(self.keys.index(identity))

    def focus_index(self, index):
        raise NotImplementedError

    def bind(self, frame):
        import wx

        self.control.Bind(wx.EVT_CONTEXT_MENU, lambda event: frame.show_row_menu())
        self.control.Bind(self.selection, frame._on_row_selected)
        self.control.Bind(self.activation, lambda event: frame.default_action())

    def update_in_place(self, rows, cells):
        # A title can change without the issue changing. Only use the
        # first cell for rows that have no stable identity of their own.
        if self.keys != row_identities(rows) or len(self.cells) != len(cells):
            return False
        if any(
            len(before) != len(after)
            or (before and before[0] != after[0] and not row_identity(row))
            for row, before, after in zip(rows, self.cells, cells, strict=True)
        ):
            return False
        self.set_rows(rows, cells)
        return True


class ListRowView(_Rows):
    """Use the original report-list fill, including the reader's scroll anchor."""

    def __init__(self, control, frame=None):
        import wx

        super().__init__(control)
        self.frame = frame
        self.selection = wx.EVT_LIST_ITEM_SELECTED
        self.activation = wx.EVT_LIST_ITEM_ACTIVATED

    def bind(self, frame):
        import wx

        super().bind(frame)
        self.control.Bind(wx.EVT_LIST_ITEM_DESELECTED, frame._on_row_deselected)

    def selected_indices(self):
        found = []
        index = self.control.GetFirstSelected()
        while index != -1:
            found.append(index)
            index = self.control.GetNextSelected(index)
        return found

    def focused_index(self):
        return self.control.GetFocusedItem()

    def focus_index(self, index):
        import wx

        for other in self.selected_indices():
            if other != index:
                self.control.Select(other, False)
        both = wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED
        self.control.SetItemState(index, both, both)
        self.ensure_visible(index)

    def ensure_visible(self, index):
        self.control.EnsureVisible(index)

    def set_rows(self, rows, cells, landing=None, *, ours=True):
        from types import SimpleNamespace

        import wx

        frame = self.frame or SimpleNamespace(list=self.control, rows=self.rows, _wx=wx)
        if landing is None:
            landing = landing_index(frame.rows, self.focused_index(), rows)
        gone = fill_rows(frame, rows, cells, landing, ours=ours)
        self.rows, self.cells, self.keys = rows, cells, row_identities(rows)
        return gone


class TreeRowView(_Rows):
    """One native selection. Node data indexes the visible, loaded rows."""

    @classmethod
    def create(cls, parent):
        import wx

        control = wx.TreeCtrl(
            parent, style=wx.TR_HIDE_ROOT | wx.TR_HAS_BUTTONS | wx.TR_LINES_AT_ROOT
        )
        from quill.ui.spoken_name import set_spoken_name

        set_spoken_name(control, "Issue tree")
        control.SetHelpText(
            "Right expands an issue and Left collapses it. Shift+F10 opens its menu. "
            "Space marks an issue. Press Enter on Load more or Retry to read another page."
        )
        return cls(control)

    def __init__(self, control):
        import wx

        super().__init__(control)
        self.selection = wx.EVT_TREE_SEL_CHANGED
        self.activation = wx.EVT_TREE_ITEM_ACTIVATED
        self.items = []
        self.marked = set()
        self.structure = []
        self.deferred = None

    def bind(self, frame):
        super().bind(frame)
        self.control.Bind(self.selection, self._leave_row)

    def _leave_row(self, event):
        if self.deferred is not None and self.deferred != self.focused_index():
            index, self.deferred = self.deferred, None
            self.control.SetItemText(self.items[index], self.label(self.cells[index]))
        event.Skip()

    def focused_index(self):
        item = self.control.GetSelection()
        if item and item.IsOk():
            index = self.control.GetItemData(item)
            if isinstance(index, int) and 0 <= index < len(self.rows):
                return index
        return -1

    def selected_indices(self):
        index = self.focused_index()
        if index < 0:
            return []
        if not self.marked:
            return [index]
        return [index] + [i for i, key in enumerate(self.keys) if i != index and key in self.marked]

    def focus_index(self, index):
        if 0 <= index < len(self.items):
            self.control.SelectItem(self.items[index])
            self.ensure_visible(index)

    def ensure_visible(self, index):
        self.control.EnsureVisible(self.items[index])

    @staticmethod
    def label(cells):
        return ", ".join(c for c in cells if c)

    def set_rows(self, rows, cells, landing=None, *, ours=True):
        old = self.focused_index()
        keys = row_identities(rows)
        structure = [
            (getattr(row, "depth", 0), getattr(row, "has_children", False)) for row in rows
        ]
        same = keys == self.keys and structure == self.structure
        if same:
            for i, (before, after) in enumerate(zip(self.cells, cells, strict=True)):
                if before != after or self.deferred == i:
                    if not ours and i == old:
                        self.deferred = i
                    else:
                        self.control.SetItemText(self.items[i], self.label(after))
                        if self.deferred == i:
                            self.deferred = None
            self.rows, self.cells = rows, cells
            return ""
        gone = ""
        if old >= 0 and self.keys[old] not in keys:
            gone = self.cells[old][0]
        if landing is None:
            landing = landing_index(self.rows, old, rows)
        self.deferred = None
        self.control.DeleteAllItems()
        self.items = []
        self.rows, self.cells, self.keys, self.structure = rows, cells, keys, structure
        self.marked.intersection_update(keys)
        parents = [self.control.AddRoot("Issues")]
        for i, (depth, children) in enumerate(structure):
            parents = parents[: depth + 1]
            parent = parents[-1]
            item = self.control.AppendItem(parent, self.label(cells[i]))
            self.control.SetItemData(item, i)
            self.control.SetItemHasChildren(item, children)
            self.control.SetItemBold(item, keys[i] in self.marked)
            self.items.append(item)
            parents.append(item)
            if depth and not self.control.IsExpanded(parent):
                self.control.Expand(parent)
        self.focus_index(landing)
        return gone


def swap_rows(frame, tree):
    """Keep F6, menus and shortcuts pointed at the active native control."""
    if isinstance(frame.rows_view, TreeRowView) == tree:
        return
    old = frame.list
    parent = old.GetParent()
    had_focus = old.HasFocus()
    landing = frame.rows_view.focused_index()
    if tree:
        frame._report_view = frame.rows_view
        view = TreeRowView.create(parent)
        view.bind(frame)
    else:
        view = frame._report_view
    frame.rows_view = view
    frame.list = view.control
    parent.GetSizer().Replace(old, frame.list)
    old.Hide()
    if not tree:
        old.Destroy()
        frame.list.DeleteAllItems()
    frame.list.Show()
    parent.Layout()
    cells = frame._shown_cells
    if len(cells) != len(frame.rows):
        cells = [frame.provider.cells(row, frame._columns or ("name",)) for row in frame.rows]
    view.set_rows(frame.rows, cells, landing)
    if had_focus:
        frame.list.SetFocus()
