import os
import sys
from collections import Counter
from pathlib import Path

import wx
from client import Store


def create_app():
    # The source checkout also supports launching desktop.py directly.
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness

    enable_dpi_awareness()
    return wx.App()


class Frame(wx.Frame):
    def __init__(self, store):
        super().__init__(None, title="QUILL Tasks • Local prototype")
        self.SetSize(self.FromDIP(wx.Size(620, 480)))
        self.store = store
        self.undo_item = None
        panel = wx.Panel(self)
        layout = wx.BoxSizer(wx.VERTICAL)

        def add(control, proportion=0):
            layout.Add(control, proportion, wx.EXPAND | wx.ALL, 4)

        add(wx.StaticText(panel, label="&Quick Add"))
        self.title_box = wx.TextCtrl(panel, style=wx.TE_PROCESS_ENTER)
        self.title_box.SetName("Quick Add")
        self.title_box.SetMaxLength(500)
        add(self.title_box)
        self.title_box.Bind(wx.EVT_TEXT_ENTER, self.capture)
        commands = wx.Menu()

        def action(label, handler):
            button = wx.Button(panel, label=label.split("\t")[0])
            add(button)
            button.Bind(wx.EVT_BUTTON, handler)
            item = commands.Append(wx.ID_ANY, label)
            self.Bind(wx.EVT_MENU, handler, item)

        action("&Add task", self.capture)
        add(wx.StaticText(panel, label="&Inbox"))
        self.tasks = wx.ListBox(panel)
        self.tasks.SetName("Inbox")
        add(self.tasks, 1)
        action("&Complete or reopen", self.toggle)
        action("&Rename", self.rename)
        action("&Undo last edit", self.undo)
        action("&Sync", self.sync)
        action("Development enrollment", self.enroll)
        commands.AppendSeparator()
        quick = commands.Append(wx.ID_ANY, "Focus Quick Add\tCtrl+N")
        self.Bind(wx.EVT_MENU, lambda e: self.title_box.SetFocus(), quick)
        bar = wx.MenuBar()
        bar.Append(commands, "&Task")
        self.SetMenuBar(bar)
        panel.SetSizer(layout)
        self.CreateStatusBar()
        self.refresh()
        self.title_box.SetFocus()

    def refresh(self, selected=None):
        self.rows = self.store.heads()
        self.ids = list(self.rows)
        counts = Counter(row["task"] for row in self.rows.values())
        labels = []
        for row in self.rows.values():
            prefix = "Conflicting version • " if counts[row["task"]] > 1 else ""
            labels.append(prefix + ("Completed • " if row["done"] else "Open • ") + row["title"])
        self.tasks.Set(labels)
        if labels:
            self.tasks.SetSelection(self.ids.index(selected) if selected in self.ids else 0)

    def capture(self, event):
        try:
            eid = self.store.write(self.title_box.GetValue())
        except ValueError as exc:
            self.SetStatusText(str(exc))
        else:
            self.title_box.Clear()
            self.refresh(eid)
            self.SetStatusText("Saved on this device")
        self.title_box.SetFocus()

    def edit(self, rename):
        idx = self.tasks.GetSelection()
        if idx == wx.NOT_FOUND:
            self.SetStatusText("Select a task")
            return
        parent = self.ids[idx]
        old = self.rows[parent]
        title, done = old["title"], old["done"]
        if rename:
            with wx.TextEntryDialog(self, "Task title", "Rename task", title) as dialog:
                if dialog.ShowModal() != wx.ID_OK:
                    self.tasks.SetFocus()
                    return
                title = dialog.GetValue()
        else:
            done = not done
        try:
            eid = self.store.write(title, done, old["task"], [parent])
        except ValueError as exc:
            self.SetStatusText(str(exc))
            self.tasks.SetFocus()
            return
        self.undo_item = (eid, old)
        self.refresh(eid)
        self.tasks.SetFocus()
        self.SetStatusText("Renamed" if rename else ("Completed" if done else "Reopened"))

    def toggle(self, event):
        self.edit(False)

    def rename(self, event):
        self.edit(True)

    def undo(self, event):
        if not self.undo_item or self.undo_item[0] not in self.rows:
            self.SetStatusText("No current edit to undo")
            return
        parent, old = self.undo_item
        eid = self.store.write(old["title"], old["done"], old["task"], [parent])
        self.undo_item = None
        self.refresh(eid)
        self.tasks.SetFocus()
        self.SetStatusText("Edit undone")

    def sync(self, event):
        index = self.tasks.GetSelection()
        selected = self.ids[index] if index != wx.NOT_FOUND else None
        try:
            self.store.sync()
        except Exception:
            self.SetStatusText("Sync failed. Local changes retained. Retry Sync.")
            return
        self.refresh(selected)
        self.tasks.SetFocus()
        conflicts = len({r["task"] for r in self.rows.values()}) < len(self.rows)
        self.SetStatusText("Synced. Conflicting versions retained." if conflicts else "Synced")

    def enroll(self, event):
        with wx.TextEntryDialog(
            self,
            "Copy into the local browser only. Fake data only.",
            "Development enrollment",
            self.store.enrollment(),
        ) as dialog:
            dialog.ShowModal()


if __name__ == "__main__":
    app = create_app()
    frame = Frame(Store(Path(os.environ.get("QUILL_CLIENT_DB", ".demo/desktop.db"))))
    frame.Show()
    app.MainLoop()
