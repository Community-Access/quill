"""Drive the actual wx Sync button using disposable state from verify.py."""

import json
import sys
import time

import wx
from native import ConnectedStore, attach, create_app, create_window

store = ConnectedStore(sys.argv[1])
settings = json.load(sys.stdin)
attach(store, settings, settings["token"], settings["port"])
app = create_app()
frame = create_window(store)
frame.Show()
button = next(
    c
    for c in frame.GetChildren()[0].GetChildren()
    if isinstance(c, wx.Button) and c.GetLabel() == "&Sync"
)
button.SetFocus()
keyboard = wx.UIActionSimulator()
for step in range(12):
    wx.Yield()
    time.sleep(0.04)
    if step == 4:
        keyboard.Char(wx.WXK_SPACE)
assert frame.GetStatusBar().GetStatusText() == "Synced"
assert frame.tasks.HasFocus() and frame.tasks.GetCount() == 1
frame.Destroy()
store.db.close()
print("PASS actual wxGTK Sync activation and restored Inbox focus")
