"""The family's Speed Steps and Fastest speed (quill/core/media/speed_prefs.py)."""

from __future__ import annotations

import json
from pathlib import Path

from quill.core.media import speed_prefs as p


def test_a_new_listener_starts_on_quarter_steps(tmp_path: Path) -> None:
    prefs = p.current(tmp_path)
    assert prefs.step_mode == p.QUARTER and prefs.fastest == 5.0
    assert p.next_speed(prefs, 1.0, 1) == 1.25


def test_an_existing_cast_listener_keeps_fine_steps(tmp_path: Path) -> None:
    (tmp_path / p.CAST_LIBRARY_FILE).write_text("{}", encoding="utf-8")
    prefs = p.current(tmp_path)
    assert prefs.step_mode == p.FINE
    assert p.next_speed(prefs, 1.0, 1) == 1.05


def test_the_first_choice_is_written_down_so_it_never_moves(tmp_path: Path) -> None:
    assert p.current(tmp_path).step_mode == p.QUARTER
    (tmp_path / p.CAST_LIBRARY_FILE).write_text("{}", encoding="utf-8")  # Cast installed later
    assert p.current(tmp_path).step_mode == p.QUARTER
    saved = json.loads((tmp_path / p.FILE_NAME).read_text(encoding="utf-8"))
    assert saved["step_mode"] == p.QUARTER


def test_choices_round_trip_and_are_clamped(tmp_path: Path) -> None:
    p.save(tmp_path, p.SpeedPrefs(step_mode=p.CUSTOM, custom_step=7, percent=0, fastest=500))
    prefs = p.current(tmp_path)
    assert (prefs.step_mode, prefs.custom_step, prefs.percent, prefs.fastest) == (
        p.CUSTOM,
        1.0,
        1.0,
        100.0,
    )


def test_an_unreadable_file_is_the_default(tmp_path: Path) -> None:
    (tmp_path / p.FILE_NAME).write_text("not json", encoding="utf-8")
    assert p.current(tmp_path) == p.SpeedPrefs()
    (tmp_path / p.FILE_NAME).write_text('{"step_mode": "warp"}', encoding="utf-8")
    assert p.current(tmp_path).step_mode == p.QUARTER


def test_each_step_mode_moves_as_it_says() -> None:
    assert p.next_speed(p.SpeedPrefs(step_mode=p.FINE), 1.35, 1) == 1.4
    assert p.next_speed(p.with_steps(p.SpeedPrefs(), p.CUSTOM, 0.1), 1.0, 1) == 1.1
    percent = p.with_steps(p.SpeedPrefs(fastest=20), p.PERCENT, 10)
    assert p.next_speed(percent, 8.0, 1) == 8.8
    assert p.next_speed(p.SpeedPrefs(fastest=8), 5.0, 1) == 5.25


def test_the_labels_come_from_one_table() -> None:
    assert [value for value, _label in p.STEP_MODES] == [p.QUARTER, p.FINE, p.CUSTOM, p.PERCENT]
    assert "Fine speed steps (0.05)" in dict(p.STEP_MODES)[p.FINE]
    assert p.describe_steps(p.SpeedPrefs()) == "Speed keys now move by 0.25."
    assert p.describe_steps(p.with_steps(p.SpeedPrefs(), p.PERCENT, 10)) == (
        "Speed keys now move by 10 percent of the current speed."
    )
    assert p.describe_fastest(p.SpeedPrefs(fastest=10)) == "Fastest speed is now 10 times."
