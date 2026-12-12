"""Disposable GUI smoke run. Requires a desktop display. Pass a temporary DB path."""

import sys
import time
from pathlib import Path

import wx
from client import Store
from desktop import Frame, create_app

path = Path(sys.argv[1])
if path.exists():
    raise SystemExit("Use a fresh temporary database")
app = create_app()
store = Store(path)
frame = Frame(store)
frame.Show()
frame.Raise()
keyboard = wx.UIActionSimulator()


def settle():
    for _ in range(8):
        wx.Yield()
        time.sleep(0.025)


settle()
frame.title_box.SetFocus()
settle()
keyboard.Text(b"Fictional library book")
keyboard.Char(wx.WXK_RETURN)
settle()
assert frame.title_box.HasFocus() and frame.tasks.GetCount() == 1
for text, expected in [("&Complete or reopen", True), ("&Undo last edit", False)]:
    button = next(
        b
        for b in frame.GetChildren()[0].GetChildren()
        if isinstance(b, wx.Button) and b.GetLabel() == text
    )
    button.SetFocus()
    settle()
    keyboard.Char(wx.WXK_SPACE)
    settle()
    assert frame.tasks.HasFocus()
    assert list(store.heads().values())[0]["done"] is expected
assert store.db.execute("SELECT COUNT(*) FROM events WHERE pending=1").fetchone()[0] == 3
frame.Destroy()
store.db.close()
print("Native wx keyboard capture, completion, undo and focus passed.")
