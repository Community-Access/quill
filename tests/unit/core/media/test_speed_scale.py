"""The family's one playback speed scale (quill/core/media/speed_scale.py).

0.25 to 5 by default, twenty quarter steps in the lists, whole numbers above 5
up to the Fastest speed, two decimals everywhere, and Set Speed's formulas read
only by the Calculator's safe evaluator.
"""

from __future__ import annotations

import pytest

from quill.core.calc.evaluator import CalculatorError
from quill.core.media import speed_scale as s

pytestmark = pytest.mark.smoke


def test_the_bounds() -> None:
    assert (s.SPEED_MIN, s.SPEED_MAX, s.SPEED_LIMIT) == (0.25, 5.0, 100.0)
    assert (s.LIST_STEP, s.FINE_STEP) == (0.25, 0.05)


def test_the_list_is_twenty_quarter_steps() -> None:
    speeds = s.list_speeds()
    assert len(speeds) == 20
    assert speeds[0] == 0.25 and speeds[-1] == 5.0
    assert speeds == tuple(n / 4 for n in range(1, 21))
    assert all(f"{v:g}" == f"{round(v, 2):g}" for v in speeds)  # no drift in any value


def test_the_list_goes_on_in_whole_numbers_to_the_fastest_speed() -> None:
    assert s.list_speeds(8.0)[-4:] == (5.0, 6.0, 7.0, 8.0)
    assert s.list_speeds(7.5)[-3:] == (6.0, 7.0, 7.5)
    assert s.list_speeds(100.0)[-1] == 100.0 and len(s.list_speeds(100.0)) == 115
    assert s.list_speeds(2.0)[-1] == 2.0  # a lower top shortens the list


def test_quick_speeds_are_on_the_list() -> None:
    assert set(s.QUICK_SPEEDS) <= set(s.list_speeds())


@pytest.mark.parametrize(
    ("value", "step", "expected"),
    [
        (1.37, s.PRECISION, 1.37),
        (1.37, s.FINE_STEP, 1.35),
        (1.38, s.FINE_STEP, 1.4),
        (1.3, s.LIST_STEP, 1.25),
        (1.4, s.LIST_STEP, 1.5),
        (2.8500000000000005, s.FINE_STEP, 2.85),
        (0.1, s.LIST_STEP, 0.25),
        (150, s.PRECISION, 100.0),
    ],
)
def test_clamp_with_each_step(value: float, step: float, expected: float) -> None:
    assert s.clamp_speed(value, step) == expected


def test_clamp_keeps_saved_speeds_and_caps_at_the_fastest_when_asked() -> None:
    assert s.clamp_speed(4.5) == 4.5  # a saved 4.5 stays 4.5
    assert s.clamp_speed(1.35) == 1.35  # Cast's fine steps load as they were
    assert s.clamp_speed(9.0, fastest=5.0) == 5.0
    for nonsense in (None, "fast", float("nan"), float("inf")):
        assert s.clamp_speed(nonsense) == 1.0


def test_ten_fine_steps_land_exactly() -> None:
    speed = 1.0
    for _ in range(10):
        speed = s.step_speed(speed, 1, step=s.FINE_STEP)
    assert speed == 1.5
    for _ in range(10):
        speed = s.step_speed(speed, -1, step=s.FINE_STEP)
    assert speed == 1.0


def test_quarter_steps_land_back_on_the_grid() -> None:
    assert s.step_speed(1.35, 1) == 1.5
    assert s.step_speed(1.35, -1) == 1.25
    assert s.step_speed(1.0, 1) == 1.25
    assert s.step_speed(5.0, 1) == 5.0  # the top
    assert s.step_speed(0.25, -1) == 0.25  # the bottom
    assert s.step_speed(5.0, 1, fastest=8.0) == 5.25


def test_a_step_of_ones_own_and_a_percentage() -> None:
    assert s.step_speed(1.0, 1, step=0.1) == 1.1
    assert s.step_speed(1.0, 1, percent=10, fastest=20) == 1.1
    assert s.step_speed(8.0, 1, percent=10, fastest=20) == 8.8
    assert s.step_speed(1.1, -1, percent=10) == 1.0  # up then down returns
    assert s.step_speed(0.25, 1, percent=1) == 0.26  # always moves


def test_labels_have_no_trailing_zeros() -> None:
    assert s.speed_label(1.0) == "1x"
    assert s.speed_label(1.5) == "1.5x"
    assert s.speed_label(0.95) == "0.95x"
    assert s.speed_phrase(1.75) == "Speed 1.75"
    assert s.speed_phrase(3.6000000001) == "Speed 3.6"


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("10", 10.0),
        ("10x", 10.0),
        ("x2", 3.0),
        ("*2", 3.0),
        ("double", 3.0),
        ("/2", 0.75),
        ("half", 0.75),
        ("+0.5", 2.0),
        ("-0.25", 1.25),
        ("+20%", 1.8),
        ("-10%", 1.35),
        ("150%", 1.5),
        ("1.5 * 1.2", 1.8),
        ("normal", 1.0),
    ],
)
def test_set_speed_reads_numbers_and_formulas(typed: str, expected: float) -> None:
    assert s.parse_speed(typed, 1.5) == pytest.approx(expected)


@pytest.mark.parametrize("typed", ["", "abc", "0", "-5", "/0", "__import__('os')", "2 ** 9999"])
def test_set_speed_refuses_what_it_cannot_read(typed: str) -> None:
    with pytest.raises(CalculatorError) as caught:
        s.parse_speed(typed, 1.5)
    reason = s.formula_error_text(caught.value)
    assert reason and "QUILL-" not in reason


def test_the_pitch_filter_follows_the_fastest_speed() -> None:
    # libmpv's own filter covers up to 8x (measured on the bundled 0.41), so the
    # default scale leaves the audio path exactly as it was.
    assert s.tempo_filter(5.0) == ""
    assert s.tempo_filter(8.0) == ""
    assert s.tempo_filter(10.0) == "scaletempo2=max-speed=10"
    assert s.tempo_filter(100.0) == "scaletempo2=max-speed=100"
    assert s.with_tempo_filter("", 5.0) == ""
    assert s.with_tempo_filter("lavfi=[volume=2]", 5.0) == "lavfi=[volume=2]"
    assert s.with_tempo_filter("lavfi=[volume=2]", 12.0) == (
        "lavfi=[volume=2],scaletempo2=max-speed=12"
    )


def test_the_cast_names_still_import() -> None:
    from quill.core.podcasts import models_settings
    from quill.core.podcasts import speed_scale as cast

    assert cast.clamp_speed is s.clamp_speed
    assert models_settings.SPEED_STEP == 0.05
    assert (models_settings.SPEED_MIN, models_settings.SPEED_MAX) == (0.25, 5.0)
