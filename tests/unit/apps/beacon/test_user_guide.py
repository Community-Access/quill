"""QuillBeacon's user guide teaches only keys and menu rows that exist (GATE-BEACON-GUIDE).

The family's documentation-chord gates read the two editors' guides against
QUILL's keymap; QuillBeacon binds its keys on its own menu bar and palette, so
its guide is checked here, against the real :class:`BeaconFrame`:

* every chord the guide writes is one Beacon binds (a menu row, a palette
  command, the player's chapter keys) or one Windows owns (a short, reasoned
  list) -- a stale chord is a key that does nothing, or something else;
* every ``**Menu > Row**`` the guide names is a real row, and a chord written
  beside it is *that row's* chord, which is the misattribution a bound-chord
  check alone cannot see (the GATE-DOCKEY lesson);
* the keyboard reference lists every menu row that has a key, with that key;
* every link in the guide resolves, and Help > User Guide finds the guide.
"""

from __future__ import annotations

import re
import tempfile
from pathlib import Path

import pytest

wx = pytest.importorskip("wx")

_ROOT = Path(__file__).resolve().parents[4]
_DOCS = _ROOT / "standalone" / "beacon" / "docs"
_GUIDE = _DOCS / "userguide.md"

_MENUS = ("File", "Edit", "View", "Media", "Tools", "Sync", "Assist", "Help")
_MODIFIERS = ("ctrl", "alt", "shift")

#: Chords the guide may name that no Beacon menu row binds, each for a reason.
_NOT_BEACONS: dict[str, str] = {
    "shift+f10": "Windows opens the focused control's context menu",
    "ctrl+space": "the list control's own multiple selection",
    "shift+up": "the list control's own multiple selection",
    "shift+down": "the list control's own multiple selection",
    "ctrl+up": "the list control's own focus move",
    "ctrl+down": "the list control's own focus move",
    "alt+h": "opens the Help menu by its access key",
    "alt+d": "the confirmations' Delete button access key (SetOKCancelLabels)",
}

_CHORD = re.compile(r"(?<![A-Za-z])((?:Ctrl|Alt|Shift)(?:\+(?:Ctrl|Alt|Shift))*\+[A-Za-z0-9.,]+)")


def _norm(chord: str) -> str:
    chord = chord.strip()
    if len(chord.rsplit("+", 1)[-1]) > 1:
        chord = chord.rstrip(".,")  # sentence punctuation, not a key
    return chord.replace(" ", "").lower()


def _row_text(label: str) -> tuple[str, str]:
    """(row name as the guide writes it, chord or "") for a menu label."""
    text, _, chord = label.replace("&", "").partition("\t")
    text = re.sub(r"\s*\((?:Alt|Ctrl)\+[^)]*\)$", "", text)  # "Release Channel... (Alt+H, N)"
    return text.strip(), chord.strip()


@pytest.fixture
def menu_rows(wx_session_app, wx_call_after, monkeypatch) -> dict[str, str]:
    """``"Tools > Delete Trail..." -> "Alt+Shift+Delete"`` for every row of the real
    menu bar, plus ``"(palette)"``: every Command Palette shortcut, joined by ``|``."""
    monkeypatch.setenv("QUILLBEACON_DATA", tempfile.mkdtemp())
    wx_call_after(lambda *_a, **_k: None)
    from quill.apps.beacon import app as appmod

    for name in ("_start_tray", "_start_capture_bridge", "_setup_auto_sync"):
        monkeypatch.setattr(appmod.BeaconFrame, name, lambda self: None)
    frame = appmod.BeaconFrame()
    rows: dict[str, str] = {}

    def walk(menu, path: str) -> None:
        for item in menu.GetMenuItems():
            if item.IsSeparator():
                continue
            name, chord = _row_text(item.GetItemLabel())
            if item.GetSubMenu():
                walk(item.GetSubMenu(), f"{path} > {name}")
            else:
                rows[f"{path} > {name}"] = chord

    seen: list[list] = []

    class _Palette:
        def __init__(self, _parent, cmds):
            seen.append(cmds)

        def ShowModal(self):  # noqa: N802 - wx's name
            return wx.ID_CANCEL

        def Destroy(self):  # noqa: N802 - wx's name
            pass

    monkeypatch.setattr(appmod, "CommandPalette", _Palette)
    try:
        bar = frame.GetMenuBar()
        for index in range(bar.GetMenuCount()):
            walk(bar.GetMenu(index), bar.GetMenuLabelText(index))
        frame._on_palette(None)
        rows["(palette)"] = "|".join(c.shortcut for c in seen[0])
    finally:
        frame.Close()
        if frame:
            frame.Destroy()
    return rows


def _guide() -> str:
    return _GUIDE.read_text(encoding="utf-8")


def _bound(menu_rows: dict[str, str]) -> set[str]:
    from quill.apps.beacon.player import chapter_key_direction

    bound = {_norm(c) for path, c in menu_rows.items() if c and path != "(palette)"}
    bound |= {_norm(c) for c in menu_rows["(palette)"].split("|") if c}
    # The player's chapter keys, bound in its own window rather than on a menu.
    assert chapter_key_direction(ord("."), ctrl=True, shift=True, alt=False) == 1
    assert chapter_key_direction(ord(","), ctrl=True, shift=True, alt=False) == -1
    return bound | {"ctrl+shift+.", "ctrl+shift+,"}


def test_every_chord_the_guide_teaches_is_bound(menu_rows):
    bound = _bound(menu_rows)
    stale = []
    for line_no, line in enumerate(_guide().splitlines(), 1):
        for match in _CHORD.finditer(line):
            chord = _norm(match.group(1))
            if chord.rsplit("+", 1)[-1] in _MODIFIERS:
                continue  # prose about a modifier ("a Ctrl+Alt key"), not a chord
            if chord not in bound and chord not in _NOT_BEACONS:
                stale.append(f"line {line_no}: {match.group(1)}")
    assert stale == [], "chords the guide teaches that nothing binds: " + "; ".join(stale)


def test_every_menu_path_the_guide_names_is_a_real_row_with_that_chord(menu_rows):
    menus = "|".join(_MENUS)
    path = re.compile(rf"\*\*((?:{menus}) > [^*]+?)\*\*(?:\s*\(\*\*([^*]+)\*\*\))?")
    text = " ".join(_guide().split())  # a path may wrap across lines
    wrong = []
    for match in path.finditer(text):
        name, chord = match.group(1), match.group(2)
        if name in menu_rows:
            if chord and _norm(chord) != _norm(menu_rows[name]):
                wrong.append(f"{name} is {menu_rows[name]}, not {chord}")
        elif not any(row.startswith(name + " > ") for row in menu_rows):  # a submenu
            wrong.append(f"no menu row {name}")
    assert wrong == [], "; ".join(wrong)


def _reference_rows() -> dict[str, str]:
    text = _guide().split("## Keyboard reference", 1)[1].split("\n## ", 1)[0]
    rows = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 2 and " > " in cells[0]:
            rows[cells[0]] = cells[1]
    return rows


def test_the_keyboard_reference_matches_the_menu_bar(menu_rows):
    reference = _reference_rows()
    keyed = {p: c for p, c in menu_rows.items() if c and p != "(palette)"}
    assert {p: _norm(c) for p, c in reference.items()} == {p: _norm(c) for p, c in keyed.items()}


def test_the_guide_names_the_new_trail_and_collection_commands():
    text = " ".join(_guide().split())
    for phrase in (
        "**Tools > Delete Collection...** (**Alt+Delete**)",
        "**Tools > Rename Trail...** (**Alt+Shift+F2**)",
        "**Tools > Delete Trail...** (**Alt+Shift+Delete**)",
        "**Ctrl+Z** puts the trail back",
        "**Ctrl+Z** puts the collection back",
    ):
        assert phrase in text, phrase


def test_every_link_in_the_guide_resolves():
    html_ids = {}

    def ids(page: Path) -> set[str]:
        if page not in html_ids:
            html_ids[page] = set(re.findall(r'id="([^"]+)"', page.read_text(encoding="utf-8")))
        return html_ids[page]

    guide_html = _DOCS / "userguide.html"
    broken = []
    for target in re.findall(r"\]\(([^)\s]+)\)", _guide()):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        page_name, _, anchor = target.partition("#")
        page = _DOCS / page_name if page_name else guide_html
        if not page.is_file():
            broken.append(target)
        elif anchor and anchor not in ids(page):
            broken.append(target)
    assert broken == [], "links in the guide that go nowhere: " + ", ".join(broken)


def test_help_user_guide_finds_the_guide():
    from quill.ui.whats_new import find_doc

    found = find_doc("beacon", "userguide", folders=[])
    assert found is not None and found.parent == _DOCS
    assert found.name == "userguide.html"


def test_help_user_guide_opens_it_and_says_so(tmp_path):
    from quill.ui.whats_new import open_app_document

    said: list[str] = []
    urls: list[str] = []
    opened = open_app_document(
        "beacon",
        "userguide",
        "QuillBeacon User Guide",
        said.append,
        folders=[],
        open_url=lambda url: urls.append(url) or True,
    )
    assert opened and urls == [(_DOCS / "userguide.html").as_uri()]
    assert said == ["Opened QuillBeacon User Guide in your browser"]
