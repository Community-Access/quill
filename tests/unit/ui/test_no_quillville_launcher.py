"""No app in the family offers a generic "open another app" row any more.

Jeff, 2026-12-01: "Remove the QuillVille menu option that links to other apps
entirely across the family, and the system tray links to other apps." So no menu
bar carries a QuillVille menu (it was Alt+Q, Alt+U in Quill Converter), and no
tray menu lists a sibling app. What stays is the hand-offs that do a job in the
other app (Dictate Here, Tools > Media > Media Player, Lineups' Send to Radio),
which go through ``companion_offer.try_open_or_offer`` / ``app_launcher`` and are
not menus of apps.

Built from the real frames where that is affordable (the same harness the
documented-menu gates use), and read from the source for the rest -- including
QUILL's own menu bar, whose frame is too heavy to build here.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from typing import Any

import pytest

from tests.unit.docs._app_menu_bar import real_app_shell
from tests.unit.docs.menu_claims import items_from_wx_menu_bar

_ROOT = Path(__file__).resolve().parents[3]
_QUILL = _ROOT / "quill"

#: app -> (module, frame class, the method that fills its tray menu)
_APPS: dict[str, tuple[str, str, str]] = {
    "player": ("quill.apps.player", "QuillMediaPlayerFrame", "_build_tray_menu"),
    "studio": ("quill.apps.studio", "StudioAppFrame", "_build_tray_menu"),
    "transcribe": ("quill.apps.transcribe", "QuillTranscribeFrame", "_build_tray_menu"),
    "inkwell": ("quill.apps.inkwell", "QuillInkwellFrame", "_build_tray_menu"),
    "converter": ("quill.apps.converter", "QuillConverterFrame", "_build_tray_menu"),
    "weather": ("quill.apps.weather", "WeatherAppFrame", "_build_weather_tray_menu"),
}


def _sibling_rows(labels: list[str]) -> list[str]:
    """Labels that open another family app by name ("Open Quill Radio")."""
    from quill.core.app_launcher import APP_NAMES

    names = {name.lower() for name in APP_NAMES.values()}
    found = []
    for label in labels:
        plain = label.split(chr(9))[0].replace("&", "").strip().lower()
        if "quillville" in plain:
            found.append(label)
        elif plain.startswith("open ") and plain[5:].rstrip(".") in names:
            found.append(label)
    return found


def _tray_labels(wx: Any, shell: Any, builder: str) -> list[str]:
    menu = wx.Menu()
    try:
        getattr(shell, builder)(menu)
        labels = []

        def walk(m: Any) -> None:
            for item in m.GetMenuItems():
                if item.IsSeparator():
                    continue
                labels.append(item.GetItemLabel())
                if item.GetSubMenu() is not None:
                    walk(item.GetSubMenu())

        walk(menu)
        return labels
    finally:
        menu.Destroy()


@pytest.mark.parametrize("app", sorted(_APPS))
def test_no_menu_bar_or_tray_lists_a_sibling_app(  # type: ignore[no-untyped-def]
    app: str, quill_data_dir, monkeypatch, request
) -> None:
    wx = pytest.importorskip("wx")
    module, cls, builder = _APPS[app]
    with real_app_shell(monkeypatch, request, module, cls) as shell:
        items = items_from_wx_menu_bar(shell.frame.GetMenuBar())
        tops = [item.path[0] for item in items if len(item.path) == 1]
        assert len(tops) >= 3  # a walk that sees no menus passes everything
        bar_rows = _sibling_rows([item.path[-1] for item in items])
        tray_rows = _tray_labels(wx, shell, builder)
    assert not [t for t in tops if "quillville" in t.replace("&", "").lower()], tops
    assert bar_rows == [], f"{app}'s menu bar still opens other apps: {bar_rows}"
    assert _sibling_rows(tray_rows) == [], f"{app}'s tray still lists other apps: {tray_rows}"


def test_the_shared_launcher_menu_and_tray_rows_are_gone() -> None:
    """The builder module and the shell's tray hook are deleted, not just unused."""
    from quill.ui.app_shell import AppShellFrame

    assert importlib.util.find_spec("quill.ui.quillville_menu") is None
    assert not hasattr(AppShellFrame, "_append_sibling_app_tray_items")
    assert not hasattr(AppShellFrame, "_launch_sibling")


def test_no_source_builds_a_quillville_menu() -> None:
    """Every app's menu bar, QUILL's and QUILL Lite's included, read from source."""
    pattern = re.compile(
        r"[\"']&QuillVille[\"']|[\"']Q&uillVille[\"']|build_quillville_menu|append_sibling_items"
        r"|_append_sibling_app_tray_items|quillville\.open_"
    )
    offenders = []
    for path in sorted(_QUILL.rglob("*.py")):
        if path.name == "retired_commands.py":  # names the retired ids on purpose
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if pattern.search(line):
                offenders.append(f"{path.relative_to(_ROOT)}:{number}: {line.strip()}")
    assert offenders == [], "\n".join(offenders)


def test_quill_has_no_open_sibling_commands() -> None:
    from quill.core.keymap import DEFAULT_KEYMAP
    from quill.core.menu_customization import TOP_MENU_DEFS

    assert "quillville" not in dict(TOP_MENU_DEFS)
    assert not [cid for cid in DEFAULT_KEYMAP if cid.startswith("quillville.")]
    source = (_QUILL / "ui" / "main_frame_commands.py").read_text(encoding="utf-8")
    assert '"app.open_radio"' not in source
    assert '"app.open_weather"' not in source


def test_a_saved_launcher_binding_is_dropped_not_carried(monkeypatch) -> None:
    """The launchers' defaults were merged in memory and so saved as if chosen;
    carried forward, a dead row would one day take its chord from a live command."""
    from quill.core.keymap import KEYMAP_DEFAULTS_EPOCH, merge_keymaps
    from quill.core.retired_commands import is_retired_command

    raw = {
        "_defaults_epoch": KEYMAP_DEFAULTS_EPOCH,
        "quillville.open_radio": "Ctrl+Alt+Shift+F8",
        "quillville.open_cast": "Ctrl+Alt+Shift+F12",
        "app.open_weather": "Ctrl+Alt+Shift+F9",
        "some.newer_sibling_command": "Ctrl+Alt+Shift+F7",
    }
    merged = merge_keymaps(raw)
    assert "quillville.open_radio" not in merged
    assert "quillville.open_cast" not in merged
    assert "app.open_weather" not in merged
    # An id this build merely does not know is still preserved (multi-vintage).
    assert merged["some.newer_sibling_command"] == "Ctrl+Alt+Shift+F7"
    assert is_retired_command("quillville.open_transcribe")
    assert not is_retired_command("app.open_media_player")
