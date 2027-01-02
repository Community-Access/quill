"""Lifetime and dispatch under rapid menu replacement (#4468).

Use production builders with a 1024-ID recycler. A numeric cursor alone is
misleading: some wx builds advance it even after all references die. Here a
released number is available to the very next allocation. The controls record
only integers as native event dispatch does. No display or network is needed.
"""

from __future__ import annotations

import heapq
import weakref
from types import SimpleNamespace as NS

import pytest
import wx

from quill.apps.inkwell import QuillInkwellFrame
from quill.apps.podcasts import PodcastsAppFrame
from quill.apps.radio import RadioAppFrame
from quill.apps.weather import WeatherAppFrame
from quill.core.app_keymaps import APP_KEYMAPS
from quill.core.weather.models import CurrentConditions, WeatherLocation, WeatherReport
from quill.core.weather.settings import WeatherSettings
from quill.ui.window_menu import WindowManager
from tests.wx_session import patch_call_after

POOL_SIZE = 1024


def nop(*args, **kwargs):
    pass


class Id:
    def __init__(self, value):
        self.value = value

    def __int__(self):
        return self.value


class Pool:
    def __init__(self):
        # 1024, not 512 (2026-12-22): Cast's complete bar holds about 280 IDs
        # once Arrange gained its menu-only rows and My Commands, and replacing
        # the bar briefly holds two generations. The leak check is that every
        # sample in bound() stays constant; the pool only has to fit the peak.
        self.free = list(range(10000, 10000 + POOL_SIZE))
        self.live = set()
        self.peak = 0
        self.popups = 0

    def reserve(self):
        assert self.free, "Window IDs exhausted"
        value = heapq.heappop(self.free)
        self.live.add(value)
        self.peak = max(self.peak, len(self.live))
        ref = Id(value)
        weakref.finalize(ref, self.release, value)
        return ref

    def release(self, value):
        self.live.remove(value)
        heapq.heappush(self.free, value)

    def check(self, menu):
        assert not menu.destroyed
        for (_event, key), handlers in menu.handlers.items():
            if key != wx.ID_ANY:
                assert key in self.live, f"Handler for unreserved id {key}"
                assert len(handlers) == 1, (
                    f"Multiple handlers for {key}: "
                    f"{[(h.__code__.co_filename, h.__code__.co_firstlineno) for h in handlers]}"
                )
        for row in menu.rows:
            key = row.GetId()
            if key >= 10000:
                assert key in self.live, f"Unreserved row {row.GetItemLabel()}"
        for child in menu.children:
            self.check(child)

    def popup(self, menu):
        self.popups += 1
        self.check(menu)


class Row:
    """One wx.MenuItem. It points at its menu weakly, so dropping the menu frees the ids."""

    def __init__(self, key, auto, label, menu):
        self.key, self.auto, self.label = key, auto, label
        self.home = weakref.ref(menu)
        self.child = None

    def GetItemLabel(self):
        return self.label

    def GetItemLabelText(self):
        return self.label.replace("&", "").split("\t")[0]

    def SetItemLabel(self, text):
        self.label = text

    def GetHelp(self):
        return ""

    def GetId(self):
        return self.key

    def IsSeparator(self):
        return not self.label

    def GetSubMenu(self):
        return self.child

    def GetMenu(self):
        return self.home()

    Check = Enable = SetHelp = nop


class Menu:
    """Minimal wx menu or frame event table, with numeric dispatch and real teardown."""

    def __init__(self):
        self.rows = []
        self.children = []
        self.handlers = {}
        self.destroyed = False
        self.bar = None

    def Append(self, item, label="", *args, **kwargs):
        # ID_ANY menu items own their automatically assigned native IDs.
        if isinstance(item, Row):  # a row Remove() gave back, as wx lets one be moved
            return self._take(item)
        auto = wx.NewIdRef() if item == wx.ID_ANY else None
        key = int(auto or item)
        row = Row(key, auto, label, self)
        self.rows.append(row)
        return row

    def _take(self, row):
        row.home = weakref.ref(self)
        self.rows.append(row)
        if row.child is not None:
            self.children.append(row.child)
        return row

    def Remove(self, row):
        self.rows.remove(row)
        if row.child is not None:
            self.children.remove(row.child)
        row.home = nop
        return row

    AppendCheckItem = AppendRadioItem = Append

    def AppendSubMenu(self, child, label, *args, **kw):
        self.children.append(child)
        row = self.Append(wx.ID_ANY, label)
        row.child = child
        return row

    def Insert(self, position, item, label, child):
        self.children.append(child)
        row = self.Append(item, label)
        row.child = child
        self.rows.insert(position, self.rows.pop())
        return row

    def AppendSeparator(self):
        self.Append(wx.ID_ANY, "")

    def GetMenuItems(self):
        return self.rows

    def GetMenuItemCount(self):
        return len(self.rows)

    InsertSeparator = Check = Enable = SetAcceleratorTable = nop

    def FindItemById(self, key):
        return next((i for i in self.rows if i.GetId() == int(key)), None)

    def Bind(self, event, fn, source=None, *, id=-1):
        key = source.GetId() if source is not None else int(id)
        self.handlers.setdefault((event, key), []).append(fn)

    def Unbind(self, event, *, id=-1, handler=None):
        key = (event, int(id))
        if handler is None:
            return bool(self.handlers.pop(key, None))
        handlers = self.handlers.get(key, [])
        if handler not in handlers:
            return False
        handlers.remove(handler)
        if not handlers:
            del self.handlers[key]
        return True

    def Delete(self, item):
        # wx takes either the row or its id.
        if isinstance(item, int):
            item = next(row for row in self.rows if row.GetId() == item)
        self.rows.remove(item)
        if item.child is not None:
            self.children.remove(item.child)
            item.child.Destroy()

    def GetTitle(self):
        return "Test"

    def GetId(self):
        return 27

    def GetMenuBar(self):
        return self.bar

    def SetMenuBar(self, bar):
        self.bar = bar

    def Destroy(self):
        assert not self.destroyed
        for child in self.children:
            child.Destroy()
        self.children.clear()
        self.handlers.clear()
        self.rows.clear()
        self.destroyed = True

    def IsShown(self):
        return True

    def IsActive(self):
        return False


class Bar:
    def __init__(self):
        self.entries = []

    def Append(self, menu, title):
        self.entries.append((title, menu))

    def Insert(self, pos, menu, title):
        self.entries.insert(pos, (title, menu))

    def GetMenuLabel(self, index):
        return self.entries[index][0]

    def GetMenuCount(self):
        return len(self.entries)

    def GetMenu(self, index):
        return self.entries[index][1]

    def Remove(self, index):
        return self.entries.pop(index)[1]

    def Destroy(self):
        for _, menu in self.entries:
            menu.Destroy()
        self.entries.clear()


class Box:
    text = ""

    def GetSelection(self):
        return 0

    def SetValue(self, value):
        self.text = value

    def GetValue(self):
        return self.text

    def GetLastPosition(self):
        return len(self.text)

    def GetInsertionPoint(self):
        return 0

    SetInsertionPoint = ShowPosition = nop


def host_for(cls, probe):
    host = cls.__new__(cls)
    host._wx = wx
    host._safe_mode = False
    host._menu_id_refs = []
    host._tray_icon = NS(PopupMenu=probe.popup)
    host.frame = Menu()
    host._announce = nop
    host._app_area_enabled = lambda area: True
    host.keymap = {}
    return host


def weather(probe, monkeypatch):
    from quill.ui.weather import home_context

    host = host_for(WeatherAppFrame, probe)
    host._weather_monitoring_active = lambda: True
    host.weather_place_label_states = lambda: [("Home", True), ("Work", False)]
    host._home_choice = Box()
    host._home_view = Box()
    host._home_report = Box()
    host._home_views = [("current", "Current")]
    host._home_alert_button = NS(IsShown=lambda: False, Hide=nop)
    host._home_request = 0
    host._home_result = host._home_checked = host._home_revision_previous = None
    host._home_text_place = ""
    host._home_text_is_report = False
    host._home_alert_ids = ()
    settings = WeatherSettings()
    host._home_settings = lambda: settings
    place = WeatherLocation(display_name="Home", latitude=30.0, longitude=-100.0)
    host._home_places = [place]
    host._home_store = lambda: NS(primary=lambda: place)
    host._weather_data_dir = lambda: None
    host._refresh_weather_status_cells = nop
    monkeypatch.setattr(home_context, "probe", nop)
    report = WeatherReport(
        location=place, current=CurrentConditions(temperature_f=70.0, text_description="Sunny")
    )

    def submit(name, work, on_success, **kw):
        assert name == "weather-home"
        on_success(name, report)

    host._task_manager = NS(submit=submit)
    host._append_places_menu(Bar())
    return host


def radio(probe):
    host = host_for(RadioAppFrame, probe)
    host._radio_favorites = NS(favorites=[1], find=lambda key: None)
    from quill.core.radio.history import RadioHistory

    host._radio_history = RadioHistory()
    host._radio_history.stations = [
        NS(station_uuid=str(i), display_name=f"Station {i}") for i in range(3)
    ]
    host._radio_playing_job_id = lambda: None
    host._radio_recorder = NS(active_count=2)
    host._favorites_tree = NS(PopupMenu=probe.popup)
    host._selected_tree_data = lambda: ("folder", "Jazz")
    host._radio_controller = NS(state=NS(station=None, state=None, status_text="Stopped"))
    host._recent_submenu = Menu()
    host._selected_favorite = lambda: None
    host._favorite_marks_set = lambda: set()
    return host


def cast(probe):
    host = host_for(PodcastsAppFrame, probe)
    host._podcast_history = NS(
        resume_on_launch=False,
        episodes=[NS(episode_title="One", show_title="Test")],
        hide_caught_up=False,
        episode_filter="all",
        menu_mode="advanced",
        show_status_bar=True,
    )
    host._podcast_library = NS(
        settings=NS(
            places_layout="",
            episode_sort_mode="newest",
            show_sort_mode="title",
            default_launch_view="",
            view_names={},
        ),
        extra_settings={},
        find_show=lambda _show_id: None,
    )
    host._windows = WindowManager(wx)
    host._save_podcast_history = nop
    host._ai_gated_label = lambda name, label: label
    host._quillin_menu_items = [("test.command", "Quillin")]
    host.commands = NS(try_register=nop)
    host.features = NS(is_enabled=lambda key: key == "future.quillins_menu")
    host._cast_area_enabled = lambda area: True
    host.keymap = dict(APP_KEYMAPS["cast"])
    return host


def inkwell(probe):
    host = host_for(QuillInkwellFrame, probe)
    host._settings = NS(expansion_enabled=True)
    return host


@pytest.fixture
def pool(monkeypatch):
    p = Pool()
    monkeypatch.setattr(wx, "Menu", Menu)
    monkeypatch.setattr(wx, "MenuBar", Bar)
    monkeypatch.setattr(wx, "NewIdRef", p.reserve)
    patch_call_after(monkeypatch)
    monkeypatch.setattr(wx, "CallLater", nop)
    monkeypatch.setattr(wx, "AcceleratorTable", nop)
    monkeypatch.setattr(wx, "AcceleratorEntry", nop)
    monkeypatch.setattr(
        "quill.platform.windows.radio_startup.is_launch_at_startup_enabled", lambda: False
    )
    monkeypatch.setattr("quill.ui.support_menu.unread_notices", lambda: 0)
    monkeypatch.setattr("quill.ui.app_sounds.sounds_on", lambda host: False)
    return p


def radio_bar(pool):
    host = radio(pool)
    host.keymap = dict(APP_KEYMAPS["radio"])
    host._windows = WindowManager(wx)
    host._quillin_menu_items = [("test.command", "Quillin")]
    host.commands = NS(try_register=nop)
    host.features = NS(is_enabled=lambda key: key == "future.quillins_menu")
    host._ai_gated_label = lambda name, label: label
    return host


def bound(pool, host, step):
    """After warmup, the next available ID and all handler counts stay constant."""
    initial = None
    for _ in range(1000):
        step()
        pool.check(host.frame)
        if host.frame.bar:
            for _, menu in host.frame.bar.entries:
                pool.check(menu)
        sample = len(pool.live), int(wx.NewIdRef()), sum(map(len, host.frame.handlers.values()))
        if initial is None:
            initial = sample
        assert sample == initial
    assert pool.peak < POOL_SIZE


def test_weather_timer_f5_places_and_watched_tray(pool, monkeypatch):
    host = weather(pool, monkeypatch)

    def update():
        host._home_on_timer()
        host.home_refresh(say_place=False)
        host._home_rebuild_place_rows()
        host._on_tray_right_click(host._build_weather_tray_menu)

    bound(pool, host, update)
    assert host._home_request == 2000 and host._home_report.text and host._home_result
    assert pool.popups == 1000
    pool.check(host._places_menu)


def test_inkwell_tray(pool):
    host = inkwell(pool)
    bound(pool, host, lambda: host._on_tray_right_click(host._build_tray_menu))
    assert pool.popups == 1000 and not pool.live


def test_radio_recent_favorites_and_tray(pool):
    host = radio(pool)
    recent = host._recent_submenu
    # A station row with no favorite behind it opens no menu at all, so the
    # station branch needs a real favorite (with its arrangement) to pop up.
    host._radio_favorites.presentation = NS(rows=NS(pinned=set()), hidden=set())
    from quill.core.radio.favorites import FavoriteStation
    from quill.core.radio.models import RadioStation

    favorite = FavoriteStation(RadioStation("One", "https://radio.example/one", station_uuid="One"))
    host._selected_favorite = lambda: favorite

    def update():
        host._rebuild_recent_submenu()
        host._selected_tree_data = lambda: ("folder", "Jazz")
        host._on_favorites_context_menu(None)
        host._selected_tree_data = lambda: ("station", "One")
        host._on_favorites_context_menu(None)
        host._on_tray_right_click(host._build_radio_tray_menu)
        assert host._recent_submenu is recent
        assert len(recent.handlers) == 3
        pool.check(recent)

    bound(pool, host, update)
    assert pool.popups == 3000 and len(pool.live) == 3
    host._radio_history.stations.clear()
    host._rebuild_recent_submenu()
    assert not recent.handlers


def test_cast_tray_and_library_tree(pool):
    host = cast(pool)
    # Include the selected podcast's Arrange submenu in every lifetime check.
    host._shows_tree = NS(
        PopupMenu=pool.popup,
        GetSelection=lambda: NS(IsOk=lambda: True),
        GetItemData=lambda _item: ("show", "s1"),
    )
    host._library_find_active = lambda: False
    host._library_context_entries = lambda: [("&Play", nop), ("", nop), ("&Download", nop)]

    def update():
        host._on_tray_right_click(host._build_podcast_tray_menu)
        host._on_library_context_menu(None)

    bound(pool, host, update)
    assert pool.popups == 2000


@pytest.mark.timeout(150)  # two thousand whole menu bars, for each of the two apps
@pytest.mark.parametrize("build", [radio_bar, cast])
def test_replacing_complete_bar_releases_only_the_old_generation(pool, build):
    host = build(pool)
    calls = []
    host._app_host = NS(run_command=calls.append)

    def update():
        if build is cast:
            host._toggle_advanced_menus()
            host._toggle_advanced_menus()
        else:
            # Replacing bars intentionally overlap. Check the same generation
            # after each pair, just as after returning from Simple to Advanced.
            host._reload_quillins_menu()
            pool.check(host.frame)
            host._reload_quillins_menu()

    bound(pool, host, update)

    def every_row(menu):
        for row in menu.rows:
            yield row
            if row.GetSubMenu() is not None:  # Cast keeps Quillins in a Tools submenu
                yield from every_row(row.GetSubMenu())

    labels = {
        row.GetItemLabel(): row.GetId()
        for _, menu in host.frame.bar.entries
        for row in every_row(menu)
    }
    host.frame.handlers[wx.EVT_MENU, labels["Quillin"]][0](None)
    assert calls == ["test.command"]


def test_radio_ai_commands_keep_their_bindings_across_full_bar_rebuilds(pool):
    host = radio_bar(pool)
    calls = []
    commands = (
        ("radio.ask_quill_radio", "cmd_ai_chat_key"),
        ("tools.hosted_ai_which", "cmd_ai_which"),
        ("tools.hosted_ai_choose", "cmd_ai_choose"),
    )
    for command, handler in commands:
        setattr(host, handler, lambda command=command: calls.append(command))

    registered = {}
    host.commands.try_register = lambda command, _label, handler, binding=None, **_kw: (
        registered.update({command: (handler, binding)})
    )
    host._register_radio_ai_commands()
    assert [registered[command][1] for command, _ in commands] == [
        "Ctrl+Shift+8",
        "Ctrl+F8",
        "Ctrl+Shift+F8",
    ]

    labels = {
        "radio.ask_quill_radio": "&Ask...\tCtrl+Shift+8",
        "tools.hosted_ai_which": "&Which AI Am I Using\tCtrl+F8",
        "tools.hosted_ai_choose": "&Choose Your AI...\tCtrl+Shift+F8",
    }

    def all_rows(menu):
        yield from menu.rows
        for child in menu.children:
            yield from all_rows(child)

    previous = set()
    for _ in range(4):
        host._build_menu_bar()
        rows = {
            row.GetItemLabel(): row.GetId()
            for _, menu in host.frame.bar.entries
            for row in all_rows(menu)
        }
        current = set()
        for command, _handler in commands:
            key = rows[labels[command]]
            current.add(key)
            handlers = host.frame.handlers[wx.EVT_MENU, key]
            assert len(handlers) == 1
            handlers[0](None)  # same wx event for a menu selection or accelerator
        assert not previous & current
        assert all((wx.EVT_MENU, key) not in host.frame.handlers for key in previous)
        previous = current
        pool.check(host.frame)
    # The registry is independent of menu-bar generations and keeps each
    # keyboard/palette handler as well.
    for command, _ in commands:
        registered[command][0]()
    assert calls == [command for command, _ in commands] * 5


def test_popup_error_destroys_menu_and_releases_reservations(pool):
    host = inkwell(pool)

    def broken(menu):
        pool.check(menu)
        raise RuntimeError("popup failed")

    host._tray_icon = NS(PopupMenu=broken)
    with pytest.raises(RuntimeError, match="popup failed"):
        host._on_tray_right_click(host._build_tray_menu)
    assert not pool.live


def test_one_command_survives_failed_build_and_number_reuse(pool):
    """An old 'About' binding must never fire for a newly allocated row."""
    from quill.ui.app_shell import AppShellFrame
    from quill.ui.menu_lifetime import rebuilt_menu_bar

    host = host_for(AppShellFrame, pool)
    host._windows = NS(_window_menus={"frame": "old"}, _window_targets={"frame": {1: "old"}})
    calls = []
    fixed = wx.NewIdRef()
    host._keep_menu_ids(fixed)
    host.frame.Bind(wx.EVT_MENU, lambda _: calls.append("fixed"), id=fixed)
    fixed_id = int(fixed)
    del fixed
    wanted = "About"

    @rebuilt_menu_bar
    def build(host):
        key = wx.NewIdRef()
        host.frame.Bind(wx.EVT_MENU, lambda _, name=wanted: calls.append(name), id=key)
        host._station_menu = wanted
        if wanted == "fail":
            host._windows._window_menus["frame"] = "new"
            host._windows._window_targets["frame"] = {2: "new"}
            raise ValueError("cancel before replacement")
        host._keep_menu_ids(key)
        menu = Menu()
        menu.Append(key, wanted)
        bar = Bar()
        bar.Append(menu, "Help")
        host.frame.SetMenuBar(bar)

    build(host)
    about = host.frame.bar.GetMenu(0).rows[0].GetId()
    wanted = "fail"
    with pytest.raises(ValueError, match="cancel before replacement"):
        build(host)
    assert host._station_menu == "About"
    assert host._windows._window_menus == {"frame": "old"}
    assert host._windows._window_targets == {"frame": {1: "old"}}
    assert pool.live == {fixed_id, about}
    assert len(host.frame.handlers) == 2
    host.frame.handlers[wx.EVT_MENU, about][0](None)
    wanted = "Recent"
    build(host)
    assert (wx.EVT_MENU, about) not in host.frame.handlers
    wanted = "Download"
    build(host)
    assert host.frame.bar.GetMenu(0).rows[0].GetId() == about
    host.frame.handlers[wx.EVT_MENU, about][0](None)
    host.frame.handlers[wx.EVT_MENU, fixed_id][0](None)
    assert calls == ["About", "Download", "fixed"]


def test_native_bar_replacement_and_dispatch(wx_session_app):
    """Exercise actual MSW menu ownership rather than the recycler stub."""
    import gc

    from quill.ui.app_shell import AppShellFrame
    from quill.ui.menu_lifetime import pin_menu, rebuilt_menu_bar

    host = AppShellFrame.__new__(AppShellFrame)
    host._menu_id_refs = []
    host.frame = wx.Frame(None)
    calls = []
    retired = []
    fail = False

    @rebuilt_menu_bar
    def build(host):
        menu = wx.Menu()
        bar = wx.MenuBar()
        ref = wx.NewIdRef()
        nested = wx.NewIdRef()
        retired.append(weakref.ref(nested))
        pin_menu(menu, nested)
        menu.Append(nested, "Recent")
        host._keep_menu_ids(ref)
        menu.Append(ref, "About")
        host.frame.Bind(wx.EVT_MENU, lambda _: calls.append("about"), id=ref)
        host._station_menu = menu
        if fail:
            raise RuntimeError("before replacement")
        bar.Append(menu, "Help")
        host.frame.SetMenuBar(bar)

    try:
        for _ in range(10):
            build(host)
            event = wx.CommandEvent(wx.wxEVT_MENU, int(host._bar_menu_ids[0]))
            assert host.frame.ProcessEvent(event)
        assert calls == ["about"] * 10
        original_menu = host._station_menu
        fail = True
        with pytest.raises(RuntimeError, match="before replacement"):
            build(host)
        assert host._station_menu is original_menu
        event = wx.CommandEvent(wx.wxEVT_MENU, int(host._bar_menu_ids[0]))
        assert host.frame.ProcessEvent(event)
        assert calls == ["about"] * 11
        gc.collect()
        assert sum(ref() is not None for ref in retired) == 1
    finally:
        host.frame.Destroy()


def test_late_click_on_radio_tray_keeps_current_favorites_and_recent_station(pool):
    host = radio(pool)
    calls = []
    host.open_radio_favorite_chooser = lambda: calls.append("favorite")
    host._radio_controller.play_station = lambda station: calls.append(station.display_name)

    def click(menu):
        pool.check(menu)
        favorite = next(row for row in menu.rows if "Fa&vorite Station" in row.GetItemLabel())
        menu.handlers[wx.EVT_MENU, favorite.GetId()][0](None)
        sub = menu.children[0]
        sub.handlers[wx.EVT_MENU, sub.rows[0].GetId()][0](None)

    host._tray_icon = NS(PopupMenu=click)
    host._on_tray_right_click(host._build_radio_tray_menu)
    host._radio_history.stations.reverse()
    host._on_tray_right_click(host._build_radio_tray_menu)
    assert calls == ["favorite", "Station 0", "favorite", "Station 2"]
    assert not host.frame.handlers and not pool.live


def test_popup_builders_do_not_pin_disposable_rows_on_the_frame():
    """Guard this family of builders, including helpers called only by tray popups."""
    import ast
    from pathlib import Path

    root = Path(__file__).resolve().parents[3] / "quill"
    targets = [
        *[
            path
            for prefix in ("weather", "inkwell", "radio", "podcasts")
            for path in (root / "apps").glob(prefix + "*.py")
        ],
        *[
            root / "ui" / name
            for name in (
                "app_shell.py",
                "main_frame_radio.py",
                "main_frame_weather_choices.py",
                "main_frame_podcasts.py",
            )
        ],
    ]
    violations = []
    count = 0
    for path in targets:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.FunctionDef):
                continue
            calls = [
                item.func.attr
                for item in ast.walk(node)
                if isinstance(item, ast.Call) and isinstance(item.func, ast.Attribute)
            ]
            if "PopupMenu" not in calls and not node.name.endswith((
                "_tray_menu",
                "_tray_rows",
                "_tray_places",
                "_status_bar_menu",
                "_context_menu",
                "_rebuild_recent_submenu",
            )):
                continue
            count += 1
            if {
                "_keep_menu_ids",
                "_retain_radio_menu_ids",
                "_retain_podcast_menu_ids",
            }.intersection(calls):
                violations.append(f"{path.name} {node.name}")
    assert count >= 10
    assert not violations


@pytest.mark.parametrize("kind", ["cast", "radio"])
def test_every_status_cell_popup_releases_its_rows(pool, kind):
    from quill.ui.podcasts.status_bar import CastStatusBar
    from quill.ui.radio.status_bar import RadioStatusBar

    host = cast(pool) if kind == "cast" else radio(pool)
    bar = CastStatusBar(host) if kind == "cast" else RadioStatusBar(host)
    bar._panel = NS(PopupMenu=pool.popup)

    def update():
        for spec in bar._specs:
            bar._on_context_menu(None, spec)

    bound(pool, host, update)
    assert pool.popups == 1000 * len(bar._specs)


def test_cast_ai_menu_dispatch_survives_profile_switches(pool, monkeypatch):
    from collections import Counter

    from quill.core.podcasts import interface_profiles as profiles
    from quill.ui.podcasts.cast_ai_features import AI_FEATURE_ROWS
    from quill.ui.podcasts.cast_ai_host import AI_ROWS

    host = cast(pool)
    calls = []
    registered = Counter()
    rows = [row for row in (*AI_ROWS, *AI_FEATURE_ROWS) if row[0]]
    for command, _label, name in rows:
        setattr(host, name, lambda cid=command: calls.append(cid))
    host.commands = NS(try_register=lambda cid, *_args: registered.update([cid]))
    state = {
        "version": 1,
        "active": "advanced",
        "profiles": {key: profiles.preset(key) for key in profiles.BUILTINS},
    }

    def menu_rows(menu):
        yield from menu.rows
        for child in menu.children:
            yield from menu_rows(child)

    previous = set()
    for profile in ("advanced", "simple", "advanced", "standard", "advanced"):
        state["active"] = profile
        profiles.save(host._podcast_library, state)
        host._build_menu_bar()
        ai_menus = [menu for title, menu in host.frame.bar.entries if title == "&AI"]
        assert bool(ai_menus) == (profile == "advanced")
        assert not previous.intersection(key for event, key in host.frame.handlers)
        previous = set()
        if not ai_menus:
            continue
        by_label = {row.GetItemLabelText(): row.GetId() for row in menu_rows(ai_menus[0])}
        for _command, label, _name in rows:
            key = by_label[label.replace("&", "")]
            previous.add(key)
            handlers = host.frame.handlers[wx.EVT_MENU, key]
            assert len(handlers) == 1
            handlers[0](None)
    assert Counter(calls) == {cid: 3 for cid, _, _ in rows}
    assert {cid: registered[cid] for cid, _, _ in rows} == {cid: 1 for cid, _, _ in rows}


def test_cast_ai_native_dispatch_after_profile_rebuild(wx_session_app):
    from quill.core.podcasts import interface_profiles as profiles
    from quill.ui.menu_lifetime import rebuilt_menu_bar

    host = cast(NS(popup=nop))
    host.frame = wx.Frame(None)
    calls = []
    host.cmd_ai_choose = lambda: calls.append("choose")
    host.cmd_ai_which = lambda: calls.append("which")
    host.cmd_ai_chat_key = lambda: calls.append("ask")
    host.ai_summarise_episode = lambda: calls.append("summary")
    state = {
        "version": 1,
        "active": "advanced",
        "profiles": {key: profiles.preset(key) for key in profiles.BUILTINS},
    }

    @rebuilt_menu_bar
    def build(host):
        bar = wx.MenuBar()
        host._append_cast_ai_menu(bar)
        if not profiles.area_visible(host._podcast_library, "ai_features"):
            bar.Remove(0).Destroy()
        host.frame.SetMenuBar(bar)

    def items(menu):
        for item in menu.GetMenuItems():
            if item.GetSubMenu() is not None:
                yield from items(item.GetSubMenu())
            else:
                yield item

    try:
        for profile in ("advanced", "simple", "advanced", "standard", "advanced"):
            state["active"] = profile
            profiles.save(host._podcast_library, state)
            build(host)
            bar = host.frame.GetMenuBar()
            if profile != "advanced":
                assert bar.GetMenuCount() == 0
                continue
            rows = {item.GetItemLabelText(): item for item in items(bar.GetMenu(0))}
            for label in (
                "Choose Your AI...",
                "Which AI Am I Using",
                "Ask...",
                "Summarise This Episode",
            ):
                event = wx.CommandEvent(wx.wxEVT_MENU, rows[label].GetId())
                assert host.frame.ProcessEvent(event)
        assert calls == ["choose", "which", "ask", "summary"] * 3
    finally:
        host.frame.Destroy()
