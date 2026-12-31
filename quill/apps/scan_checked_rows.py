"""Scan-only, opt-in native checked lists on the validated Windows wx runtime."""

import sys

import wx

from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip_size


def native_checks_available():
    """4.3.2 and unvalidated platforms retain their existing selection UI."""
    return (
        sys.platform == "win32"
        and wx.VERSION[:2] >= (4, 4)
        and hasattr(wx.ListCtrl, "EnableCheckBoxes")
        and hasattr(wx, "EVT_LIST_ITEM_CHECKED")
        and hasattr(wx, "EVT_LIST_ITEM_UNCHECKED")
    )


class CheckedRows(wx.ListCtrl):
    """Report list with native check state, never synthesized speech/state."""

    def __init__(self, parent, label):
        super().__init__(
            parent,
            style=wx.LC_REPORT | wx.LC_SINGLE_SEL,
            size=dip_size(parent, 500, 210),
        )
        self.SetName(label)
        self.SetHelpText("Use arrow keys to move and Space to toggle the checked row.")
        self.InsertColumn(0, label, width=dip_size(parent, 460, 1).width)
        self.EnableCheckBoxes(True)
        self._changing_checks = False

    def Clear(self):
        self.DeleteAllItems()

    def Set(self, labels):
        self.Clear()
        for label in labels:
            self.Append(label)
        if labels:
            self.Focus(0)

    def Append(self, label):
        self.InsertItem(self.GetItemCount(), label)

    def Check(self, index, check=True):
        self.CheckItem(index, check)

    def GetCheckedItems(self):
        return tuple(i for i in range(self.GetItemCount()) if self.IsItemChecked(i))

    def SetCheckedItems(self, indices):
        wanted = set(indices)
        self._changing_checks = True
        try:
            for i in range(self.GetItemCount()):
                if self.IsItemChecked(i) != (i in wanted):
                    self.CheckItem(i, i in wanted)
        finally:
            self._changing_checks = False


def bind_checked(control, callback):
    events = (
        (wx.EVT_LIST_ITEM_CHECKED, wx.EVT_LIST_ITEM_UNCHECKED)
        if isinstance(control, CheckedRows)
        else (wx.EVT_CHECKLISTBOX,)
    )

    def changed(event):
        if not getattr(control, "_changing_checks", False):
            callback()
        event.Skip()

    for event in events:
        control.Bind(event, changed)


def picked_indices(indices, count):
    """Normalize to original row order, rejecting any invalid/stale index."""
    indices = tuple(indices)
    if any(type(i) is not int or i < 0 or i >= count for i in indices):
        raise ValueError("The checked list changed. Select the items again.")
    return tuple(sorted(set(indices)))


def unchanged_snapshot(before, after):
    return len(before) == len(after) and all(a is b for a, b in zip(before, after, strict=True))


def add_selection_controls(parent, root, control, labels, changed):
    """An accessible summary with explicit bulk selection actions (no job starts)."""
    row = wx.BoxSizer(wx.HORIZONTAL)
    buttons = []

    def choose(operation):
        current = set(control.GetCheckedItems())
        all_rows = set(range(len(labels())))
        control.SetCheckedItems(sorted(operation(all_rows, current)))
        changed()

    for title, action in (
        ("Chec&k all", lambda all_rows, _current: all_rows),
        ("Clear c&hecks", lambda _all_rows, _current: set()),
        ("In&vert checks", lambda all_rows, current: all_rows - current),
    ):
        button = wx.Button(parent, label=title)
        button.SetHelpText("Change the checked rows only; no import, recognition or export starts.")
        button.Bind(wx.EVT_BUTTON, lambda _event, op=action: choose(op))
        row.Add(button, 0, wx.RIGHT, 6)
        buttons.append(button)
    root.Add(row, 0, wx.ALL, 8)
    root.Add(wx.StaticText(parent, label="Checked items summary:"), 0, wx.LEFT, 8)
    summary = wx.TextCtrl(
        parent,
        style=wx.TE_MULTILINE | wx.TE_READONLY,
        size=dip_size(parent, 500, 90),
    )
    summary.SetName("Checked items summary")
    summary.SetHelpText("Review the checked rows in their original order before continuing.")
    root.Add(summary, 0, wx.EXPAND | wx.ALL, 8)
    return buttons, summary


def update_summary(summary, labels, checked):
    indices = picked_indices(checked, len(labels))
    summary.ChangeValue(
        f"{len(indices)} of {len(labels)} checked."
        + ("\n" + "\n".join(labels[i] for i in indices) if indices else "")
    )


class CheckedPagesDialog(wx.Dialog):
    def __init__(self, parent, title, message, labels, defaults):
        super().__init__(parent, title=title)
        self.labels = labels
        root = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(self, label=message)
        intro.Wrap(dip_size(self, 500, 1).width)
        root.Add(intro, 0, wx.ALL, 8)
        root.Add(wx.StaticText(self, label="&Pages:"), 0, wx.LEFT, 8)
        self.rows = CheckedRows(self, "Pages")
        self.rows.Set(labels)
        root.Add(self.rows, 1, wx.EXPAND | wx.ALL, 8)
        self.bulk, self.summary = add_selection_controls(
            self,
            root,
            self.rows,
            lambda: self.labels,
            self.update_summary,
        )
        self.rows.SetCheckedItems(defaults)
        bind_checked(self.rows, self.update_summary)
        self.update_summary()
        self.confirm = wx.Button(self, wx.ID_OK, "Continue with checked pages")
        self.confirm.SetHelpText("Accept this reviewed selection. No other pages are included.")
        cancel = wx.Button(self, wx.ID_CANCEL, "Cancel")
        cancel.SetHelpText("Close without changing pages or starting an operation.")
        actions = wx.BoxSizer(wx.HORIZONTAL)
        actions.Add(self.confirm, 0, wx.RIGHT, 8)
        actions.Add(cancel, 0)
        root.Add(actions, 0, wx.ALL, 8)
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="Continue with checked pages",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
        )
        self.SetSizerAndFit(root)
        self._quill_keep_initial_focus = True
        self.rows.SetFocus()

    def update_summary(self):
        update_summary(self.summary, self.labels, self.rows.GetCheckedItems())

    def GetSelections(self):
        return self.rows.GetCheckedItems()


def select_pages(parent, message, title, labels, *, defaults=(), modal_title=None, show=None):
    """Return explicit ordered indices, or None for cancel. Old UI stays intact."""
    show = show if show is not None else show_modal_dialog
    if native_checks_available():
        dialog = CheckedPagesDialog(parent, title, message, labels, defaults)
    else:
        dialog = wx.MultiChoiceDialog(parent, message, title, labels)
        if defaults:
            dialog.SetSelections(list(defaults))
    with dialog:
        if show(dialog, modal_title or title) != wx.ID_OK:
            return None
        return picked_indices(dialog.GetSelections(), len(labels))
