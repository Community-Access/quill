"""GATE-WXID: no app runs wx out of window IDs (#4468, 2026-12-24).

QuillVille and Quill Weather both ended a session with "Out of window IDs.
Recommend shutting down application.": wx has one pool of about 30,000
automatic IDs per process, and rows that were kept for the life of the app --
by popups pinning them on the frame, and by menu bars replaced without being
destroyed -- used it up.

These tests count the real pool, not a stand-in: :func:`free_ids` reserves every
free ID until wx has none, notes how many that was and gives them all back.
Each app is built for real (``real_app_shell``: nothing reaches the machine),
then its bar is rebuilt and its tray menu opened again and again; the number of
free IDs must come back to where it was after the first time. Measured before
the fix: QuillVille kept 49 IDs a rebuild, 13 a Shift+F10 and 3 a tray menu;
Quill Weather 85 a rebuild.

The static half, run by ``platform_report``, is ``quill.tools.menu_id_lifetime_audit``.
"""

from __future__ import annotations

import gc
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace as NS
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from tests.unit.docs._app_menu_bar import real_app_shell  # noqa: E402

_ROUNDS = 25


def free_ids() -> int:
    """How many automatic IDs wx can still hand out, measured by taking them all."""
    _quiet = wx.LogNull()  # the last, failing reservation logs "Out of window IDs"
    taken = []
    while True:
        ref = wx.NewIdRef()
        if int(ref) == wx.ID_NONE or int(ref) >= 0:
            break
        taken.append(ref)
    return len(taken)


def _settle() -> None:
    """Let wx finish destroying top-level windows (deferred to idle time)."""
    for _ in range(3):
        wx.GetApp().ProcessPendingEvents()
        wx.Yield()


def _steady(step: Callable[[], None], rounds: int = _ROUNDS) -> int:
    """IDs each batch of *rounds* more runs of *step* keeps, after a first run.

    Two batches, and the smaller count: a leak keeps the same number in both,
    while something else in the process taking or giving back one ID once
    (a collection, a lazily made row) touches only one of them.
    """
    step()
    counts = []
    for _ in range(3):
        if counts:
            for _ in range(rounds):
                step()
        gc.collect()
        counts.append(free_ids())
    return max(0, min(counts[0] - counts[1], counts[1] - counts[2]))  # freed is not kept


# -- the helpers, against the real pool ------------------------------------------------- #


def test_the_pool_counter_counts(wx_session_app: Any) -> None:
    # Other tests share this wx app. Drain deferred window destruction and
    # collect unreachable wrappers before measuring its process-wide ID pool.
    # Reserving ~30,000 refs in free_ids() can otherwise trigger cyclic GC
    # partway through these exact measurements and release unrelated IDs.
    gc_was_enabled = gc.isenabled()
    gc.disable()
    try:
        _settle()
        gc.collect()
        _settle()
        gc.collect()
        before = free_ids()
        held = [wx.NewIdRef() for _ in range(7)]
        assert before - free_ids() == 7
        del held
        assert free_ids() == before
    finally:
        if gc_was_enabled:
            gc.enable()


def test_set_menu_bar_alone_strands_the_old_bar_and_replace_does_not(wx_session_app: Any) -> None:
    from quill.ui.menu_lifetime import replace_menu_bar

    frame = wx.Frame(None)
    fired: list[str] = []

    def bar(label: str) -> Any:
        menu_bar, menu = wx.MenuBar(), wx.Menu()
        for _ in range(10):
            item = menu.Append(wx.ID_ANY, label)
            frame.Bind(wx.EVT_MENU, lambda _e, said=label: fired.append(said), item)
        menu.AppendSubMenu(wx.Menu(), "Sub")
        menu_bar.Append(menu, "&File")
        return menu_bar

    try:
        # What every rebuild did: wx detaches the old bar and keeps all of it.
        assert _steady(lambda: frame.SetMenuBar(bar("old"))) > 0
        assert _steady(lambda: replace_menu_bar(frame, bar("new"))) == 0
        # And a retired row's binding went with it: a reused number answers
        # only the row that holds it now.
        rows = frame.GetMenuBar().GetMenu(0).GetMenuItems()
        frame.ProcessEvent(wx.CommandEvent(wx.wxEVT_MENU, rows[0].GetId()))
        assert fired == ["new"]
    finally:
        frame.Destroy()


def test_a_shell_generation_releases_the_bar_it_replaces(wx_session_app: Any) -> None:
    from quill.ui.app_shell import AppShellFrame

    calls: list[str] = []

    class Shell(AppShellFrame):
        def _build_menu_bar(self) -> None:
            menu_bar, menu = wx.MenuBar(), wx.Menu()
            kept, local = wx.NewIdRef(), wx.NewIdRef()  # one pinned, one only in a local
            self._keep_menu_ids(kept)
            for ref, name in ((kept, "kept"), (local, "local")):
                menu.Append(ref, name)
                self.frame.Bind(wx.EVT_MENU, lambda _e, said=name: calls.append(said), id=ref)
            menu_bar.Append(menu, "&Help")
            self.frame.SetMenuBar(menu_bar)

    shell = Shell.__new__(Shell)
    shell._menu_id_refs = []
    shell.frame = wx.Frame(None)
    try:
        assert _steady(shell._build_menu_bar, rounds=200) == 0
        for item in shell.frame.GetMenuBar().GetMenu(0).GetMenuItems():
            shell.frame.ProcessEvent(wx.CommandEvent(wx.wxEVT_MENU, item.GetId()))
        assert calls == ["kept", "local"]  # each once: no binding from an older bar
    finally:
        shell.frame.Destroy()


def test_a_window_built_per_use_gives_its_rows_back(wx_session_app: Any) -> None:
    from quill.ui.menu_lifetime import pin_window

    def open_and_close() -> None:
        frame = wx.Frame(None)
        pin_window(frame, *(wx.NewIdRef() for _ in range(5)))
        held.append(frame)  # the wrapper outlives the window, as a peer's often does
        frame.Destroy()
        _settle()

    held: list[Any] = []
    assert _steady(open_and_close) == 0


def test_a_destroyed_shell_frame_gives_its_ids_back(wx_session_app: Any) -> None:
    from quill.ui.app_shell import AppShellFrame
    from quill.ui.menu_lifetime import release_with_frame

    host = AppShellFrame.__new__(AppShellFrame)
    host._menu_id_refs = []
    host.frame = wx.Frame(None)
    release_with_frame(host)
    before = free_ids()
    host._keep_menu_ids(*(wx.NewIdRef() for _ in range(9)))
    assert before - free_ids() == 9
    host.frame.Destroy()
    _settle()
    assert host._menu_id_refs == []
    assert free_ids() >= before  # the nine, and the frame's own ID with them


# -- every app shell, built for real ------------------------------------------------- #

APPS = [
    ("quill.apps.quillville", "QuillVilleFrame", "_build_tray_menu"),
    ("quill.apps.weather", "WeatherAppFrame", "_build_weather_tray_menu"),
    ("quill.apps.radio", "RadioAppFrame", "_build_radio_tray_menu"),
    ("quill.apps.podcasts", "PodcastsAppFrame", "_build_podcast_tray_menu"),
    ("quill.apps.player", "QuillMediaPlayerFrame", "_build_tray_menu"),
    ("quill.apps.studio", "StudioAppFrame", "_build_tray_menu"),
    ("quill.apps.inkwell", "QuillInkwellFrame", "_build_tray_menu"),
    ("quill.apps.converter", "QuillConverterFrame", "_build_tray_menu"),
    ("quill.apps.transcribe", "QuillTranscribeFrame", "_build_tray_menu"),
]


@pytest.mark.parametrize(("module", "cls", "tray"), APPS, ids=[row[1] for row in APPS])
def test_rebuilding_the_bar_and_opening_the_tray_hold_no_more_ids(
    module: str,
    cls: str,
    tray: str,
    quill_data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    request: pytest.FixtureRequest,
) -> None:
    with real_app_shell(monkeypatch, request, module, cls) as shell:
        # A keymap edit, Simple and Advanced or a Quillin reload: the whole bar.
        assert _steady(shell._build_menu_bar, rounds=10) == 0, "each rebuild kept IDs"
        shell._tray_icon = NS(PopupMenu=lambda _menu: None)
        build_tray = getattr(shell, tray)
        assert _steady(lambda: shell._on_tray_right_click(build_tray)) == 0, "the tray kept IDs"
        shell._tray_icon = None


def test_quillville_context_menu_holds_no_more_ids(
    quill_data_dir: Path, monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> None:
    with real_app_shell(monkeypatch, request, "quill.apps.quillville", "QuillVilleFrame") as shell:
        monkeypatch.setattr(shell._list, "PopupMenu", lambda _menu: None)
        assert _steady(lambda: shell._on_list_context_menu(None)) == 0


def test_converter_queue_menu_holds_no_more_ids(
    quill_data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    request: pytest.FixtureRequest,
    tmp_path: Path,
) -> None:
    from quill.apps.converter_menu import show_queue_menu

    with real_app_shell(
        monkeypatch, request, "quill.apps.converter", "QuillConverterFrame"
    ) as shell:
        monkeypatch.setattr(shell, "_entries", [tmp_path / "a.wav"])
        monkeypatch.setattr(shell._list, "GetSelection", lambda: 0)
        monkeypatch.setattr(shell._list, "PopupMenu", lambda _menu: None)
        assert _steady(lambda: show_queue_menu(shell, wx)) == 0


def test_the_static_audit_is_clean() -> None:
    from quill.tools import menu_id_lifetime_audit as audit

    assert audit.popup_violations() == []
    assert audit.set_menu_bar_problems() == []
