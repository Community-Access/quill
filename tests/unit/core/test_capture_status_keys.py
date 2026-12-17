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


def test_numeric_keypad_arrows_home_and_end_move_too():
    """With Num Lock off the keypad sends its own codes; they must not fall through."""
    bar = WorkbenchStatusBar.__new__(WorkbenchStatusBar)
    bar._wx = SimpleNamespace(
        WXK_LEFT=1, WXK_UP=2, WXK_RIGHT=3, WXK_DOWN=4, WXK_HOME=5, WXK_END=6,
        WXK_NUMPAD_LEFT=21, WXK_NUMPAD_UP=22, WXK_NUMPAD_RIGHT=23, WXK_NUMPAD_DOWN=24,
        WXK_NUMPAD_HOME=25, WXK_NUMPAD_END=26, WXK_ESCAPE=7, WXK_RETURN=8,
        WXK_NUMPAD_ENTER=9, WXK_SPACE=10, WXK_TAB=11, WXK_F10=13,
    )  # fmt: skip
    calls = []
    bar._move = lambda cell, amount, end=False: calls.append((amount, end))
    cell = StatusCell("saved", "Saved", lambda: "Lessons", "Where files go")
    for code in (21, 22, 23, 24, 25, 26):
        event = _key(code)
        bar._on_key(event, cell)
        assert event.calls == []  # handled, never handed on to Windows navigation
    assert calls == [(-1, False), (-1, False), (1, False), (1, False), (None, False), (None, True)]


def test_the_cells_take_their_own_arrow_keys(wx_session_app):
    """On wxMSW an arrow in a TAB_TRAVERSAL panel is navigation before EVT_KEY_DOWN:
    without WANTS_CHARS, Right on the last cell left the bar for the app."""
    import wx

    frame = wx.Frame(None)
    try:
        bar = WorkbenchStatusBar(
            frame,
            frame,
            (StatusCell("a", "A", lambda: "one", "help"), StatusCell("b", "B", lambda: "two", "h")),
            copy_text=lambda _text: None,
            show_help=lambda _cell: None,
        )
        for button in bar._buttons.values():
            assert button.GetWindowStyleFlag() & wx.WANTS_CHARS
    finally:
        frame.Destroy()


def test_every_status_bar_gives_its_cells_their_own_arrow_keys():
    """The family's status bars all build cells as buttons in a TAB_TRAVERSAL panel;
    each must ask for WANTS_CHARS, or an arrow on the first or last cell leaves the bar."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[3] / "quill" / "ui"
    bars = [
        "workbench_status_bar.py",
        "status_bar_role.py",
        "radio/status_bar.py",
        "podcasts/status_bar.py",
        "weather/status_bar.py",
        "audio_studio/status_bar.py",
    ]
    for name in bars:
        assert "wx.BU_EXACTFIT | wx.WANTS_CHARS" in (root / name).read_text(encoding="utf-8"), name
    assert "make_status_cell(self," in (root / "main_frame_statusbar.py").read_text(
        encoding="utf-8"
    )
