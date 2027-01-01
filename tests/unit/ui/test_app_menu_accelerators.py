"""Every menu-bar item in every standalone app shows a keyboard route.

The house rule has been enforced for Quill Radio since 3.0 by walking its real
menu bar (``test_menu_accelerators``). The other six apps had no gate at all,
and a sweep on 2026-08-27 found what no gate finds: **98 menu-bar items across
QUILL Cast, Media Player, Audio Studio, Inkwell, Weather and Converter with no
accelerator whatsoever** -- Cast alone had 46. Every one now carries a key, and
this gate keeps it that way.

Source-level, not runtime: each standalone app builds its whole bar in one
file, so bar membership is decidable by reading it -- a menu variable is a
*bar* menu if it is handed to ``menu_bar.Append``/``Insert``, or hung under one
with ``AppendSubMenu``. Popup menus (tray icons, right-click context menus)
are exempt by that same rule, mechanically: they are never appended to a bar,
and an accelerator on a popup row does nothing anyway.

Also exempt, matching the radio gate: a **disabled status readout** (Cast's
"Podcasts: stopped"), detected by the ``Enable(<same id>, False)`` call beside
it -- there is nothing to invoke, so there is nothing to route to.

What this cannot see -- labels built with f-strings or ``_menu_label`` -- is
what the radio runtime gate exists for; between the two, a keyless bar item
has nowhere left to hide in the apps. The editor's own ``MainFrame`` menus are
out of scope here on purpose: they run through the keymap/menu-customization
system, and their popups (editor context, tray) are popups.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

_APPS_DIR = Path(__file__).resolve().parents[3] / "quill" / "apps"

#: Every standalone app's menu-bar file. A new app must join this list -- the
#: coverage test at the bottom fails if a file under quill/apps grows a
#: menu_bar and is not named here.
APP_MENU_FILES = (
    # The two split-out products (QUILL GitHub, QUILL Press), 2026-12.
    "quillgithub.py",
    "quillpress.py",
    "radio.py",
    # Radio's bar moved to its own mixin under F-08 (2026-10-03).
    "radio_menu_bar.py",
    "podcasts_menu.py",
    # Cast's View menu, split out of podcasts_menu.py (fef27b3); it appends
    # its own top-level menu, so it is scanned like any other bar module.
    "podcasts_view_menu.py",
    # The menus R-MENUS split out of podcasts_menu.py (2026-12-15): Episode,
    # Playback, Transcript and Tools each append their own top-level menu.
    "podcasts_menu_episode.py",
    "podcasts_menu_playback.py",
    "podcasts_menu_transcript.py",
    "podcasts_menu_tools.py",
    # Groups Cast's finished bar into Go, Folder and short submenus (2027-01-01).
    # It moves rows the modules above made; it adds none of its own.
    "podcasts_menu_layout.py",
    # The Media Player's bar moved to its own mixin under GATE-11 when the
    # output-device row arrived (2026-09-29); player.py no longer builds one.
    "player_menus.py",
    "studio.py",
    "studio_capture.py",
    "inkwell.py",
    # Inkwell's Clipboard menu, with its Clip Slots and Clipman submenus (2026-12-28).
    "inkwell_clipboard_menu.py",
    # Inkwell's Dictation menu, Dictate Anywhere (2026-10-05).
    # QUILL Transcribe builds its bar and tray menu in one module (2026-10-11).
    "transcribe_menus.py",
    # Its AI menu, appended to that bar (codex.md Phase 3, 2026-11-01).
    "transcribe_ai.py",
    # QuillVille's bar (2026-12-09). Every label comes from _menu_label, so the
    # real bar is walked in test_menu_accelerators.py instead.
    "quillville_menus.py",
    "weather.py",
    # Quill Weather's Places menu, built by its home screen (2026-12-01). Its
    # labels come from a table and its place rows are f-strings, so the walk in
    # tests/unit/apps/test_weather_home.py checks the real bar instead.
    "weather_home.py",
    # Its View menu (Compact Report, 3.0.1 build 2), labelled through _menu_label.
    "weather_view.py",
    "converter.py",
    # Capture uses a dynamic table; test_capture_menus walks its real bar.
    "capture.py",
    "beacon/app.py",
    # Its Assist menu: the three local helpers, then the AI rows (codex.md
    # Phase 3, 2026-11-01).
    "beacon/ai.py",
    # QUILL Lite builds its bar by walking a table, so every label here is an
    # f-string the source-level scan cannot read. The table itself is checked
    # far more strictly instead (tests/unit/core/lite/test_lite_commands.py):
    # every item has a key, no key or access key is claimed twice, and every
    # key is one wx.AcceleratorEntry can actually parse. This entry exists so
    # the coverage test below sees the file rather than reporting it as an app
    # that escaped the gate.
    "lite_window_menus.py",
    # The MDI shell's own bar, shown only when no document is open. It is built
    # from the same command table since 2026-10-25, filtered to the commands
    # that need no document, so it is checked the way lite_window_menus.py is
    # (and tests/unit/apps/test_lite_empty_window_menu.py walks the real bar).
    "lite_shell.py",
    "lite_shell_menu.py",
)

_UI_DIR = _APPS_DIR.parent / "ui"

#: Menu-bar modules under quill/ui that build an app's bar or a window's own
#: bar. Until 2026-12-22 only quill/apps was scanned, so Quill Weather's whole
#: Weather menu (built by the WeatherMixin in main_frame_weather.py) was
#: outside every gate, and "Browse Weather Alerts..." shipped with neither a
#: key nor a letter. The coverage test below holds this list complete; the
#: editor's own main_frame.py stays out, as the module docstring says.
UI_MENU_FILES = (
    "audio_studio/studio_ai_host.py",
    "hosted_ai_app_adapter.py",
    "lineups/menus.py",
    "main_frame_github_menu.py",
    "main_frame_menu.py",
    "main_frame_weather.py",
    "podcasts/cast_ai_host.py",
    "podcasts/now_playing_peer.py",
    "podcasts/peer_window.py",
    "radio/browse_tree_dialog.py",
    "radio/download_queue_dialog.py",
    "radio/favorites_manager_dialog.py",
    "radio/local_media_window_menu.py",
    "radio/now_playing_dialog.py",
    "radio/player_panel.py",
    "radio/radio_ai_host.py",
    "radio/recordings_manager_dialog.py",
    "radio/schedule_recording_dialog.py",
    "radio/song_history_dialog.py",
    "radio/station_browser_dialog.py",
    "radio/surface_app_menu.py",
    "radio/youtube_comments_ui.py",
    "tutorials_window.py",
    "weather/weather_center_dialog.py",
    "window_menu.py",
)

#: Keyless rows the widened scan found and that are not fixed yet, as
#: (module, label). Shrink this, never grow it. It is empty: the last one,
#: Quill Radio's Browse > Arrange Stations..., got Ctrl+Shift+O.
_KNOWN_KEYLESS: frozenset[tuple[str, str]] = frozenset()

_APPEND_KINDS = ("Append", "AppendCheckItem", "AppendRadioItem")


def _bar_menu_vars(tree: ast.AST) -> set[str]:
    """Variable names that end up on a menu bar, submenus included."""
    bar: set[str] = set()
    submenu_edges: list[tuple[str, str]] = []  # (parent var, child var)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        target = node.func.value
        tname = target.id if isinstance(target, ast.Name) else getattr(target, "attr", "")
        if tname in ("menu_bar", "menubar", "mb") and node.func.attr in ("Append", "Insert"):
            for arg in node.args:
                if isinstance(arg, ast.Name):
                    bar.add(arg.id)
        if node.func.attr == "AppendSubMenu" and node.args:
            child = node.args[0]
            if isinstance(child, ast.Name):
                submenu_edges.append((tname, child.id))
    # Transitive closure: a submenu of a bar menu is a bar menu.
    changed = True
    while changed:
        changed = False
        for parent, child in submenu_edges:
            if parent in bar and child not in bar:
                bar.add(child)
                changed = True
    return bar


def _keyless_bar_items(path: Path) -> list[tuple[int, str]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(text)
    bar = _bar_menu_vars(tree)
    findings: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        if node.func.attr not in _APPEND_KINDS or len(node.args) < 2:
            continue
        target = node.func.value
        tname = target.id if isinstance(target, ast.Name) else getattr(target, "attr", "")
        if tname not in bar:
            continue
        label = node.args[1]
        if not isinstance(label, ast.Constant) or not isinstance(label.value, str):
            continue  # dynamic labels are the runtime gate's job
        if "\t" in label.value:
            continue
        # A disabled status readout is exempt: Enable(<same id name>, False).
        id_arg = node.args[0]
        id_name = ""
        if isinstance(id_arg, ast.Attribute):
            id_name = id_arg.attr
        elif isinstance(id_arg, ast.Name):
            id_name = id_arg.id
        if id_name and f"{id_name}, False" in text:
            continue
        findings.append((node.lineno, label.value))
    return findings


@pytest.mark.parametrize("name", APP_MENU_FILES)
def test_every_bar_item_advertises_a_key(name: str) -> None:
    findings = _keyless_bar_items(_APPS_DIR / name)
    assert not findings, f"{name}: menu-bar items with no keyboard route:\n  " + "\n  ".join(
        f"line {line}: {label!r}" for line, label in findings
    )


@pytest.mark.parametrize("name", UI_MENU_FILES)
def test_every_ui_bar_item_advertises_a_key(name: str) -> None:
    findings = [
        (line, label)
        for line, label in _keyless_bar_items(_UI_DIR / name)
        if (name, label) not in _KNOWN_KEYLESS
    ]
    assert not findings, f"quill/ui/{name}: menu-bar items with no keyboard route:\n  " + (
        "\n  ".join(f"line {line}: {label!r}" for line, label in findings)
    )


def test_the_known_keyless_list_only_names_live_rows() -> None:
    """A fixed row leaves the list, so the list cannot hide a new one."""
    stale = [
        (name, label)
        for name, label in sorted(_KNOWN_KEYLESS)
        if label not in {found for _line, found in _keyless_bar_items(_UI_DIR / name)}
    ]
    assert not stale, f"fixed rows still listed in _KNOWN_KEYLESS: {stale}"


def test_every_ui_module_with_a_menu_bar_is_covered() -> None:
    """A shared mixin cannot build an app's menu outside this gate."""
    covered = {str((_UI_DIR / name).resolve()) for name in UI_MENU_FILES}
    covered.add(str((_UI_DIR / "main_frame.py").resolve()))  # the editor: out of scope
    missing = []
    for path in _UI_DIR.rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="replace")
        if any(f"{bar}.Append(" in text for bar in ("menu_bar", "menubar", "mb")):
            if str(path.resolve()) not in covered:
                missing.append(path.relative_to(_UI_DIR).as_posix())
    assert not missing, f"quill/ui modules with a menu bar not covered by this gate: {missing}"


def test_every_app_with_a_menu_bar_is_covered() -> None:
    """A new app cannot ship outside this gate."""
    covered = {str((_APPS_DIR / name).resolve()) for name in APP_MENU_FILES}
    missing = []
    for path in _APPS_DIR.rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="replace")
        if "menu_bar.Append(" in text or "mb.Append(" in text:
            if str(path.resolve()) not in covered:
                missing.append(path.name)
    assert not missing, f"apps with a menu bar not covered by this gate: {missing}"


def test_the_scanner_is_actually_looking_at_something() -> None:
    """A gate that finds no bar menus passes everything."""
    # Cast's bar, which is built across several modules since R-MENUS.
    found: set[tuple[str, str]] = set()
    for path in sorted(_APPS_DIR.glob("podcasts_*menu*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        found |= {(path.name, var) for var in _bar_menu_vars(tree)}
    assert len(found) >= 4, found
