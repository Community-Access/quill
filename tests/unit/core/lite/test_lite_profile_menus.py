"""What each profile leaves in QUILL Lite's menus, and that it all comes back."""

from __future__ import annotations

from collections import Counter

import pytest

from quill.core.lite.command_areas import MENU_AREA, SUBMENU_SEP, area_for, visible_commands
from quill.core.lite.commands import COMMANDS
from quill.core.lite.features import AREAS, DEFAULT_OFF, PROFILES

_BY_ID = {profile.id: profile for profile in PROFILES}
_PRIVACY = "cmd_ai_privacy"
#: Never behind a switch: the way out, the way back in, and consent.
_ALWAYS = {
    "cmd_exit",
    "cmd_save",
    "cmd_open",
    "cmd_undo",
    "cmd_find",
    "cmd_preferences",
    "cmd_customize_features",
    "cmd_keyboard_manager",
    "cmd_user_guide",
    _PRIVACY,
}


def _rows(off: frozenset[str] | set[str]) -> list:
    return visible_commands(lambda area: area not in off)


def _handlers(rows: list) -> set[str]:
    return {row[3] for row in rows if row[4] not in {"sep", "sub"}}


def test_every_switchable_menu_is_a_real_menu():
    """A mistyped path is a menu no switch can reach, and nothing else says so."""
    assert set(MENU_AREA) <= {row[0] for row in COMMANDS}


@pytest.mark.parametrize("profile", PROFILES, ids=lambda profile: profile.id)
def test_nothing_a_profile_turns_off_is_left_in_the_menus(profile):
    rows = _rows(profile.disabled)
    left = [
        row[3]
        for row in COMMANDS
        if row[3] in _handlers(rows) and area_for(row[0], row[3]) in profile.disabled
    ]
    assert left == []
    assert _handlers(rows) >= _ALWAYS


@pytest.mark.parametrize("profile", PROFILES, ids=lambda profile: profile.id)
def test_the_menus_stay_tidy(profile):
    by_menu: dict[str, list] = {}
    for row in _rows(profile.disabled):
        by_menu.setdefault(row[0], []).append(row)
    for menu, rows in by_menu.items():
        kinds = [row[4] for row in rows]
        assert kinds[0] != "sep" and kinds[-1] != "sep", menu
        assert ("sep", "sep") not in set(zip(kinds, kinds[1:], strict=False)), menu
        letters = Counter(row[1][row[1].index("&") + 1].lower() for row in rows if "&" in row[1])
        assert [letter for letter, count in letters.items() if count > 1] == [], menu
        for row in rows:
            if row[4] == "sub":
                assert f"{menu}{SUBMENU_SEP}{row[1]}" in by_menu, row[1]


def test_notepad_and_wordpad_leave_out_what_they_say_they_do():
    notepad = _handlers(_rows(_BY_ID["notepad"].disabled))
    wordpad = _handlers(_rows(_BY_ID["wordpad"].disabled))
    extras = {
        "cmd_post_to_mastodon",
        "cmd_add_inline_note",
        "cmd_next_highlight",
        "cmd_check_this_file",
        "cmd_toggle_problems_pane",
        "cmd_toggle_fold",
        "cmd_snippet_gallery",
        "cmd_word_prediction",
        "cmd_run_replace_job",
    }
    assert not extras & notepad
    assert not extras & wordpad
    tables = {"cmd_insert_table", "cmd_table_next_cell"}
    assert not tables & notepad
    assert tables <= wordpad


def test_a_new_install_still_has_everything_it_had():
    """The four new switches start on, so only people who ask for less get less."""
    new = {"tables", "notes", "code_tools", "share"}
    assert new <= {area.id for area in AREAS}
    assert not new & DEFAULT_OFF
    for profile_id in ("recommended", "everything", "developer"):
        assert not new & _BY_ID[profile_id].disabled


def test_everything_on_is_the_table_itself():
    shown = [row for row in _rows(set()) if row[4] not in {"sep", "sub"}]
    table = [
        row for row in COMMANDS if row[4] not in {"sep", "sub"} and row[3] != "cmd_open_studio"
    ]
    assert Counter(r for r in shown if r[3] != "cmd_open_studio") == Counter(table)


def test_the_privacy_agreement_is_one_row_of_tools_while_ai_help_is_off():
    """Two submenus to reach one row; and it is never absent, nor there twice."""
    for profile in PROFILES:
        places = [(row[0], row[2]) for row in _rows(profile.disabled) if row[3] == _PRIVACY]
        menu = "&Tools" if "hosted_ai" in profile.disabled else "&Tools|&AI|Accounts and &Usage"
        assert places == [(menu, "Ctrl+Alt+Shift+K")], profile.id


def test_cloud_transcription_sits_with_dictation_while_ai_help_is_off():
    rows = _rows({"hosted_ai"})
    menus = [row[0] for row in rows if row[3] == "cmd_cloud_transcription_setup"]
    assert menus == ["&Tools|&Dictation"]
    assert not any(row[0].startswith("&Tools|&AI") for row in _rows(_BY_ID["recommended"].disabled))
    off = _handlers(_rows({"hosted_ai", "dictation"}))
    assert "cmd_cloud_transcription_setup" not in off
    assert _PRIVACY in off


def test_switching_an_area_off_and_on_again_restores_the_same_menus():
    before = _rows(set())
    for area in AREAS:
        assert _rows({area.id}) != before, area.id
    assert _rows(set()) == before


def test_the_quick_abbreviations_key_takes_nothing_else_away():
    """Alt+Shift+A flips that area while somebody types, so it owns only itself."""
    gone = _handlers(_rows(set())) - _handlers(_rows({"abbreviations"}))
    assert gone == {"cmd_manage_abbreviations"}


def test_the_problems_pane_leaves_and_returns_with_code_tools():
    """Its menu row is the only way to close it, so it cannot stay without one."""
    from types import SimpleNamespace
    from unittest.mock import Mock

    from quill.apps import lite_window_code_nav as nav

    mixin = next(
        value
        for value in vars(nav).values()
        if isinstance(value, type) and "apply_problems_pane_visibility" in vars(value)
    )
    state = {"shown": True}
    pane = SimpleNamespace(
        is_shown=lambda: state["shown"],
        has_focus=lambda: False,
        set_shown=lambda shown: state.update(shown=shown),
    )
    enabled = {"code_tools": False}
    frame = SimpleNamespace(
        app=SimpleNamespace(
            settings=SimpleNamespace(problems_pane_visible=True),
            feature_enabled=lambda area: enabled[area],
        ),
        _problems_pane=lambda create: pane,
        Layout=Mock(),
    )
    mixin.apply_problems_pane_visibility(frame)
    assert state["shown"] is False
    enabled["code_tools"] = True
    mixin.apply_problems_pane_visibility(frame)
    assert state["shown"] is True
