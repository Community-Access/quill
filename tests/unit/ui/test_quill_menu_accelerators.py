"""QUILL's own menu bar: every item reachable, no key wx cannot bind, none twice.

``test_menu_accelerators.py`` has walked Quill Radio's menu bar since 2026-08.
It only ever walked Radio's, and QUILL's bar -- 757 items, the largest in the
family -- was never looked at. It was carrying both faults that gate exists to
catch:

* **A key wx cannot bind.** ``view.split_preview`` was spelled
  ``"Ctrl+Shift+Backslash"``; wx has no name for that key, dropped the whole
  string, and left **View > Preview Side by Side** advertising a chord that
  could never fire. It announced itself only as one line in the startup log --
  "Unrecognized accel key 'Backslash', accel string ignored" -- which is the
  kind of evidence nobody is looking at.
* **A key claimed twice.** ``SIBLING_APP_ACCELERATORS`` moved onto F-keys to
  escape Quill Radio's quick-play favourites and put its third entry on
  ``power.count_occurrences``, so **Search > Count Occurrences** and
  **QuillVille > Open Quill Inkwell** shared Ctrl+Alt+Shift+F3 and one of them
  never fired.

**The third assertion is on as of 2026-09-10**, and two things had to change for
it to be true rather than merely enforced.

*A route is not always an accelerator.* 560 of QUILL's items had no chord and
were never going to get one: the one-level QUILL-key namespace is exhausted and
the plain-chord space went years ago. What they have instead is the **Alt path**
-- ``Alt+F, I, W`` reaches File > Import > Word Document -- advertised in
parentheses rather than after a tab, because wx parses post-tab text as a native
accelerator and an Alt path is not one (the same call #612 recorded for
QUILL-key chords). This gate used to look only for a tab, which is why it scored
44 already-complying QUILL-key items as gaps. It now accepts either.

*Every mnemonic in a popup has to be distinct*, or the path goes nowhere in
particular: Windows answers a duplicated letter by cycling rather than pressing.
There were **119 collisions across 30 popups** and GATE-14 could not see any of
them -- it scopes a ``wx.Dialog``/``wx.Frame`` subclass as one window, and this
menu bar is built across a dozen mixin methods, so every collision fell between
the scopes. The per-popup check below is that hole closed.

Both are held by ``quill/ui/menu_routes.py``, applied at the end of
``_build_menu_bar`` and again wherever a menu is rebuilt outside it. Radio's
fixture and QUILL's can merge now that both bars pass the same three rules; they
are still separate only because building the two frames costs different things.
"""

from __future__ import annotations

import collections
import re

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from tests.unit.ui.test_menu_accelerators import _items  # noqa: E402

#: Serialized onto one worker under ``-n --dist loadgroup``: this file uses
#: a real MainFrame: system-wide hotkeys and the screen-reader bridges.
#: See ``pytest_collection_modifyitems`` in ``tests/conftest.py``.
pytestmark = pytest.mark.machine_global

_TAB = chr(9)

#: A route advertised in the label rather than as a native accelerator:
#: "(Alt+F, I, W)", "(QUILL Key + S)", "(Alt+O, F, &R)". Anchored to the end so
#: a title that merely mentions a key in passing does not count.
_PARENTHESISED_ROUTE = re.compile(r"\((?:QUILL Key|Alt|Ctrl|Cmd|Shift)[^()]*\)\s*$")


def _advertises_a_route(label: str) -> bool:
    """Whether *label* tells the reader how to reach this item from the keyboard.

    Either half counts: a native accelerator after a tab, or an Alt path in
    parentheses. Both are global, both are typed rather than arrowed to, and the
    only reason there are two forms is that wx will not parse the second one as
    an accelerator.
    """
    if _TAB in label:
        return bool(label.split(_TAB, 1)[1].strip())
    return bool(_PARENTHESISED_ROUTE.search(label))


def _mnemonic(title: str) -> str:
    """The item's mnemonic letter, or "". ``&&`` is a literal ampersand."""
    index = 0
    while True:
        index = title.find("&", index)
        if index < 0 or index + 1 >= len(title):
            return ""
        if title[index + 1] == "&":
            index += 2
            continue
        return title[index + 1].upper()


@pytest.fixture(scope="module", params=["normal", "localgit", "workbench", "wordpress"])
def quill_menu_bar(tmp_path_factory, request):
    """QUILL's bar, in every arrangement: GitHub Workbench Mode moves rows between
    menus and adds one (quill/core/github/workbench_menu.py), and the WordPress
    and Forms switches add rows to File, Edit, View, Insert, Format and Tools
    (quill/core/wordpress/menu.py), so every rule here has to hold in each. The
    WordPress rows were never in this bar before: the test profile has the
    switch off, so a letter they took twice went unseen (how.md review 13).

    Since 2026-12-25 GitHub, WordPress and Forms are Quill GitHub's and
    QuillPress's: a public build of QUILL has none of their rows, so
    ``workbench`` and ``wordpress`` are built with those features unlocked
    (tests/pulled_out_features.py). ``normal`` is the bar the public gets. ``localgit`` is
    that bar with coding on, which is the only place Tools > Local Git shows."""
    app = shared_wx_app()
    from unittest.mock import patch

    from quill.ui.dialog_contract import set_transition_announcement_policy
    from quill.ui.main_frame import MainFrame

    # Startup runs the silent update check when auto_check_updates is on, which
    # is the shipped default -- so building the frame reaches api.github.com and
    # then lands its callback on a wx.App this fixture has already torn down.
    # A menu bar is not worth a network call; patch the one method rather than
    # reaching into settings, so nothing else about startup changes.
    # Module-scoped, so it is built (and torn down) outside any test's own
    # data folder: give those two moments one of their own, or the frame's
    # recovery and keymap saves land in the real profile
    # (tests/real_output_guard.py stops that). Each test in between has its
    # own folder from the conftest default.
    data = str(tmp_path_factory.mktemp("menu-bar-data"))
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("QUILL_DATA_DIR", data)
        mp.delenv("QUILL_DEV_BUILD", raising=False)
        if request.param in ("workbench", "wordpress"):
            from tests.pulled_out_features import (
                GITHUB_ONLY,
                PULLED_OUT_FEATURES,
                unlock_pulled_out_features,
            )

            unlock_pulled_out_features(
                mp, GITHUB_ONLY if request.param == "workbench" else PULLED_OUT_FEATURES
            )
        enabled = MainFrame._feature_enabled
        wordpress = request.param == "wordpress"
        localgit = request.param == "localgit"

        def feature_enabled(self, feature_id: str) -> bool:
            if wordpress and feature_id in ("core.wordpress", "core.forms"):
                return True
            if localgit and feature_id == "core.developer":
                return True
            return enabled(self, feature_id)

        with (
            patch.object(MainFrame, "check_for_updates", lambda self, **_kwargs: None),
            patch.object(MainFrame, "_feature_enabled", feature_enabled),
        ):
            frame = MainFrame()
            if request.param == "workbench":
                frame.toggle_github_workbench_mode()
                assert frame._github_workbench_mode, "GitHub is off in the test profile"
    bar = frame.frame.GetMenuBar()
    if request.param == "workbench":
        assert bar.FindMenu("GitHub") != -1
    else:
        assert bar.FindMenu("GitHub") == -1
    if request.param in ("normal", "localgit"):
        # Tools > Local Git, on its own, only where coding is on.
        tools = bar.GetMenu(bar.FindMenu("Tools"))
        assert (tools.FindItem("Local Git") != wx.NOT_FOUND) is localgit
        assert tools.FindItem("Git and GitHub") == wx.NOT_FOUND
    if wordpress:
        insert = bar.GetMenu(bar.FindMenu("Insert"))
        rows = [item.GetItemLabelText() for item in insert.GetMenuItems()]
        assert any(row.startswith("WordPress Block") for row in rows), rows
    bar._quill_main_frame = frame
    yield bar
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("QUILL_DATA_DIR", data)
        frame.frame.Destroy()
    # Building the frame installs a process-global dialog-transition policy;
    # leaving it set leaks this app's preference into every later test.
    set_transition_announcement_policy(None)
    del app


def test_every_enabled_menu_item_advertises_a_keyboard_route(quill_menu_bar) -> None:
    """The house rule, finally true of the biggest bar in the family.

    Walking a menu to discover there is no faster way in is a cost a listener
    pays on every visit. A disabled row is exempt -- there is nothing to reach.
    """
    missing = [
        where
        for where, label, enabled in _items(quill_menu_bar)
        if enabled and not _advertises_a_route(label)
    ]
    assert missing == [], "menu items with no keyboard route: " + "; ".join(missing)


def test_file_recovery_submenu_preserves_real_routes(quill_menu_bar) -> None:
    """Group new keyless commands without consuming Scribe and print routes."""
    from quill.ui.menu_routes import split_label, strip_mnemonic

    frame = quill_menu_bar._quill_main_frame
    file_menu = quill_menu_bar.GetMenu(quill_menu_bar.FindMenu("File"))
    ids = {
        int(frame._id_restore_backup),
        int(frame._id_restore_previous_version),
        int(frame._id_backup_family_settings),
        int(frame._id_restore_family_settings),
    }
    groups = [
        item
        for item in file_menu.GetMenuItems()
        if item.GetSubMenu() is not None
        and strip_mnemonic(split_label(item.GetItemLabel())[0]).startswith("Backups and Recovery")
    ]
    assert len(groups) == 1
    parent = groups[0]
    assert _mnemonic(parent.GetItemLabel())
    children = parent.GetSubMenu().GetMenuItems()
    assert {item.GetId() for item in children} == ids
    assert not ids.intersection(item.GetId() for item in file_menu.GetMenuItems())
    letters = [_mnemonic(item.GetItemLabel()) for item in children]
    assert all(letters) and len(set(letters)) == len(letters)
    assert all(_advertises_a_route(item.GetItemLabel()) for item in children if item.IsEnabled())
    # The existing full-bar gates check every item and every popup in all
    # four real menu arrangements, including Scribe and both print commands.


def test_every_advertised_key_is_one_wx_can_actually_bind(quill_menu_bar) -> None:
    unparsable = []
    for where, label, _enabled in _items(quill_menu_bar):
        if _TAB not in label:
            continue
        entry = wx.AcceleratorEntry()
        with wx.LogNull():
            if not entry.FromString(label):
                unparsable.append(f"{where} ({label.split(_TAB, 1)[1]})")
    assert unparsable == [], "wx cannot bind these: " + "; ".join(unparsable)


def test_no_two_menu_items_claim_the_same_key(quill_menu_bar) -> None:
    """Compared canonically -- wx ignores the order the modifiers are written in."""
    from quill.core.keymap_query import canonical_binding

    claimed = collections.defaultdict(list)
    for where, label, _enabled in _items(quill_menu_bar):
        if _TAB in label:
            accel = label.split(_TAB, 1)[1].strip()
            claimed[canonical_binding(accel) or accel].append(where)
    duplicated = {key: where for key, where in claimed.items() if len(where) > 1}
    assert duplicated == {}, f"accelerators claimed twice: {duplicated}"


def test_no_popup_claims_one_alt_letter_twice(quill_menu_bar) -> None:
    """The hole GATE-14's per-class scoping leaves.

    An Alt path is only a route if each letter along it resolves to one item.
    Windows cycles focus between duplicates instead of pressing, so one of the
    pair silently cannot be reached and nothing announces the loss -- and the
    access-key gate cannot see it, because a menu bar built across a dozen mixin
    methods is a dozen scopes to that checker and one window to the user.
    """
    collisions: list[str] = []

    def walk(menu, path: str) -> None:
        claimed: dict[str, list[str]] = collections.defaultdict(list)
        for item in menu.GetMenuItems():
            if item.IsSeparator():
                continue
            title = item.GetItemLabel().split(_TAB, 1)[0]
            letter = _mnemonic(title)
            if letter:
                claimed[letter].append(title)
            submenu = item.GetSubMenu()
            if submenu is not None:
                walk(submenu, f"{path} > {title}")
        for letter, titles in sorted(claimed.items()):
            if len(titles) > 1:
                collisions.append(f"{path} :: {letter} -> {titles}")

    top: dict[str, list[str]] = collections.defaultdict(list)
    for index in range(quill_menu_bar.GetMenuCount()):
        label = quill_menu_bar.GetMenuLabel(index)
        letter = _mnemonic(label)
        if letter:
            top[letter].append(label)
        walk(quill_menu_bar.GetMenu(index), label)
    for letter, labels in sorted(top.items()):
        if len(labels) > 1:
            collisions.append(f"(menu bar) :: {letter} -> {labels}")

    assert collisions == [], "one Alt letter, two items: " + "; ".join(collisions)


def test_every_menu_item_has_a_mnemonic_at_all(quill_menu_bar) -> None:
    """166 had none -- the fonts, the point sizes, the colours, the languages.

    Rows of data rather than commands, which is why nobody wrote a mnemonic for
    them, and a row you cannot type a letter at is a row you have to arrow to.

    One exception, and it is arithmetic rather than taste: a popup with more
    rows than the 36 letters and digits cannot seat them all, so as many rows
    as it is over may go without -- GATE-14's "silence beats a duplicate" --
    but only rows holding a real accelerator, which are never arrowed to.
    The File menu is the one that is over (Open from Clipboard, 2026-10).
    """
    missing: list[str] = []
    capacity = 36  # A-Z and 0-9, menu_routes._CANDIDATES

    def walk(menu, path: str) -> None:
        items = [item for item in menu.GetMenuItems() if not item.IsSeparator()]
        allowance = max(0, len(items) - capacity)
        for item in items:
            title, _sep, accel = item.GetItemLabel().partition(_TAB)
            if not _mnemonic(title):
                if allowance and accel.strip():
                    allowance -= 1
                else:
                    missing.append(f"{path} > {title}")
            submenu = item.GetSubMenu()
            if submenu is not None:
                walk(submenu, f"{path} > {title}")

    for index in range(quill_menu_bar.GetMenuCount()):
        walk(quill_menu_bar.GetMenu(index), quill_menu_bar.GetMenuLabel(index))
    assert missing == [], "menu items with no Alt letter: " + "; ".join(missing)


def test_file_exit_keeps_x(quill_menu_bar) -> None:
    """Alt+F, X closes a Windows program; QUILL must answer it the same way.

    Family rule 1: Microsoft's key wins for a function both editors have. When
    File > Recent Documents arrived, the resolver let an earlier File item take
    the X and Exit was left with no letter at all.
    """
    file_menu = quill_menu_bar.GetMenu(quill_menu_bar.FindMenu("File"))
    found = {}
    for item in file_menu.GetMenuItems():
        if item.IsSeparator():
            continue
        title = item.GetItemLabel().split(_TAB, 1)[0]
        found[title.replace("&", "")] = _mnemonic(title)
    exit_title = next(t for t in found if t.startswith("Exit"))
    assert found[exit_title] == "X", "; ".join(f"{t}={m}" for t, m in found.items())
    export_title = next(t for t in found if t.startswith("Export"))
    assert found[export_title] == "E", "; ".join(f"{t}={m}" for t, m in found.items())


def test_file_print_keeps_p(quill_menu_bar) -> None:
    """Alt+F, P prints in every Windows program (family rule 1).

    When File gained Open from Clipboard it held 37 rows for 36 letters and
    digits, and Print -- a row with no letter written into it -- was the one the
    resolver left without. It now writes its P, so it is seated first.
    """
    file_menu = quill_menu_bar.GetMenu(quill_menu_bar.FindMenu("File"))
    titles = {
        item.GetItemLabel().split(_TAB, 1)[0]
        for item in file_menu.GetMenuItems()
        if not item.IsSeparator()
    }
    print_title = next(t for t in titles if t.replace("&", "").startswith("Print..."))
    assert _mnemonic(print_title) == "P", sorted(titles)


def test_the_preferences_hub_has_a_way_in(quill_menu_bar, monkeypatch) -> None:
    """Ctrl+, opens Settings directly, so the hub needs its own row and key.

    Task Recipes and Working Modes, GLOW and every Quillin preference page live
    only in the hub; from 6d1bc9e until 2026-10 nothing opened it.
    """
    from quill.ui.main_frame import MainFrame

    def find(menu):
        for item in menu.GetMenuItems():
            if item.GetItemLabelText().startswith("More Preferences..."):
                return item
            if item.GetSubMenu() is not None:
                found = find(item.GetSubMenu())
                if found is not None:
                    return found
        return None

    item = find(quill_menu_bar.GetMenu(quill_menu_bar.FindMenu("Tools")))
    assert item is not None
    assert "(QUILL Key + O)" in item.GetItemLabel()
    item_id = item.GetId()
    opened: list[bool] = []
    monkeypatch.setattr(MainFrame, "open_preferences", lambda self: opened.append(True))
    event = wx.CommandEvent(wx.EVT_MENU.typeId, item_id)
    quill_menu_bar.GetFrame().GetEventHandler().ProcessEvent(event)
    assert opened == [True]


def test_the_wordpress_keys_show_beside_their_rows(quill_menu_bar) -> None:
    """A two-press key goes in brackets, never after the tab (wordpress.md 19).

    After the tab wx would try to parse "Ctrl+Alt+Shift+Grave, O" as one
    accelerator and drop it; in brackets it is text, and the WordPress keys
    layer (main_frame_wordpress.py) is what runs it. Built straight from the
    rows, because a fresh test profile has the WordPress feature off.
    """
    from quill.core.wordpress.menu import WORDPRESS_ROWS

    frame = quill_menu_bar._quill_main_frame
    menu = frame._fill_wordpress_menu(wx.Menu(), WORDPRESS_ROWS)
    labels = [item.GetItemLabel() for item in menu.GetMenuItems()]
    assert "&Open Page or Post... (Ctrl+Alt+Shift+Grave, O)" in labels
    assert "Switc&h Site... (Ctrl+Alt+Shift+Grave, S)" in labels
    assert "&Sites... (Ctrl+Alt+Shift+Grave, Shift+S)" in labels
    assert not [label for label in labels if chr(9) in label and "Grave" in label]


def test_two_keys_that_did_nothing_now_run_their_command(quill_menu_bar) -> None:
    """QUILL key, C had no command behind it; Alt+F1 was registered keyless."""
    commands = quill_menu_bar._quill_main_frame.commands
    assert commands.keybinding_for("help.why_unavailable") == "Alt+F1"
    assert commands.get("edit.copy_selection_for_email") is not None


def test_copy_selection_for_email_copies_the_selection(quill_menu_bar, monkeypatch) -> None:
    from quill.ui.main_frame import MainFrame

    command = quill_menu_bar._quill_main_frame.commands.get("edit.copy_selection_for_email")
    assert command.handler.__func__ is MainFrame.copy_as_email_body

    class _Editor:
        def GetValue(self) -> str:  # noqa: N802 - wx spelling
            return "Dear Sam, the meeting moved. Thanks."

        def GetSelection(self) -> tuple[int, int]:  # noqa: N802 - wx spelling
            return (0, 8)

    class _Clipboard:
        def Open(self) -> bool:  # noqa: N802 - wx spelling
            return True

        def SetData(self, data) -> None:  # noqa: N802 - wx spelling
            copied.append(data.GetText())

        def Close(self) -> None:  # noqa: N802 - wx spelling
            pass

    copied: list[str] = []
    monkeypatch.setattr(wx, "TheClipboard", _Clipboard())
    frame = MainFrame.__new__(MainFrame)
    frame.editor = _Editor()
    frame.document = None
    frame.settings = type("S", (), {"content_handoff_format": "text"})()
    frame._set_status = lambda _message: None
    frame.copy_as_email_body()
    assert copied and copied[0].strip() == "Dear Sam"


def test_every_menu_item_is_in_the_command_palette(quill_menu_bar) -> None:
    """Typing a menu item's name in the palette always finds it.

    The palette lists the command registry, and a menu item built with only a
    wx id and a handler was never in it -- reachable by the menu and its key,
    invisible to the one surface whose promise is "every command".
    ``quill.ui.palette_menu_reach`` adds those items under their menu path when
    the palette opens; this is the check that nothing is left out.
    """
    from quill.ui.palette_menu_reach import MENU_COMMAND_PREFIX, walk_menu_items

    frame = quill_menu_bar._quill_main_frame
    frame._register_menu_palette_rows()
    covered = set(frame._command_to_menu_id_map().values())
    registered = {command.id for command in frame.commands.list()}
    missing = [
        " > ".join(path)
        for path, item in walk_menu_items(quill_menu_bar)
        if item.GetId() not in covered and f"{MENU_COMMAND_PREFIX}{item.GetId()}" not in registered
    ]
    assert missing == []
    menu_rows = [c for c in frame.commands.list() if c.id.startswith(MENU_COMMAND_PREFIX)]
    assert all(" > " in c.title for c in menu_rows)
    # Rebuilding replaces rather than piles up.
    frame._register_menu_palette_rows()
    again = [c for c in frame.commands.list() if c.id.startswith(MENU_COMMAND_PREFIX)]
    assert len(again) == len(menu_rows)


def test_the_say_rows_sit_where_the_guide_says(quill_menu_bar) -> None:
    """Edit > Clipboard, Navigate, Window and Help (main_frame_say_commands.py).

    Placed from the Forms hook rather than the menu builder, so this is what
    proves the hook ran and found each menu by its title.
    """
    from quill.ui.main_frame_say_commands import SAY_ROWS

    frame = quill_menu_bar._quill_main_frame
    for place, title in (
        ("edit", "Edit"),
        ("navigate", "Navigate"),
        ("window", "Window"),
        ("help", "Help"),
    ):
        menu = quill_menu_bar.GetMenu(quill_menu_bar.FindMenu(title))
        for command_id, _label, _handler in SAY_ROWS[place]:
            item = menu.FindItemById(frame._say_ids[command_id])
            assert item is not None, (title, command_id)
            assert frame.commands.get(command_id) is not None, command_id
    say = quill_menu_bar.FindItemById(frame._say_ids["edit.say_clipboard"])
    assert say.GetItemLabel().endswith("\tAlt+Shift+Home")


# --- #1703: Ctrl+Alt+F2 reaches Get Help from Support, never Next Bookmark (F2) ---
# #1703: Ctrl+Alt+F2 reaches Get Help from Support, never Next Bookmark (F2).
#
# The CI keyboard run once heard "No bookmarks in this document" after sending
# Ctrl+Alt+F2, which is what bare F2 says. The cause turned out to be how the
# runner sent the keys (``tests/uia/test_core_tasks_keyboard.py`` now holds Ctrl
# and Alt down explicitly), and ``test_keymap_accelerators.py`` pins the parser.
# This file pins the rest of the path on a real frame: the accelerator table
# QUILL installs gives the chord its own entry on the Get Help from Support row,
# the row runs ``report_bug``, and neither key hook in front of the table takes
# the key for itself.
# These run on the same real frame as the menu-bar rules above, so they add
# no second file to the serialized machine_global group.


@pytest.fixture
def frame(quill_menu_bar):
    """The real MainFrame behind each arrangement of the bar."""
    return quill_menu_bar._quill_main_frame


def _installed_entries(frame, monkeypatch) -> list[tuple[int, int, int]]:
    """``(flags, key, menu id)`` for every entry QUILL puts in its table."""
    captured: list[object] = []
    monkeypatch.setattr(frame, "_set_accelerator_base", lambda entries: captured.extend(entries))
    frame._apply_accelerators()
    return [(e.GetFlags(), e.GetKeyCode(), e.GetCommand()) for e in captured]


def _menu_rows_on_f2(frame) -> dict[int, list[str]]:
    """Every menu row whose label carries an F2 key, by its accelerator flags."""
    found: dict[int, list[str]] = {}

    def walk(menu) -> None:
        for item in menu.GetMenuItems():
            if item.GetSubMenu() is not None:
                walk(item.GetSubMenu())
                continue
            accel = item.GetAccel()
            if accel is not None and accel.GetKeyCode() == wx.WXK_F2:
                found.setdefault(accel.GetFlags(), []).append(item.GetItemLabelText())

    bar = frame.frame.GetMenuBar()
    for index in range(bar.GetMenuCount()):
        walk(bar.GetMenu(index))
    return found


def test_the_chord_has_one_entry_and_it_is_the_support_row(frame, monkeypatch) -> None:
    ids = frame._command_to_menu_id_map()
    entries = _installed_entries(frame, monkeypatch)
    chord = wx.ACCEL_CTRL | wx.ACCEL_ALT
    on_chord = [menu_id for flags, key, menu_id in entries if (flags, key) == (chord, wx.WXK_F2)]
    assert on_chord == [int(ids["help.report_bug"])]
    # The menu bar's own accelerators, from the labels, agree: the chord is the
    # support row and bare F2 is Next Bookmark, and nothing else claims either.
    rows = _menu_rows_on_f2(frame)
    assert rows[chord] == ["Get Help from Support..."]
    assert rows[wx.ACCEL_NORMAL] == ["Next Bookmark"]


def test_the_support_row_runs_get_help_from_support(frame, monkeypatch) -> None:
    ran: list[str] = []
    monkeypatch.setattr(frame, "report_bug", lambda: ran.append("report_bug"))
    monkeypatch.setattr(frame, "next_bookmark", lambda *a, **k: ran.append("next_bookmark"))
    menu_id = int(frame._command_to_menu_id_map()["help.report_bug"])
    event = wx.CommandEvent(wx.wxEVT_MENU, menu_id)
    event.SetEventObject(frame.frame)
    frame.frame.GetEventHandler().ProcessEvent(event)
    assert ran == ["report_bug"]


class _Key:
    """A Ctrl+Alt+F2 key event, as the two char hooks read one."""

    def __init__(self) -> None:
        self.skipped = False

    def GetKeyCode(self) -> int:
        return wx.WXK_F2

    def GetUnicodeKey(self) -> int:
        return wx.WXK_NONE

    def ControlDown(self) -> bool:
        return True

    def AltDown(self) -> bool:
        return True

    def ShiftDown(self) -> bool:
        return False

    def CmdDown(self) -> bool:
        return True

    def MetaDown(self) -> bool:
        return False

    def GetModifiers(self) -> int:
        return wx.MOD_CONTROL | wx.MOD_ALT

    def HasAnyModifiers(self) -> bool:
        return True

    def Skip(self, skip: bool = True) -> None:
        self.skipped = skip


def test_no_key_hook_takes_the_chord_before_the_table(frame, monkeypatch) -> None:
    """Both hooks must pass Ctrl+Alt+F2 on (Skip), so the accelerator fires."""
    ran: list[str] = []
    monkeypatch.setattr(frame, "next_bookmark", lambda *a, **k: ran.append("next_bookmark"))
    monkeypatch.setattr(frame, "report_bug", lambda: ran.append("report_bug"))
    monkeypatch.setattr(frame, "_focus_is_in_document_surface", lambda: True)
    for hook in (frame._on_char_hook, frame._on_editor_char_hook):
        key = _Key()
        hook(key)
        assert key.skipped, f"{hook.__name__} swallowed Ctrl+Alt+F2"
    assert ran == []
