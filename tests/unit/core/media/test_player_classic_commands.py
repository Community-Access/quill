"""Classic's actual dispatcher and guide share one authoritative command table."""

from quill.core.media.player_classic_commands import (
    ALL,
    DECK,
    EQ,
    PLAYLIST,
    RECOVERY,
    Command,
    guide_rows,
    key_command,
)


def test_recovery_and_preferences_available_in_every_context():
    for context in (DECK, PLAYLIST, EQ, "Library", "Chapters"):
        for key, action in (
            (RECOVERY, "restore"),
            ("Ctrl+P", "preferences"),
            ("Ctrl+Comma", "preferences"),
            ("F1", "help"),
        ):
            assert key_command(key, context).action == action


def test_context_specific_playlist_and_equalizer_collisions():
    assert key_command("Ctrl+O", PLAYLIST).action == "open_playlist"
    assert key_command("Ctrl+O", DECK) is None
    assert key_command("Ctrl+S", PLAYLIST).action == "save_playlist"
    assert key_command("Ctrl+S", EQ).action == "eq_presets"
    assert key_command("S", EQ).action == "eq_presets"
    assert key_command("S", DECK) is None
    assert key_command("Ctrl+A", PLAYLIST).action == "select_all"
    assert key_command("Ctrl+A", DECK).action == "ontop"
    assert key_command("Tab", DECK) is None
    assert key_command("Tab", EQ).action == "eq_boost_down"


def test_all_twenty_band_keys_and_alt_toggles():
    for i, (up, down) in enumerate(zip("1234567890", "QWERTYUIOP", strict=True)):
        assert key_command(up, EQ).action == f"eq_up_{i}"
        assert key_command(down, EQ).action == f"eq_down_{i}"
    for key, action in (
        ("Alt+E", "playlist"),
        ("Alt+G", "equalizer"),
        ("Alt+L", "library"),
        ("Alt+W", "deck"),
        ("Ctrl+Alt+Shift+F5", "chapters"),
    ):
        assert key_command(key, DECK).action == action


def test_search_respects_scope_and_current_metadata():
    extra = (
        Command("Ctrl+S", "", "Save Playlist", ALL),
        Command("Ctrl+Alt+F12", "", "User key override", ALL),
    )
    rows = guide_rows(EQ, False, "Ctrl+S", extra)
    assert rows and all(row.description != "Save Playlist" for row in rows)
    assert any(row.action == "eq_presets" for row in rows)
    rows = guide_rows(PLAYLIST, True, "user key", extra)
    assert rows[0].key == "Ctrl+Alt+F12"
    assert all(r.context in (DECK, ALL) for r in guide_rows(DECK, False, ""))


def test_ordinary_unsupported_keys_not_claimed_as_classic():
    assert key_command("Ctrl+E", PLAYLIST) is None  # no physical rename
    assert key_command("A", EQ).action == "eq_auto"  # stops or starts saved sound loading
    assert key_command("Alt+F4", DECK) is None  # OS close


def test_f1_lists_both_keys_for_checked_chapters_in_every_window():
    for context in (DECK, PLAYLIST, EQ, "Library"):
        assert key_command("Ctrl+Alt+T", context).action == "chapters"
        # The menu's own row for the key (the tabs) gives way to what it does here.
        extra = (Command("Ctrl+Alt+T", "", "Tabs (Chapters, Bookmarks and Audio)", ALL),)
        rows = guide_rows(context, False, "Ctrl+Alt+T", extra)
        assert [row.description for row in rows] == ["Open Play Checked Chapters."]


def test_recovery_chord_is_not_a_player_or_system_wide_binding():
    from quill.core.app_keymaps import APP_KEYMAPS
    from quill.core.family_chords import DEFAULT_GLOBAL_HOTKEYS, SHOW_HIDE_DEFAULTS, snapshot_chords
    from quill.core.keymap_query import canonical_binding
    from quill.core.media.player_classic_commands import RECOVERY

    key = canonical_binding(RECOVERY)
    assert key not in {canonical_binding(v) for v in APP_KEYMAPS["player"].values()}
    assert key not in {
        canonical_binding(v) for v in (DEFAULT_GLOBAL_HOTKEYS | SHOW_HIDE_DEFAULTS).values()
    }
    rows = [row for row in snapshot_chords() if row.app == "QUILL Player"]
    assert [row.where for row in rows if canonical_binding(row.chord) == key] == [
        "apps/player_menus.py Classic Keyboard Mode"
    ]


def test_checked_chapter_shortcut_is_shared_and_reservations_stay_intact():
    from quill.core.app_keymaps import APP_KEYMAPS
    from quill.core.family_chords import (
        DEFAULT_GLOBAL_HOTKEYS,
        SHOW_HIDE_DEFAULTS,
        every_default_chord,
    )
    from quill.core.keymap_query import canonical_binding

    checked = "Ctrl+Alt+Shift+F5"
    for context in (DECK, PLAYLIST, EQ, "Library"):
        assert key_command(checked, context).action == "chapters"
        assert key_command("Ctrl+Alt+Shift+X", context) is None
        rows = guide_rows(context, False, checked)
        assert len(rows) == 1 and rows[0].action == "chapters"
    # The existing chapter picker itself must not advertise a nested picker.
    assert not guide_rows("Chapters", False, checked)
    assert any(row.action == "chapters" for row in guide_rows("Chapters", True, checked))
    assert canonical_binding(checked) not in {
        canonical_binding(value) for value in (DEFAULT_GLOBAL_HOTKEYS | SHOW_HIDE_DEFAULTS).values()
    }
    assert canonical_binding(checked) not in {
        canonical_binding(value)
        for app in ("player", "cast")
        for value in APP_KEYMAPS[app].values()
    }
    # The other review branch owns the menu rows. On integration only its
    # checked-chapter rows may claim the same shortcut as this Classic guide.
    assert all(
        "Play Checked Chapters" in row.where
        for row in every_default_chord()
        if row.app in {"QUILL Cast", "QUILL Player", "a QuillVille app"}
        and canonical_binding(row.chord) == canonical_binding(checked)
    )
