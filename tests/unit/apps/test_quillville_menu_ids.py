"""QuillVille's popups keep their menu IDs only while they are open.

Found on launch day (2026-12-24): QuillVille said "Error: Out of window IDs.
Recommend shutting down application." when it exited. The context menu and the
tray menu pinned every row's ``wx.NewIdRef`` on the frame (``_keep_menu_ids``),
so each right-click kept 13 IDs and each tray menu 3, for as long as the
process ran, out of a pool of about 30,000 that a tray app never gives back.
A popup owns its IDs instead (``menu_lifetime.pin_menu``) and gives them back
when it is destroyed (``destroy_menu``).
"""

from __future__ import annotations

import gc
import sys
from types import SimpleNamespace

import pytest

from tests.unit.apps.test_quillville_app import (  # noqa: F401 - the fixtures, by name
    _select,
    harness,
    make_frame,
    world,
)

wx = pytest.importorskip("wx")

from quill.apps.quillville_menus import build_context_menu, build_tray_menu  # noqa: E402
from quill.ui.menu_lifetime import destroy_menu  # noqa: E402


def _held(frame) -> int:
    return len(getattr(frame, "_menu_id_refs", []))


def _free_ids() -> frozenset[int]:
    """Which IDs the pool can still give: take them all, then give them back.

    Silently: running out logs "Out of window IDs", and wx's GUI log keeps
    that until the app ends and then shows it in a box -- which is why
    QuillVille's users met the error only when they closed it.
    """
    held = []
    with wx.LogNull():
        while len(held) < 40000:
            ref = wx.NewIdRef()
            if int(ref) >= 0 or int(ref) == wx.ID_NONE:
                break
            held.append(ref)
    return frozenset(int(ref) for ref in held)


def _settled_free_ids() -> frozenset[int]:
    """Snapshot the process pool after earlier tests' deferred destruction.

    Like GATE-WXID's _settle, pump pending events and idle destruction; Python
    cycles may also still own WindowIDRefs until collected. Do this on both
    sides of the measurement, not just after building 200 popups.
    """
    for _ in range(3):
        gc.collect()
        wx.GetApp().ProcessPendingEvents()
        wx.Yield()
    gc.collect()
    return _free_ids()


def _retire_popup(menu, reserved: set[int]) -> None:
    # Keep only integers: holding the WindowIDRefs in this test would itself
    # prevent the popup's IDs from becoming free.
    assert menu._quill_menu_refs
    reserved.update(int(ref) for ref in menu._quill_menu_refs)
    destroy_menu(menu)
    assert not menu._quill_menu_refs


def test_the_snapshot_drains_earlier_pending_releases(monkeypatch) -> None:
    """An unrelated queued release must finish before the first pool count."""
    free = {-100, -101}
    released = {-102, -103}
    app = SimpleNamespace(ProcessPendingEvents=lambda: free.update(released))
    module = sys.modules[__name__]
    monkeypatch.setattr(module, "wx", SimpleNamespace(GetApp=lambda: app, Yield=lambda: None))
    monkeypatch.setattr(module, "_free_ids", lambda: frozenset(free))
    # The old raw snapshot missed the other test's still-reserved IDs, so a
    # later identical popup batch could report more free IDs without a leak.
    assert _free_ids() == {-100, -101}
    assert _settled_free_ids() == {-100, -101, -102, -103}
    assert _settled_free_ids() == {-100, -101, -102, -103}


def test_recording_popup_ids_does_not_keep_the_reservations() -> None:
    """Use the real menu lifetime destroy helper and observe owner ordering."""
    destroyed = []
    menu = SimpleNamespace(_quill_menu_refs=[-100, -101], GetMenuItems=lambda: [])
    menu.Destroy = lambda: destroyed.append(tuple(menu._quill_menu_refs))
    reserved: set[int] = set()
    _retire_popup(menu, reserved)
    assert destroyed == [(-100, -101)]  # destroy happens with reservations held
    assert reserved == {-100, -101}
    assert menu._quill_menu_refs == []


def test_the_context_menu_gives_its_ids_back(make_frame, world) -> None:  # noqa: F811 - fixtures
    frame = make_frame(world)
    _select(frame, "studio")
    free = _settled_free_ids()
    before = _held(frame)
    reserved: set[int] = set()
    for _ in range(200):
        _retire_popup(build_context_menu(frame, frame.selected_row()), reserved)
    after = _settled_free_ids()
    assert _held(frame) == before
    assert reserved <= after  # every actual popup reservation is free again
    assert after == free  # exact global pool, not merely "no decrease"


def test_the_tray_menu_gives_its_ids_back(make_frame, world) -> None:  # noqa: F811 - fixtures
    frame = make_frame(world)
    free = _settled_free_ids()
    before = _held(frame)
    reserved: set[int] = set()
    for _ in range(200):
        menu = wx.Menu()
        build_tray_menu(frame, menu)
        _retire_popup(menu, reserved)
    after = _settled_free_ids()
    assert _held(frame) == before
    assert reserved <= after
    assert after == free
