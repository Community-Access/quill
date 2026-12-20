"""Source-contract test for the Copy Tray slot-search dialog (#330).

The live ``wx.Dialog`` is not runtime-instantiated in tests; the repo validates
dialog wiring through source contracts (see ``test_session_browser.py``).
"""

from __future__ import annotations

from pathlib import Path

SOURCE = (
    Path(__file__).resolve().parents[3] / "quill" / "ui" / "main_frame_copy_tray.py"
).read_text(encoding="utf-8")


def test_search_dialog_accepts_announce_fn() -> None:
    assert "announce_fn: Callable[[str], None] | None = None" in SOURCE
    assert "self._announce_fn = announce_fn" in SOURCE


def test_search_dialog_announces_selection_change() -> None:
    assert "self._results.SetSelection(0)" in SOURCE
    assert "self._announce_fn(labels[0])" in SOURCE


def test_search_tray_slots_passes_announce_fn() -> None:
    assert "_TraySearchDialog(self.frame, tray, announce_fn=self._announce)" in SOURCE


def test_open_copy_tray_passes_announce_cb() -> None:
    assert "announce_cb=self._announce" in SOURCE


def test_tray_slot_accelerators_cover_all_twelve_slots() -> None:
    # &1-&9, then the recent-files convention 1&0 for slot ten; 11-12 have no
    # mnemonic ("&10" would collide with slot 1 on "1").
    from quill.ui.main_frame_menu import _tray_slot_accel

    assert [_tray_slot_accel(n) for n in range(1, 13)] == [
        "&1",
        "&2",
        "&3",
        "&4",
        "&5",
        "&6",
        "&7",
        "&8",
        "&9",
        "1&0",
        "11",
        "12",
    ]


def test_search_dialog_cancel_has_no_access_key() -> None:
    """#4690 row 24: Cancel keeps Escape, and claims no mnemonic (Paste/Search own theirs)."""
    import inspect

    from quill.ui import main_frame_copy_tray as module

    source = inspect.getsource(module._TraySearchDialog.__init__)
    assert 'wx.ID_CANCEL, "Cancel")' in source
    assert "&Cancel" not in source
