"""Ctrl+Comma opens the settings and Ctrl+Shift+P the Command Palette, in every app.

The family convention (2026-12-14): in every QuillVille app, **Ctrl+Comma**
opens that app's Preferences (or Settings, or Options) window, and
**Ctrl+Shift+P** opens its Command Palette wherever it has one. The owner's
words: "all apps are not using ctrl+comma for preferences or ctrl+shift+p for
the command palette when it is added and they should." When this gate was
written, six apps opened their palette on Ctrl+Alt+Shift+S, QUILL Social's was
on Ctrl+Shift+C, two apps had another command on Ctrl+Shift+P, and Quill
Weather's Settings row advertised no key at all -- its keymap said Ctrl+, but
the shell's label helper read any comma as a two-step chord and left it off.

Walked on each app's real menu bar (or, for QUILL Lite and the Workbench
windows, the table their bar is built from), because a key is only real if the
row shows it. Three checks:

* every app is in :data:`APPS`. A new ``standalone/<app>`` folder or a new
  ``quill/apps`` entry point fails here until somebody says where its settings
  and its palette are, or why it has none;
* the row an app names as its settings window answers Ctrl+, and the row it
  names as its palette answers Ctrl+Shift+P, and nothing else on that bar
  claims either key;
* any row anywhere titled Preferences, Command Palette, Command Center or Find
  a Setting or Command carries the family key, so a second settings window or
  a palette added later is held to it too.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

from tests.unit.apps.test_cast_all_areas_menu_keys import cast_all_areas_bar  # noqa: F401
from tests.unit.apps.test_scan_menus import window as scan_window  # noqa: F401
from tests.unit.docs._app_menu_bar import real_app_shell
from tests.unit.docs.menu_claims import MenuItem, items_from_wx_menu_bar, normalise
from tests.unit.ui.test_menu_accelerators import (  # noqa: F401
    _isolated_profile,
    beacon_menu_bar,
    quillville_menu_bar,
    radio_menu_bar,
    social_menu_bar,
)
from tests.wx_session import shared_wx_app

_ROOT = Path(__file__).resolve().parents[3]

PREFERENCES_KEY = "Ctrl+,"
PALETTE_KEY = "Ctrl+Shift+P"


@dataclass(frozen=True)
class App:
    """Where one app keeps its settings window and its palette."""

    #: The settings row's title as a document writes it, or None with a reason.
    preferences: str | None
    palette: str | None
    #: Why a ``None`` above is right; required when either is None.
    reason: str = ""
    #: The ``standalone/`` folder and ``quill/apps`` entry point it ships as.
    folder: str = ""
    entry: str = ""


_IN_ITS_MENUS = (
    "no settings window: its settings are its menus' check items, which "
    "Find a Setting or Command (Ctrl+Shift+P) searches and toggles"
)

APPS: dict[str, App] = {
    "quill": App("Preferences", "Command Palette", entry="quill/__main__.py"),
    "lite": App("Preferences", "Command Palette", folder="quilllite", entry="lite.py"),
    "radio": App("Preferences", "Command Palette", folder="radio", entry="radio.py"),
    "cast": App("Preferences", "Command Palette", folder="cast", entry="podcasts.py"),
    "studio": App("Preferences", "Command Palette", folder="studio", entry="studio.py"),
    "weather": App("Settings", "Command Palette", folder="weather", entry="weather.py"),
    "beacon": App("Preferences", "Command Palette", folder="beacon", entry="beacon"),
    "capture": App("Preferences", "Command Palette", folder="capture", entry="capture.py"),
    "converter": App(
        "Preferences", "Find a Setting or Command", folder="converter", entry="converter.py"
    ),
    "inkwell": App(
        "Preferences", "Find a Setting or Command", folder="inkwell", entry="inkwell.py"
    ),
    "player": App("Preferences", "Find a Setting or Command", folder="player", entry="player.py"),
    # Dictation Settings is QUILL Transcribe's settings window (transcribe/parity.py).
    "transcribe": App(
        "Dictation Settings",
        "Find a Setting or Command",
        folder="transcribe",
        entry="transcribe.py",
    ),
    "quillville": App(
        None, "Find a Setting or Command", _IN_ITS_MENUS, folder="quillville", entry="quillville.py"
    ),
    "scan": App(
        None, "Find a Setting or Command", _IN_ITS_MENUS, folder="quillscan", entry="scan.py"
    ),
    "social": App("Preferences", "Command Center", folder="social", entry="social"),
    "press": App(
        None,
        "Command Palette",
        "no settings of its own: the WordPress Workbench window it opens has "
        "Workbench Options, on Ctrl+, there (checked below)",
        folder="quillpress",
        entry="quillpress.py",
    ),
    "github": App(
        None,
        "Command Palette",
        "no settings of its own: the GitHub Workbench window it opens has "
        "Workbench Options, on Ctrl+, there (checked below)",
        folder="quillgithub",
        entry="quillgithub.py",
    ),
    "quilltasks": App(
        None,
        None,
        "web app: it has no wx menu bar or desktop settings/palette window",
        folder="quilltasks",
    ),
    # The two Workbench windows, opened from QUILL, Quill Press and Quill GitHub.
    "github_workbench": App(
        "Workbench Options", None, "the Workbench window has no palette of its own"
    ),
    "wordpress_workbench": App(
        "Workbench Options", None, "the Workbench window has no palette of its own"
    ),
}

#: Folders under ``standalone/`` that are not a Windows app with a wx menu bar.
NOT_AN_APP = {
    "runtime": "the shared Python runtime the apps run in; no window",
    "radio-mac": "macOS, where Preferences is Cmd+, by the platform's own convention",
    "weather-ios": "iOS: a touch app with no menu bar or keyboard chords",
}

#: ``quill/apps`` modules with a ``main()`` that are one window of an app.
NOT_AN_APP_ENTRY = {
    "quillville_update_window.py": "one line, one bar, two buttons while an app updates; no menu",
}

#: Titles that only ever name the app's own window. "Settings" and "Options"
#: also name smaller things (Scribe for Documents > Options, a Workbench node,
#: Capture's Options page), so those are held only where :data:`APPS` names them.
_SETTINGS_TITLES = {"preferences"}
_PALETTE_TITLES = {"command palette", "command center", "find a setting or command"}


# ---------------------------------------------------------------- the roster


def _entry_points() -> set[str]:
    """Every app entry point under quill/apps: a module or package with ``main()``."""
    found: set[str] = set()
    apps = _ROOT / "quill" / "apps"
    for path in apps.glob("*.py"):
        if re.search(r"^def main\(", path.read_text(encoding="utf-8"), re.M):
            found.add(path.name)
    for path in apps.glob("*/__init__.py"):
        if re.search(r"^def main\(", path.read_text(encoding="utf-8"), re.M):
            found.add(path.parent.name)
    return found


def test_every_app_is_on_the_roster() -> None:
    folders = {
        p.name
        for p in (_ROOT / "standalone").iterdir()
        if p.is_dir() and not p.name.startswith(".")
    }
    rostered = {app.folder for app in APPS.values() if app.folder}
    assert folders - rostered - set(NOT_AN_APP) == set(), (
        "a standalone app this gate does not know: add it to APPS with its settings "
        "row and its palette row (or None and why)"
    )
    assert set(NOT_AN_APP) <= folders, "stale NOT_AN_APP entries"
    entries = {app.entry for app in APPS.values() if app.entry and "/" not in app.entry}
    assert _entry_points() - entries - set(NOT_AN_APP_ENTRY) == set(), (
        "a quill/apps entry point this gate does not know"
    )
    assert set(NOT_AN_APP_ENTRY) <= _entry_points(), "stale NOT_AN_APP_ENTRY entries"


def test_every_missing_window_says_why() -> None:
    for name, app in APPS.items():
        if app.preferences is None or app.palette is None:
            assert app.reason, f"{name}: say why it has no settings window or no palette"


# ------------------------------------------------------------- the menu bars


@pytest.fixture
def quill_items(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[MenuItem]:
    from tests.unit.docs.test_documented_menus_quill import _build

    return _build(tmp_path / "quill", monkeypatch, everything=False)


@pytest.fixture
def lite_items() -> list[MenuItem]:
    from tests.unit.docs.test_documented_menus_lite import _everything

    return _everything()


def _table_items(menu: object) -> list[MenuItem]:
    from quill.core.workbench.menus import all_rows

    return [MenuItem((spec.title, row.label), row.key) for spec, row in all_rows(menu)]


@pytest.fixture
def github_workbench_items() -> list[MenuItem]:
    from quill.core.github.workbench_window_menu import WINDOW_MENU

    return _table_items(WINDOW_MENU)


@pytest.fixture
def wordpress_workbench_items() -> list[MenuItem]:
    from quill.core.wordpress.workbench_window_menu import WINDOW_MENU

    return _table_items(WINDOW_MENU)


@pytest.fixture
def radio_items(radio_menu_bar) -> list[MenuItem]:  # noqa: F811
    return items_from_wx_menu_bar(radio_menu_bar)


@pytest.fixture
def beacon_items(beacon_menu_bar) -> list[MenuItem]:  # noqa: F811
    return items_from_wx_menu_bar(beacon_menu_bar)


@pytest.fixture
def social_items(social_menu_bar) -> list[MenuItem]:  # noqa: F811
    return items_from_wx_menu_bar(social_menu_bar)


@pytest.fixture
def quillville_items(quillville_menu_bar) -> list[MenuItem]:  # noqa: F811
    return items_from_wx_menu_bar(quillville_menu_bar)


@pytest.fixture
def cast_items(cast_all_areas_bar) -> list[MenuItem]:  # noqa: F811
    return items_from_wx_menu_bar(cast_all_areas_bar)


@pytest.fixture
def scan_items(scan_window) -> list[MenuItem]:  # noqa: F811
    return items_from_wx_menu_bar(scan_window.GetMenuBar())


_SHELLS = {
    "player": ("quill.apps.player", "QuillMediaPlayerFrame"),
    "studio": ("quill.apps.studio", "StudioAppFrame"),
    "transcribe": ("quill.apps.transcribe", "QuillTranscribeFrame"),
    "press": ("quill.apps.quillpress", "QuillPressFrame"),
    "github": ("quill.apps.quillgithub", "QuillGitHubFrame"),
}


@pytest.fixture
def shell_items(request: pytest.FixtureRequest, quill_data_dir, monkeypatch) -> Iterator:  # type: ignore[no-untyped-def]
    def build(app: str) -> list[MenuItem]:
        module, cls = _SHELLS[app]
        with real_app_shell(monkeypatch, request, module, cls) as shell:
            return items_from_wx_menu_bar(shell.frame.GetMenuBar())

    yield build


@pytest.fixture
def converter_items(quill_data_dir, monkeypatch: pytest.MonkeyPatch) -> Iterator[list[MenuItem]]:
    monkeypatch.delenv("QUILL_DEV_BUILD", raising=False)
    from quill.apps import converter as converter_app

    monkeypatch.setattr(converter_app, "_find_ffmpeg", lambda: None)
    app = shared_wx_app()
    frame = converter_app.QuillConverterFrame(safe_mode=True)
    try:
        yield items_from_wx_menu_bar(frame.frame.GetMenuBar())
    finally:
        frame._ipc_timer.Stop()
        frame._remove_tray_icon()
        frame.frame.Destroy()
        del app


@pytest.fixture
def inkwell_items(quill_data_dir, monkeypatch: pytest.MonkeyPatch) -> Iterator[list[MenuItem]]:
    monkeypatch.delenv("QUILL_DEV_BUILD", raising=False)
    from quill.apps.inkwell import QuillInkwellFrame

    app = shared_wx_app()
    frame = QuillInkwellFrame(safe_mode=True)
    try:
        yield items_from_wx_menu_bar(frame.frame.GetMenuBar())
    finally:
        frame._preference_saver.flush()
        frame._task_manager.shutdown(wait=True)
        timer = getattr(frame, "_ipc_timer", None)
        if timer is not None:
            timer.Stop()
        frame._remove_tray_icon()
        frame.frame.Destroy()
        del app


@pytest.fixture
def weather_items(quill_data_dir, monkeypatch: pytest.MonkeyPatch) -> Iterator[list[MenuItem]]:
    monkeypatch.delenv("QUILL_DEV_BUILD", raising=False)
    from quill.apps.weather import WeatherAppFrame

    app = shared_wx_app()
    frame = WeatherAppFrame(safe_mode=True)
    try:
        yield items_from_wx_menu_bar(frame.frame.GetMenuBar())
    finally:
        WeatherAppFrame._weather_app_shutdown(frame)
        frame.frame.Destroy()
        del app


@pytest.fixture
def capture_items(
    wx_session_app, wx_call_after, quill_data_dir, monkeypatch, closed_machine_doors
) -> Iterator[list[MenuItem]]:  # type: ignore[no-untyped-def]
    from quill.apps.capture import CaptureFrame

    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    window = CaptureFrame(safe_mode=True)
    try:
        yield items_from_wx_menu_bar(window.frame.GetMenuBar())
    finally:
        window._session = None
        window.frame.Close()


def _items_for(app: str, request: pytest.FixtureRequest) -> list[MenuItem]:
    if app in _SHELLS:
        return request.getfixturevalue("shell_items")(app)
    return request.getfixturevalue(f"{app}_items")


# ------------------------------------------------------------------ the keys


def _leaves(items: list[MenuItem]) -> list[MenuItem]:
    parents = {item.path[:-1] for item in items}
    return [item for item in items if len(item.path) > 1 and item.path not in parents]


def _canonical(key: str) -> str:
    from quill.core.keymap_query import canonical_binding

    return canonical_binding(key) or key


@pytest.mark.parametrize(
    "app",
    sorted(
        name for name, app in APPS.items() if app.preferences is not None or app.palette is not None
    ),
)
def test_settings_answer_ctrl_comma_and_the_palette_ctrl_shift_p(
    app: str, request: pytest.FixtureRequest
) -> None:
    wx = pytest.importorskip("wx")
    spec = APPS[app]
    leaves = _leaves(_items_for(app, request))
    titled = {normalise(item.path[-1]).casefold(): item for item in leaves}
    wanted = {PREFERENCES_KEY: spec.preferences, PALETTE_KEY: spec.palette}
    problems: list[str] = []
    for key, title in wanted.items():
        if title is None:
            continue
        row = titled.get(title.casefold())
        if row is None:
            problems.append(f"no {title!r} row on the bar")
            continue
        if _canonical(row.key) != _canonical(key):
            problems.append(f"{title!r} shows {row.key or 'no key'}, not {key}")
        entry = wx.AcceleratorEntry()
        if not entry.FromString(f"x\t{row.key}"):
            problems.append(f"wx cannot bind {row.key!r} on {title!r}")
        others = [
            " > ".join(item.path)
            for item in leaves
            if item is not row and item.key and _canonical(item.key) == _canonical(key)
        ]
        if others:
            problems.append(f"{key} is also claimed by {others}")
    # A settings window or a palette the roster does not name is held to it too.
    for item in leaves:
        title = normalise(item.path[-1]).casefold()
        family = (
            PREFERENCES_KEY
            if title in _SETTINGS_TITLES
            else PALETTE_KEY
            if title in _PALETTE_TITLES
            else None
        )
        if family and _canonical(item.key) != _canonical(family):
            problems.append(f"{' > '.join(item.path)} shows {item.key or 'no key'}, not {family}")
    assert problems == [], f"{app}: " + "; ".join(problems)


def test_a_shell_menu_label_shows_the_comma_key() -> None:
    """``Ctrl+,`` is one key, and the shell label shows it; a two-step chord stays off."""
    from quill.ui.app_shell import AppShellFrame

    shell = object.__new__(AppShellFrame)
    shell.keymap = {"weather.settings": "Ctrl+,", "x.chord": "Ctrl+Shift+Grave, S"}
    assert AppShellFrame._menu_label(shell, "&Settings...", "weather.settings") == (
        "&Settings...\tCtrl+,"
    )
    assert AppShellFrame._menu_label(shell, "&Chord...", "x.chord") == "&Chord..."


@pytest.mark.parametrize(
    ("app", "menu", "restore_key"),
    [
        ("converter", "file", "Ctrl+Shift+F11"),
        ("studio", "studio", "Ctrl+Shift+F11"),
        ("transcribe", "file", "Ctrl+Shift+F12"),  # F11 is Switch Dictation Language
        ("capture", "file", "Ctrl+Shift+F11"),
        ("press", "file", "Ctrl+Shift+F11"),
        ("beacon", "file", "Ctrl+Shift+F11"),
        ("social", "file", "Ctrl+Shift+F11"),
    ],
)
def test_seven_apps_have_the_family_backup_rows_in_their_first_menu(
    app: str, menu: str, restore_key: str, request: pytest.FixtureRequest
) -> None:
    """#5291, #5293 to #5298: the family's two rows, on the family's keys."""
    items = _items_for(app, request)
    first = normalise(items[0].path[0]).casefold()
    assert first == menu
    for title, key in (
        ("back up family settings", "Ctrl+Shift+F10"),
        ("restore family settings", restore_key),
    ):
        (row,) = [item for item in _leaves(items) if normalise(item.path[-1]).casefold() == title]
        assert normalise(row.path[0]).casefold() == menu
        assert _canonical(row.key) == _canonical(key)


@pytest.mark.parametrize("app", ("quill", "lite"))
def test_family_backup_commands_have_reachable_file_rows_without_default_key(
    app: str, request: pytest.FixtureRequest
) -> None:
    leaves = _leaves(_items_for(app, request))
    for title in ("Back Up Family Settings", "Restore Family Settings"):
        matches = [
            item
            for item in leaves
            if normalise(item.path[-1]).casefold() == title.casefold()
            and normalise(item.path[0]).casefold() == "file"
        ]
        assert len(matches) == 1
        assert not matches[0].key
        expected_parent = ("file", "backups and recovery") if app == "quill" else ("file",)
        assert tuple(normalise(part).casefold() for part in matches[0].path[:-1]) == expected_parent
    assert any(
        normalise(item.path[-1]).casefold() == "command palette"
        and _canonical(item.key) == _canonical(PALETTE_KEY)
        for item in leaves
    )
