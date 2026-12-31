from types import SimpleNamespace

import pytest

from quill.core.media.checked_chapters import Interval, Plan, intervals

ROWS = tuple(Interval(str(i), i * 1000, (i + 1) * 1000) for i in range(5))


def test_current_unchecked_finishes_and_earlier_skips():
    plan = Plan.build(ROWS, {0, 2, 4}, 1700, finish_current=True)
    assert plan.segments == (ROWS[1], ROWS[2], ROWS[4])
    assert plan.begin(1700) == ("wait", None)
    assert plan.tick(2000) == ("wait", None)
    assert plan.tick(3000) == ("seek", 4000)
    assert plan.tick(3001) == ("wait", None)
    assert plan.tick(4010) == ("wait", None)
    assert plan.tick(5000) == ("stop", None)


def test_finish_current_even_if_only_earlier_checked():
    plan = Plan.build(ROWS, {0}, 1700, finish_current=True)
    assert plan.segments == (ROWS[1],)
    assert plan.tick(2000) == ("stop", None)


def test_start_now_includes_earlier_chapters():
    plan = Plan.build(ROWS, {0, 4}, 1700, finish_current=False)
    assert plan.begin(1700) == ("seek", 0)
    assert plan.tick(1701) == ("wait", None)
    assert plan.tick(0) == ("wait", None)
    assert plan.tick(1000) == ("seek", 4000)


def test_unknown_end_inferred_only_from_valid_bound():
    row = SimpleNamespace(title="One", start_ms=0, end_ms=None)
    assert intervals([row], 1000) == (Interval("One", 0, 1000),)
    with pytest.raises(ValueError):
        intervals([row], 0)
    with pytest.raises(ValueError):
        intervals([row, row], 1000)


def test_poll_crosses_short_skipped_gap_and_replays_checked_start():
    plan = Plan.build(ROWS, {0, 2}, 10, finish_current=True)
    assert plan.tick(2200) == ("seek", 2000)


def test_checked_chapter_key_is_unique_in_both_apps_and_not_system_wide():
    from quill.core.family_chords import (
        DEFAULT_GLOBAL_HOTKEYS,
        SHOW_HIDE_DEFAULTS,
        every_default_chord,
    )
    from quill.core.keymap_query import canonical_binding
    from quill.core.media.checked_chapters import CHECKED_CHAPTERS_KEY

    key = canonical_binding(CHECKED_CHAPTERS_KEY)
    defaults = every_default_chord()
    assert key not in {
        canonical_binding(value) for value in (DEFAULT_GLOBAL_HOTKEYS | SHOW_HIDE_DEFAULTS).values()
    }
    rows = [
        (row.app, row.where)
        for row in defaults
        if row.app in {"QUILL Cast", "QUILL Player", "a QuillVille app"}
        and canonical_binding(row.chord) == key
    ]
    assert sorted(rows) == [
        ("QUILL Cast", "apps/podcasts_menu_episode.py Play Checked Chapters..."),
        ("QUILL Player", "apps/player_menus.py Play Checked Chapters..."),
    ]
    # Export My Setup retains its existing shortcut in Cast.
    assert any(
        row.app == "QUILL Cast"
        and row.where == "cast app.export_setup"
        and canonical_binding(row.chord) == canonical_binding("Ctrl+Alt+Shift+X")
        for row in defaults
    )
