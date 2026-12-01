"""Button rows built from tables keep their access keys apart (accessibility #3809).

GATE-14 reads literal ``label=`` arguments; a window whose buttons come from a
table of ``(label, handler, help)`` rows is invisible to it, which is how
Manage Favorites came to hand D and L out three times and the ACB schedule S
twice. This reads the string constants of those two windows directly.
"""

from __future__ import annotations

import ast
from collections import defaultdict
from pathlib import Path

import pytest

from quill.ui.menu_routes import mnemonic_of

ROOT = Path(__file__).resolve().parents[3] / "quill"

# (file, label constants that belong to a menu or to a state the button swaps to,
# so they never share a window with the row they replace)
_WINDOWS = [
    ("ui/radio/favorites_manager_dialog.py", {"&Favorites"}),
    ("ui/radio/calendar_dialog.py", {"Re&move Reminder", "Re&fresh the Schedule"}),
]


def _labels(path: Path, skip: set[str]) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            text = node.value
            if (
                "&" in text
                and "\t" not in text
                and "\n" not in text
                and len(text) < 50
                and text not in skip
                and not text.strip().startswith(("&&", "'&'"))
                and text != "&"
            ):
                found.append(text)
    return found


@pytest.mark.parametrize(("name", "skip"), _WINDOWS)
def test_no_two_controls_in_the_window_claim_one_key(name: str, skip: set[str]) -> None:
    owners: dict[str, list[str]] = defaultdict(list)
    for label in _labels(ROOT / name, skip):
        key = mnemonic_of(label)
        if key:
            owners[key].append(label)
    clashes = {key: labels for key, labels in owners.items() if len(set(labels)) > 1}
    assert not clashes, clashes


def test_the_stop_toggle_does_not_take_the_search_key() -> None:
    source = (ROOT / "core/radio/calendar_actions.py").read_text(encoding="utf-8")
    assert 'play_label = "S&top"' in source


def test_close_carries_no_access_key_in_the_schedule() -> None:
    source = (ROOT / "ui/radio/calendar_dialog.py").read_text(encoding="utf-8")
    assert "Cl&ose" not in source


def test_enter_on_the_chapter_list_jumps_instead_of_closing() -> None:
    """The hint says Enter jumps, but the dialog's default button is Close."""
    import wx

    from quill.ui.radio.chapter_list_dialog import ChapterListDialog
    from tests.wx_session import shared_wx_app

    shared_wx_app()
    jumped: list[int] = []
    frame = wx.Frame(None)
    try:
        dialog = ChapterListDialog(
            frame,
            chapters=[object(), object()],
            current_index=0,
            show_modal_dialog=lambda *_a, **_k: 0,
            announce=lambda _t: None,
            go_to_chapter=lambda i: jumped.append(i) or True,
        )
        dialog._list.SetSelection(1)
        event = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        event.SetKeyCode(wx.WXK_RETURN)
        dialog._on_list_key(event)
        assert jumped == [1]
        dialog.dialog.Destroy()
    finally:
        frame.Destroy()
