"""Offline reader check for #2298. Run python -m tests.workbench_tree_spike."""

import wx


def main():
    from tests.wx_session import shared_wx_app

    app = shared_wx_app()
    frame = wx.Frame(None, title="Issue plan reader check")
    split = wx.SplitterWindow(frame)
    nav = wx.TreeCtrl(split)
    nav.AddRoot("Issues")
    tree = wx.TreeCtrl(split, style=wx.TR_HIDE_ROOT | wx.TR_HAS_BUTTONS | wx.TR_LINES_AT_ROOT)
    tree.SetName("Issue plan")
    tree.SetHelpText("Use Right and Left to expand and collapse. Shift+F10 opens the issue menu.")
    split.SplitVertically(nav, tree)
    root = tree.AddRoot("Plans")
    plan = tree.AppendItem(root, "#2273 QUILL plan")
    for title in ("GitHub Workbench", "Social", "QUILLPress", "Editor"):
        area = tree.AppendItem(plan, title)
        for i in range(5):
            goal = tree.AppendItem(area, f"Goal {i + 1}")
            for j in range(6):
                tree.AppendItem(goal, f"Task {i + 1}.{j + 1}")
    deep = tree.AppendItem(root, "Depth check")
    for level in range(2, 9):
        deep = tree.AppendItem(deep, f"Step {level}")

    def menu(event):
        item = tree.GetSelection()
        if not item.IsOk():
            return
        with wx.Menu() as popup:
            for title, action in (
                ("&Insert child", lambda e: tree.AppendItem(item, "New child")),
                ("&Update focused", lambda e: tree.SetItemText(item, "Updated task")),
                ("Update &other", lambda e: tree.SetItemText(deep, "Updated last step")),
            ):
                popup.Bind(wx.EVT_MENU, action, popup.Append(wx.ID_ANY, title))
            tree.PopupMenu(popup)

    tree.Bind(wx.EVT_CONTEXT_MENU, menu)
    tree.SelectItem(plan)
    frame.Show()
    tree.SetFocus()
    app.MainLoop()


if __name__ == "__main__":
    main()
