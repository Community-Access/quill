"""Capture's application audio list keeps its rows still (Capture PRD, Audio Sources)."""

from __future__ import annotations

from dataclasses import replace

from quill.core.capture_app_list import (
    AppRow,
    included_sources,
    merge_rows,
    row_cells,
    visible_rows,
)
from quill.core.demo_recording import SoundSource


def app(pid, name, created=1.0):
    return SoundSource(
        "application",
        name,
        f"app-{pid}",
        True,
        process_id=pid,
        process_name=f"{name.lower()}.exe",
        process_created=created,
    )


MUSIC, BROWSER, GAME = app(10, "Music"), app(20, "Browser"), app(30, "Game")


def test_a_refresh_keeps_order_and_choices_and_adds_new_apps_last():
    rows = merge_rows([], [MUSIC, BROWSER], {10})
    rows[1] = replace(rows[1], included=True)
    rows = merge_rows(rows, [GAME, BROWSER, MUSIC], {20})  # the session order changed
    assert [r.source.label for r in rows] == ["Music", "Browser", "Game"]
    assert [r.playing for r in rows] == [False, True, False]
    assert [r.included for r in rows] == [False, True, False]


def test_an_app_that_quit_or_restarted_is_a_different_row():
    rows = merge_rows([], [MUSIC, BROWSER], set())
    rows[0] = replace(rows[0], included=True)
    rows = merge_rows(rows, [app(10, "Music", created=2.0), BROWSER], set())
    assert [(r.source.label, r.included) for r in rows] == [("Browser", False), ("Music", False)]


def test_filters_and_cells():
    rows = [AppRow(MUSIC, playing=True), AppRow(BROWSER, included=True), AppRow(GAME)]
    assert visible_rows(rows, 0) == [0, 1, 2]
    assert visible_rows(rows, 1) == [0]
    assert visible_rows(rows, 2) == [1]
    assert row_cells(rows[0]) == ("Music", "Not recorded", "100%", "", "Playing")
    assert row_cells(rows[1]) == ("Browser", "Recorded", "100%", "", "Quiet")
    assert included_sources(rows) == (BROWSER,)


def test_percent_and_decibels_round_trip():
    from quill.core.capture_app_list import db_to_percent, percent_to_db

    assert percent_to_db(100) == 0.0 and percent_to_db(0) == -60.0
    for percent in (1, 5, 30, 75, 100, 150, 200):
        assert db_to_percent(percent_to_db(percent)) == percent


def test_a_refresh_keeps_each_apps_level():
    rows = merge_rows([], [MUSIC], set())
    rows[0] = replace(rows[0], source=replace(rows[0].source, level_db=-10.5))
    assert merge_rows(rows, [MUSIC], set())[0].source.level_db == -10.5
