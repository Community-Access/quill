"""GATE-DOCMENU for QUILL Cast: what its changelog and guide promise is on the menus.

Jeff, 2026-10-16: changelogs and guides promised commands he could not find in
the menus of the running app. This builds Cast's real menu bar in memory -- the
real ``PodcastsAppFrame`` over an empty data folder, with the release gates of a
public build, so it is the menu bar a new install opens with -- and asks the
shared reader in ``menu_claims`` which menu paths and name-beside-key claims in
the user-facing changelog and the user guide that menu bar does not keep.

Two windows' menus count, because the guide teaches both: the main window's,
and the Lineups window's (``quill.ui.lineups.menus.MENUS``, its whole menu bar
apart from the Window menu every peer window shares).

**Simple, Standard and Advanced.** A new install opens with Simple menus, which
leave out the rows a listener goes looking for once they know they exist; View >
Interface Profiles (Ctrl+Alt+Shift+G) shows more. The guide may teach such a row,
but an Advanced one only on a line that says so, because the row and its key are
both absent until then. Standard rows are most of the guide, which says so once
for each chapter or feature (and lists them all under Interface Profiles), so they
only have to exist. And since the guide promises that every hidden command still
answers from the Command Palette in Simple, one test holds the app to that.

**The 2.0 documents** describe the menus 2.0 shipped with, before 2.1 grouped
them, so they are read against the bar recorded then.

Not ``machine_global``: everything that would reach outside the process is
patched out before the frame is built -- the screen-reader bridge (the
announcement engine probes the live reader), app sounds, the tray icon, global
hotkeys and media keys, the launch-at-startup heal, the first-run window and
every network check. The frame is never shown.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.unit.docs.menu_claims import (
    ROOT,
    MenuItem,
    check_documents,
    items_from_wx_menu_bar,
    normalise,
)
from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

DOCS = [
    ROOT / "standalone" / "cast" / "docs" / "CHANGELOG.md",
    ROOT / "standalone" / "cast" / "docs" / "userguide.md",
    # The key card (#2217) names each command beside its key: the claim this gate reads.
    ROOT / "standalone" / "cast" / "docs" / "key-card.md",
    # Its What's new page, a copy of docs/release/whats-new (sync_whats_new_copies.py),
    # and the release notes and announcement for the coming release name menus too.
    ROOT / "standalone" / "cast" / "docs" / "whats-new-2.1.0.md",
    ROOT / "standalone" / "cast" / "docs" / "release-notes-2.1.0.md",
    ROOT / "standalone" / "cast" / "docs" / "announcement-2.1.md",
]

#: What 2.0 published, about the menus 2.0 has.
DOCS_2_0 = [
    ROOT / "standalone" / "cast" / "docs" / "whats-new-2.0.0.md",
    ROOT / "standalone" / "cast" / "docs" / "release-notes-2.0.md",
    ROOT / "standalone" / "cast" / "docs" / "announcement-2.0.md",
]
BAR_2_0 = ROOT / "tests" / "unit" / "apps" / "fixtures" / "cast_menus_before_regrouping.json"

#: Finding key -> why it is allowed. Keep it short and honest; fix the document
#: first.
ALLOW: dict[str, str] = {}

#: Keys Cast binds on purpose without a menu row: chord -> command name.
EXTRA_KEYS: dict[str, str] = {
    # Settings for This Podcast is a window with its own Save on Ctrl+S
    # (quill/ui/podcasts/show_settings_dialog.py); the guide's steps press it.
    "Ctrl+S": "Save",
}

#: Rows a profile hides that the Command Palette reaches under another name, or not at all,
#: with the reason. Everything else Simple mode hides must be a palette command.
PALETTE_EXCEPTIONS: dict[str, str] = {
    "clear all podcast data from this computer": (
        "the palette's name is Delete All Podcast Data... (podcasts.delete_all_data, "
        "shared with QUILL's Podcasts manager); same handler"
    ),
    "cancel pick up (escape)": "Escape does it; the palette's row leaves the key out",
    "redeem unlock code": (
        "a tester-only command, registered in developer builds only "
        "(quill/ui/main_frame_unlock_codes.py)"
    ),
}


class _SilentEngine:
    """Stands in for the announcement engine, which probes the live reader."""

    def __init__(self, *_a, **_k) -> None:
        pass

    def __getattr__(self, _name):
        return lambda *_a, **_k: None


def _lineups_window_items() -> list[MenuItem]:
    from quill.ui.lineups.menus import MENUS

    items: list[MenuItem] = []
    for title, rows in MENUS:
        items.append(MenuItem((title,)))
        items.extend(MenuItem((title, label), key) for verb, label, key, _help in rows if verb)
    return items


def _titles(bar) -> list[str]:
    """The menu bar's top-level titles, in order, as wx holds them (with &)."""
    return [bar.GetMenuLabel(index) for index in range(bar.GetMenuCount())]


def _control_clashes(frame) -> list[str]:
    """GATE-15 and GATE-14 over the main window's own controls.

    The shared walk (``test_menu_bar_versus_controls``) follows every child,
    and Cast's peer windows -- Now Playing above all -- are children of the
    main frame with menu bars of their own, so they are left out here: a
    letter in another window cannot take a key from this one.
    """
    from tests.unit.ui.test_menu_bar_versus_controls import _CONTROL_TYPES, _letter, _menu_letters

    def labels(window) -> list[str]:
        found = []
        for child in window.GetChildren():
            if isinstance(child, wx.TopLevelWindow):
                continue
            if isinstance(child, _CONTROL_TYPES):
                found.append(child.GetLabel())
            found.extend(labels(child))
        return found

    from quill.core.podcasts import transport_intent

    menus = _menu_letters(frame)
    shown = labels(frame)
    # A walk that saw nothing would pass everything; these are the four that moved.
    assert {"Stop", "Add Podcast...", "Find:", "Show &notes:"} <= set(shown), shown
    clashes = [
        f"{label!r} takes Alt+{_letter(label)} from {menus[_letter(label)]!r}"
        for label in [*shown, *transport_intent.label_samples()]
        if _letter(label) in menus
    ]
    seen: dict[str, str] = {}
    for label in shown:
        letter = _letter(label)
        if letter and seen.setdefault(letter, label) != label:
            clashes.append(f"{label!r} and {seen[letter]!r} both claim Alt+{letter}")
    return clashes


@pytest.fixture
def cast_menus(quill_data_dir: Path, monkeypatch: pytest.MonkeyPatch):
    """The menu items a new public install shows, in each mode, and its commands."""
    from tests.unit.apps.conftest import _close_cast_frame

    app = wx.GetApp() or shared_wx_app()  # held: an unreferenced App is collected
    from quill.apps.podcasts import PodcastsAppFrame
    from quill.core.podcasts import interface_profiles as profiles

    for name in (
        "_check_at_launch",
        "_start_folder_watching",
        "_maybe_resume_last_episode",
        "_maybe_check_updates_on_startup",
        "_cast_launch_notices",
        "_reload_global_hotkeys",
        "_say_launch_digest",
        "_register_media_keys",
        "_ensure_tray_icon",
        "_announce",
    ):
        monkeypatch.setattr(PodcastsAppFrame, name, lambda self, *a, **kw: None)
    monkeypatch.setattr(PodcastsAppFrame, "_register_tray_hotkey", lambda self, _chord: True)
    monkeypatch.setattr("quill.ui.app_shell.AnnouncementEngine", _SilentEngine)
    monkeypatch.setattr("quill.ui.app_shell.init_app_sound", lambda *_a, **_k: None)
    monkeypatch.setattr("quill.ui.app_sounds.apply", lambda *_a, **_k: None)
    monkeypatch.setattr(
        "quill.platform.windows.launch_heal.heal_in_background", lambda *_a, **_k: None
    )
    monkeypatch.setattr("quill.ui.podcasts.first_run_dialog.maybe_run_first_run", lambda h: False)
    monkeypatch.setattr("quill.ui.podcasts.interface_profiles.offer_once", lambda _host: None)
    monkeypatch.setattr("quill.ui.sync_places_command.sync_at_launch", lambda h: False)
    monkeypatch.setattr(
        "quill.ui.data_folder_dialog.surface_data_folder_startup", lambda *_a, **_k: None
    )
    monkeypatch.setattr("quill.ui.updates.started.confirm_for_shell", lambda *_a, **_k: None)
    # A public build's release gates, not the developer build the test session
    # runs as: an unreleased feature's rows are not on a new user's menus.
    monkeypatch.setattr("quill.core.feature_definition.is_dev_build", lambda: False)
    monkeypatch.setattr("quill.core.app_launcher.is_dev_build", lambda: False)

    previous_loop = wx.EventLoop.GetActive()
    loop = wx.GUIEventLoop()
    wx.EventLoop.SetActive(loop)
    frame = PodcastsAppFrame()
    try:
        lineups = _lineups_window_items()
        library = frame._podcast_library
        bars, titles = {}, {}
        for profile in profiles.BUILTINS:
            state = profiles.read(library, frame._cast_menu_mode())
            frame._podcast_history.menu_mode = profiles.switch(library, state, profile)
            frame._build_menu_bar()
            bars[profile] = items_from_wx_menu_bar(frame.frame.GetMenuBar()) + lineups
            titles[profile] = _titles(frame.frame.GetMenuBar())
            if profile == "simple":
                palette = {
                    normalise(command.title.removeprefix("Podcasts: "))
                    for command in frame.commands.list(frame.features)
                }
        yield SimpleNamespace(
            simple=bars["simple"],
            standard=bars["standard"],
            advanced=bars["advanced"],
            palette=palette,
            titles=(titles["simple"], titles["advanced"]),
            control_clashes=_control_clashes(frame.frame),
        )
    finally:
        assert app is not None
        from quill.ui.dialog_contract import set_transition_announcement_policy

        set_transition_announcement_policy(None)
        try:
            _close_cast_frame(frame, loop=loop)
        finally:
            wx.EventLoop.SetActive(previous_loop)


_WHERE = re.compile(r"^(?P<doc>[^:]+):(?P<line>\d+): ")


def _says_advanced(finding: str) -> bool:
    """Whether the section a finding comes from says the row is an Advanced one.

    An older version's changelog entry is a record of what changed then, so its path
    has to be right and nothing more.
    """
    where = _WHERE.match(finding)
    assert where is not None, finding
    path = ROOT / "standalone" / "cast" / "docs" / where["doc"]
    lines = path.read_text(encoding="utf-8").splitlines()
    number = int(where["line"])
    heading = re.compile(r"^#{1,3} ")
    start = next((at for at in range(number - 1, -1, -1) if heading.match(lines[at])), 0)
    end = next((at for at in range(number, len(lines)) if heading.match(lines[at])), len(lines))
    if where["doc"] == "CHANGELOG.md":
        versions = [at for at, line in enumerate(lines) if line.startswith("## ")]
        if number > versions[1]:
            return True
    return any("Advanced" in line for line in lines[start:end])


def test_a_new_install_opens_on_the_simple_menus(cast_menus) -> None:
    names = {" > ".join(item.path) for item in cast_menus.simple}
    assert "&View > Interface Profile&s..." in names
    assert "&View > Customi&ze Interface Profiles..." in names
    assert not any("Back Up My Podcasts" in name.replace("&", "") for name in names)
    assert len(cast_menus.advanced) > len(cast_menus.standard) > len(cast_menus.simple)


def test_cast_documents_promise_only_what_a_new_install_menu_shows(cast_menus) -> None:
    on_simple, used = check_documents(DOCS, cast_menus.simple, ALLOW, extra_keys=EXTRA_KEYS)
    on_standard, _ = check_documents(DOCS, cast_menus.standard, ALLOW, extra_keys=EXTRA_KEYS)
    on_advanced, _ = check_documents(DOCS, cast_menus.advanced, ALLOW, extra_keys=EXTRA_KEYS)
    advanced_only = set(on_standard) - set(on_advanced)
    findings = [f for f in on_standard if f not in advanced_only or not _says_advanced(f)]
    assert findings == [], "\n".join(findings)
    assert used == set(ALLOW), f"stale allowlist entries: {sorted(set(ALLOW) - used)}"


def test_the_2_0_documents_still_match_the_menus_2_0_had() -> None:
    # Two rows that bar was recorded without: one needs QUILL Transcribe, and the other
    # a build that can change its release channel.
    bar = [MenuItem(("Edit", "Dictate Here"), "Ctrl+F11"), MenuItem(("Help", "Release Channel"))]
    for row in json.loads(BAR_2_0.read_text(encoding="utf-8"))["bar"]:
        path, _, key = row.partition("\t")
        bar.append(MenuItem(tuple(path.split(" > ")), key))
    found, _ = check_documents(DOCS_2_0, bar + _lineups_window_items(), {}, extra_keys=EXTRA_KEYS)
    assert found == [], "\n".join(found)


def test_every_row_simple_mode_hides_is_a_palette_command(cast_menus) -> None:
    """The guide: "every Advanced command still works from the Command Palette"."""
    shown = {item.path for item in cast_menus.simple}
    names = {normalise(path[-1]) for path in shown}
    menus = {item.path[:size] for item in cast_menus.advanced for size in range(1, len(item.path))}
    hidden = {
        normalise(item.path[-1])
        for item in cast_menus.advanced
        if item.path not in menus and normalise(item.path[-1]) not in names
    }
    # "Arrange: Move Up" is how the palette names a row of a submenu.
    reached = cast_menus.palette | {name.rpartition(": ")[2] for name in cast_menus.palette}
    unreachable = sorted(hidden - reached - set(PALETTE_EXCEPTIONS))
    assert unreachable == [], f"Advanced rows no command reaches in Simple mode: {unreachable}"
    stale = sorted(set(PALETTE_EXCEPTIONS) - hidden)
    assert stale == [], f"stale palette exceptions: {stale}"


def test_cast_native_menu_rows_have_unique_access_letters(cast_menus) -> None:
    """Every menu and submenu, in both modes, after helper rows have been added.

    Each menu is its own access-key namespace (GATE-14). The Lineups window's
    rows are left out: they are another window's menu bar.
    """
    lineups = {item.path for item in _lineups_window_items()}
    for items in (cast_menus.simple, cast_menus.advanced):
        groups: dict[tuple[str, ...], list[str]] = {}
        for row in items:
            if row.path not in lineups:
                groups.setdefault(row.path[:-1], []).append(row.path[-1])
        assert groups.get(("&Episode",)) and groups.get(("Play&back",)), sorted(groups)
        for parent, labels in groups.items():
            keys: dict[str, str] = {}
            for label in labels:
                _, _, suffix = label.replace("&&", "").partition("&")
                if suffix:
                    key = suffix[0].casefold()
                    assert key not in keys, (parent, label, keys.get(key))
                    keys[key] = label


def test_the_bar_is_the_one_jeff_approved(cast_menus) -> None:
    """menus.md (2027-01-01): the order and the Alt letter of every menu.

    Folder starts in Standard and AI in Advanced, so they are on the second bar only.
    """
    simple, advanced = cast_menus.titles
    approved = [
        "&Podcasts",
        "Ed&it",
        "&View",
        "&Go",
        "&Folder",
        "&Episode",
        "Play&back",
        "&Transcript",
        "T&ools",
        "&AI",
        "&Window",
        "&Help",
    ]
    assert advanced == approved
    assert simple == [title for title in approved if title not in ("&Folder", "&AI")]


def test_no_main_window_control_takes_a_menu_letter(cast_menus) -> None:
    """GATE-15 at run time: Stop, Add Podcast and Show notes gave T, A and O
    to the Transcript, AI and Tools menus; nothing else may claim one either."""
    assert cast_menus.control_clashes == [], "\n".join(cast_menus.control_clashes)
