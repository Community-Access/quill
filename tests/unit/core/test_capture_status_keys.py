from types import SimpleNamespace

from quill.ui.workbench_status_bar import StatusCell, WorkbenchStatusBar


def _key(code, *, shift=False):
    event = SimpleNamespace(calls=[])
    event.GetKeyCode = lambda: code
    event.ShiftDown = lambda: shift
    event.Skip = lambda: event.calls.append("skip")
    return event


def test_status_menu_and_return_work_with_keyboard():
    bar = WorkbenchStatusBar.__new__(WorkbenchStatusBar)
    bar._wx = SimpleNamespace(
        WXK_LEFT=1,
        WXK_UP=2,
        WXK_RIGHT=3,
        WXK_DOWN=4,
        WXK_HOME=5,
        WXK_END=6,
        WXK_ESCAPE=7,
        WXK_RETURN=8,
        WXK_NUMPAD_ENTER=9,
        WXK_SPACE=10,
        WXK_TAB=11,
        WXK_MENU=12,
        WXK_F10=13,
        WXK_WINDOWS_MENU=14,
    )
    calls = []
    bar.show_menu = lambda cell: calls.append(("menu", cell.key))
    bar.leave = lambda: calls.append("back")
    bar._move = lambda cell, amount: calls.append(("arrows", cell.key, amount))
    cell = StatusCell("privacy", "Privacy", lambda: "Screen hidden", "Review privacy")
    bar._on_key(_key(12), cell)
    bar._on_key(_key(13, shift=True), cell)
    bar._on_key(_key(14), cell)
    bar._on_key(_key(3), cell)
    bar._on_key(_key(7), cell)
    unmatched = _key(13)
    bar._on_key(unmatched, cell)
    assert calls == [
        ("menu", "privacy"),
        ("menu", "privacy"),
        ("menu", "privacy"),
        ("arrows", "privacy", 1),
        "back",
    ]
    assert unmatched.calls == ["skip"]


def test_status_field_keeps_own_actions_then_copy_and_help():
    bar = WorkbenchStatusBar.__new__(WorkbenchStatusBar)
    calls = []
    bar._copy_text = lambda text: calls.append(("copy", text))
    bar._show_help = lambda cell: calls.append(("help", cell.key))
    cell = StatusCell(
        "privacy",
        "Privacy",
        lambda: "Screen hidden",
        "Review privacy",
        menu=lambda: (("Show screen", lambda: calls.append("show")),),
    )
    rows = bar.menu_rows(cell)
    assert [title for title, _ in rows] == ["Show screen", "Copy", "Help for This Cell"]
    for _, action in rows:
        action()
    assert calls == ["show", ("copy", "Privacy, Screen hidden"), ("help", "privacy")]
