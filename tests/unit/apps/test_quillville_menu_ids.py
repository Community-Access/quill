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


def _free_ids() -> int:
    """How many IDs the pool can still give: take them all, then give them back.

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
    return len(held)


def test_the_context_menu_gives_its_ids_back(make_frame, world) -> None:  # noqa: F811 - fixtures
    frame = make_frame(world)
    _select(frame, "studio")
    before, free = _held(frame), _free_ids()
    for _ in range(200):
        menu = build_context_menu(frame, frame.selected_row())
        assert menu._quill_menu_refs  # the open popup holds them
        destroy_menu(menu)
    assert _held(frame) == before
    assert _free_ids() == free


def test_the_tray_menu_gives_its_ids_back(make_frame, world) -> None:  # noqa: F811 - fixtures
    frame = make_frame(world)
    before, free = _held(frame), _free_ids()
    for _ in range(200):
        menu = wx.Menu()
        build_tray_menu(frame, menu)
        destroy_menu(menu)
    assert _held(frame) == before
    assert _free_ids() == free
