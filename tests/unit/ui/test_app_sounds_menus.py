"""Every QUILL app has App Sounds on Alt+Shift+M, built from its real menu bar.

The family rule this pins (ui/app_sounds): one item, one key, in every app --
because "make it stop" is reached for without thinking about which app is in
front. Built from the real frames rather than read from source, because a
label assembled from a keymap is only proven by the menu it ends up in.
"""

from __future__ import annotations

import collections
import importlib
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

_APPS = [
    ("quill.apps.radio", "RadioAppFrame"),
    ("quill.apps.podcasts", "PodcastsAppFrame"),
    ("quill.apps.player", "QuillMediaPlayerFrame"),
    ("quill.apps.studio", "StudioAppFrame"),
    ("quill.apps.weather", "WeatherAppFrame"),
    ("quill.apps.inkwell", "QuillInkwellFrame"),
    ("quill.apps.converter", "QuillConverterFrame"),
    ("quill.apps.transcribe", "QuillTranscribeFrame"),
]


def _walk(menu: object, path: str = ""):  # type: ignore[no-untyped-def]
    for item in menu.GetMenuItems():  # type: ignore[attr-defined]
        sub = item.GetSubMenu()
        label = item.GetItemLabel()
        if sub is not None:
            yield from _walk(sub, f"{path}{label}>")
        elif not item.IsSeparator():
            yield path, item


def _seed_radio_menu_profile(data_dir: Path) -> None:
    """Menus need the real catalog preference, not a live directory refresh."""
    from quill.core.paths import app_data_dir
    from quill.core.radio.history import load_history, save_history

    assert app_data_dir().resolve() == data_dir.resolve()
    history = load_history(data_dir)
    history.catalog_refresh_on_startup = False
    save_history(data_dir, history)
    assert not load_history(data_dir).catalog_refresh_on_startup


def test_radio_menu_profile_does_not_queue_startup_catalog(quill_data_dir: Path) -> None:
    from quill.core.radio.history import load_history
    from quill.ui.radio import catalog_ui

    manager = Mock()
    manager.submit.return_value = None  # record scheduling, never run network work
    history = load_history(quill_data_dir)
    assert history.catalog_refresh_on_startup
    catalog_ui.refresh_on_startup(SimpleNamespace(_radio_history=history, _task_manager=manager))
    assert manager.submit.call_args.args[0] == "radio-catalog-startup"

    _seed_radio_menu_profile(quill_data_dir)
    history = load_history(quill_data_dir)
    assert history.catalog_enabled  # leave actual catalog menu availability alone
    manager.reset_mock()
    catalog_ui.refresh_on_startup(SimpleNamespace(_radio_history=history, _task_manager=manager))
    manager.submit.assert_not_called()


@pytest.fixture
def menu_items(quill_data_dir, request, monkeypatch):  # type: ignore[no-untyped-def]
    module_name, class_name = request.param
    app = shared_wx_app()
    radio_menu = class_name == "RadioAppFrame"
    catalog_attempts: list[str] = []
    if radio_menu:
        _seed_radio_menu_profile(quill_data_dir)
        from quill.stability.task_manager import TaskManager

        submit = TaskManager.submit

        def check_submit(manager, name, *args, **kwargs):
            if name == "radio-catalog-startup":
                catalog_attempts.append(name)
                return None  # fail below, without contacting a directory
            return submit(manager, name, *args, **kwargs)

        monkeypatch.setattr(TaskManager, "submit", check_submit)
    frame_cls = getattr(importlib.import_module(module_name), class_name)
    shell = frame_cls()
    try:
        if radio_menu:
            assert not shell._radio_history.catalog_refresh_on_startup
        bar = shell.frame.GetMenuBar()
        items = []
        for index in range(bar.GetMenuCount()):
            title = bar.GetMenuLabel(index)
            items.extend((title, path, item) for path, item in _walk(bar.GetMenu(index)))
        yield class_name, items, shell
    finally:
        try:
            if radio_menu:
                from quill.ui.radio.startup_bootstrap import pause_radio_automatic

                # Invalidate deferred startup before closing the actual frame.
                # Unlike Destroy alone, close stops the catalog and task owner.
                watcher = shell._radio_wake_watcher
                pause_radio_automatic(shell)
                shell._radio_shutdown()
                if watcher is not None:
                    assert watcher._stop.is_set()
                    watcher._thread.join(2)
                    assert not watcher._thread.is_alive()
                assert not catalog_attempts, "menu-only Radio queued a live catalog refresh"
        finally:
            _stop_timers(request)
            from quill.ui.dialog_contract import set_transition_announcement_policy

            set_transition_announcement_policy(None)
            shell.frame.Destroy()
            del app


def _stop_timers(request) -> None:  # type: ignore[no-untyped-def]
    """Stop what the app started: these frames are built, not run, so their
    own close paths -- which stop every timer -- never happen. The registry is
    tests/conftest.py's, reached as the plugin it is."""
    for plugin in request.config.pluginmanager.get_plugins():
        watched = getattr(plugin, "_WATCHED_WX_TIMERS", None)
        if watched is None:
            continue
        for timer in list(watched):
            try:
                if timer.IsRunning():
                    timer.Stop()
            except Exception:  # noqa: BLE001 - a dead timer is a stopped one
                pass


@pytest.mark.machine_global
@pytest.mark.parametrize("menu_items", _APPS, indirect=True, ids=[name for _m, name in _APPS])
def test_app_sounds_is_on_alt_shift_m_and_claims_nothing_twice(menu_items) -> None:  # type: ignore[no-untyped-def]
    name, items, _shell = menu_items
    sounds = [
        item
        for _t, _p, item in items
        if item.GetItemLabelText().startswith("App Sounds")
        and "Play" not in item.GetItemLabelText()
    ]
    assert len(sounds) == 1, f"{name}: App Sounds appears {len(sounds)} times"
    assert sounds[0].GetItemLabel().endswith("\tAlt+Shift+M"), sounds[0].GetItemLabel()
    assert sounds[0].IsCheckable()
    keys = collections.Counter(
        item.GetItemLabel().split("\t", 1)[1].lower()
        for _t, _p, item in items
        if "\t" in item.GetItemLabel() and item.IsEnabled()
    )
    assert keys["alt+shift+m"] == 1, f"{name}: Alt+Shift+M claimed {keys['alt+shift+m']} times"
    # Its access letter is its own in the menu it lives in (GATE-14's rule, for
    # menus): a duplicate means one of the pair is never reached by its letter.
    home = next((title, path) for title, path, item in items if item is sounds[0])
    own = re.search(r"&(\w)", sounds[0].GetItemLabel().split("\t")[0])
    if own is None:
        return  # no letter at all, where every letter in the name was spent
    mine = own.group(1).lower()
    letters = [
        found.group(1).lower()
        for title, path, item in items
        if (title, path) == home
        and (found := re.search(r"&(\w)", item.GetItemLabel().split("\t")[0]))
    ]
    assert letters.count(mine) == 1, (
        f"{name} {home[0]}: '{mine}' is claimed {letters.count(mine)} times; "
        f"taken: {sorted(set(letters))}"
    )
