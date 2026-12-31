"""GATE-WXID: every wx menu ID lives exactly as long as the menu that uses it (#4468).

wx has one pool of about 30,000 automatic IDs per process. QuillVille and Quill
Weather both ended a session with "Out of window IDs. Recommend shutting down
application." (2026-12-24): rows kept on the frame for the life of the app, by
popups and by menu bars replaced without being destroyed, until there were none.

Two static rules over ``quill/`` and ``standalone/``:

* **Popups own their rows.** A function that pops a menu up (``PopupMenu``) or is
  named for one (``context``, ``tray``, ``popup``) may not pin rows on the host
  (``_keep_menu_ids``, ``keep_ids``, ``_retain_*_menu_ids``): those live until
  the app exits. Use ``menu_lifetime.pin_menu`` and ``destroy_menu``.
* **A replaced bar is destroyed.** ``SetMenuBar`` only detaches the bar it
  replaces, which keeps every native menu and automatic ID in it. Each call is
  classified in :data:`SET_MENU_BAR_SITES`: ``generation`` runs inside an app
  shell's ``_build_menu_bar`` (``menu_lifetime.menu_generation`` destroys the
  old bar and releases its IDs), ``once`` attaches a window's only bar, and
  ``helper`` is ``menu_lifetime`` itself. Anything that replaces a bar at run
  time goes through ``menu_lifetime.replace_menu_bar``. A new call fails until
  it is classified; the classification is the review.

The behaviour behind both is measured, against the real pool, by
``tests/unit/ui/test_wx_id_leaks.py``.
"""

from __future__ import annotations

import ast
import functools
import re
import sys
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCOPES = ("quill", "standalone")

#: Calls that reserve an ID on the host for the host's whole life.
HOST_PINS = frozenset({
    "_keep_menu_ids",
    "keep_ids",
    "_retain_radio_menu_ids",
    "_retain_podcast_menu_ids",
})
_POPUP_NAME = re.compile(r"context|tray|popup", re.IGNORECASE)

#: (path, enclosing function) -> why this SetMenuBar cannot strand a bar.
SET_MENU_BAR_SITES: dict[tuple[str, str], str] = {
    # Built once, in the window's constructor.
    ("quill/apps/beacon/app.py", "_build_menu"): "once",
    ("quill/apps/converter_menu.py", "install_menu_bar"): "generation",
    # Detaches and reattaches the same bar so wxMSW rebuilds its keys.
    ("quill/apps/converter_menu.py", "show_auphonic_rows"): "once",
    ("quill/apps/inkwell.py", "_build_menu_bar"): "generation",
    # Classic temporarily owns one live bar (with the same generation IDs).
    # It is reattached before any shared generation rebuild, and direct frame
    # destruction retires the detached bar exactly once.
    ("quill/apps/player_classic_menu.py", "_detach_classic_menu"): "temporary owner",
    ("quill/apps/player_classic_menu.py", "_attach_classic_menu"): "return to frame",
    ("quill/apps/player_menus.py", "_build_menu_bar"): "generation",
    ("quill/apps/podcasts_menu.py", "_build_menu_bar"): "generation",
    ("quill/apps/quillville_menus.py", "build_menu_bar"): "generation",
    ("quill/apps/radio_menu_finish.py", "install_menu_bar"): "generation",
    ("quill/apps/studio.py", "_build_menu_bar"): "generation",
    ("quill/apps/transcribe_menus.py", "build_menu_bar"): "generation",
    ("quill/apps/weather.py", "_build_menu_bar"): "generation",
    # The editor: menu_lifetime.build_editor_menu runs the body as a generation.
    ("quill/ui/main_frame_menu.py", "_build_menu_body"): "generation",
    ("quill/ui/menu_lifetime.py", "replace_menu_bar"): "helper",
    ("quill/ui/podcasts/now_playing_peer.py", "_install_peer"): "once",
    ("quill/ui/podcasts/peer_window.py", "_install"): "once",
    ("quill/ui/radio/browse_tree_dialog.py", "_build_surface_menu_bar"): "once",
    ("quill/ui/radio/download_queue_dialog.py", "_build_surface_menu_bar"): "once",
    ("quill/ui/radio/favorites_manager_dialog.py", "_build_surface_menu_bar"): "once",
    ("quill/ui/radio/now_playing_dialog.py", "_build_surface_menu_bar"): "once",
    ("quill/ui/radio/player_panel.py", "_build_surface_menu_bar"): "once",
    ("quill/ui/radio/radio_ai_host.py", "_install_peer"): "once",
    ("quill/ui/radio/recordings_manager_dialog.py", "_build_surface_menu_bar"): "once",
    ("quill/ui/radio/schedule_recording_dialog.py", "_build_surface_menu_bar"): "once",
    ("quill/ui/radio/song_history_dialog.py", "_build_surface_menu_bar"): "once",
    ("quill/ui/radio/station_browser_dialog.py", "_build_surface_menu_bar"): "once",
    ("quill/ui/radio/youtube_comments_ui.py", "_show_as_peer"): "once",
    ("quill/ui/tutorials_window.py", "_build_surface_menu_bar"): "once",
    ("quill/ui/weather/weather_center_dialog.py", "_build_surface_menu_bar"): "once",
    ("standalone/quilltasks/desktop.py", "__init__"): "once",
}


def _sources(root: Path) -> tuple[tuple[str, ast.AST], ...]:
    return _parsed(str(root))


@functools.lru_cache(maxsize=2)
def _parsed(root_text: str) -> tuple[tuple[str, ast.AST], ...]:
    """Every module that mentions a menu, parsed once per run (both rules read them)."""
    root = Path(root_text)
    found: list[tuple[str, ast.AST]] = []
    for scope in SCOPES:
        for path in sorted((root / scope).rglob("*.py")):
            rel = path.relative_to(root).as_posix()
            if "/tests/" in rel or "/build/" in rel or "/dist/" in rel:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            if "Menu" not in text and "_keep_menu_ids" not in text:
                continue
            try:
                found.append((rel, ast.parse(text)))
            except SyntaxError:
                continue
    return tuple(found)


def _called(node: ast.AST) -> Iterator[tuple[str, ast.Call]]:
    for item in ast.walk(node):
        if isinstance(item, ast.Call):
            func = item.func
            name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
            yield name, item


def _functions(tree: ast.AST) -> Iterator[ast.FunctionDef | ast.AsyncFunctionDef]:
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield node


def popup_violations(root: Path = ROOT) -> list[str]:
    """Popup builders that pin their rows on the host."""
    found: list[str] = []
    for rel, tree in _sources(root):
        for func in _functions(tree):
            calls = [name for name, _ in _called(func)]
            if "PopupMenu" not in calls and not _POPUP_NAME.search(func.name):
                continue
            pins = HOST_PINS.intersection(calls)
            # keep = getattr(host, "_keep_menu_ids", None); keep(...)
            aliased = "keep" in calls and any(
                isinstance(c, ast.Constant) and c.value == "_keep_menu_ids" for c in ast.walk(func)
            )
            if pins or aliased:
                what = ", ".join(sorted(pins | ({"keep"} if aliased else set())))
                found.append(
                    f"{rel}:{func.lineno} {func.name} pins popup rows on the host ({what})"
                )
    return found


def set_menu_bar_sites(root: Path = ROOT) -> dict[tuple[str, str], int]:
    """Every ``X.SetMenuBar(...)`` call, by (path, innermost enclosing function) -> line."""
    sites: dict[tuple[str, str], int] = {}
    for rel, tree in _sources(root):
        for func in _functions(tree):
            nested = {
                id(call)
                for child in ast.walk(func)
                if child is not func and isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
                for _name, call in _called(child)
            }
            for name, call in _called(func):
                if name == "SetMenuBar" and isinstance(call.func, ast.Attribute):
                    if id(call) not in nested:
                        sites[(rel, func.name)] = call.lineno
    return sites


def set_menu_bar_problems(root: Path = ROOT) -> list[str]:
    found = set_menu_bar_sites(root)
    problems = [
        f"{rel}:{line} {name} calls SetMenuBar unclassified: destroy the bar it replaces "
        "(menu_lifetime.replace_menu_bar) and classify it in SET_MENU_BAR_SITES"
        for (rel, name), line in sorted(found.items())
        if (rel, name) not in SET_MENU_BAR_SITES
    ]
    problems += [
        f"{rel} {name}: classified in SET_MENU_BAR_SITES but no longer calls SetMenuBar"
        for rel, name in sorted(SET_MENU_BAR_SITES)
        if (rel, name) not in found
    ]
    return problems


def main(argv: list[str] | None = None) -> int:
    del argv
    problems = popup_violations() + set_menu_bar_problems()
    for line in problems:
        print(line)
    if problems:
        print(f"menu ID lifetime: {len(problems)} problem(s).")
        return 1
    print(
        f"menu ID lifetime: no popup pins its rows on a host; "
        f"{len(SET_MENU_BAR_SITES)} SetMenuBar sites classified."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
