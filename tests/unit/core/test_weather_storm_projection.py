"""Synthetic qualification and rejection for short storm center projections."""

from datetime import UTC, datetime, timedelta

import pytest

from quill.core.weather.storm_motion import Cell, Frame, projected_nearby_window

NOW = datetime(2026, 12, 13, 20, tzinfo=UTC)


def _frames(*, stationary=False, neighbor=False, missing=False):
    frames = []
    for index in range(3):
        longitude = -110.30 if stationary else -110.36 + index * 0.03
        cells = {"storm": Cell((33.0, longitude), 10, 3)}
        if neighbor and index == 1:
            cells["split"] = Cell((33.03, longitude), 5, 2)
        if missing and index == 1:
            cells.clear()
        frames.append(Frame(NOW - timedelta(minutes=4 - 2 * index), cells))
    return tuple(frames)


def test_projection_is_a_broad_window_for_a_straight_consistent_track():
    assert projected_nearby_window("storm", _frames(), (33, -110.10), NOW) == (5, 20)


@pytest.mark.parametrize("point", [(33, -110.5), (33.10, -110.1), (33.0, -110.3)])
def test_avoids_an_estimate_when_away_tangential_or_at_location(point):
    assert projected_nearby_window("storm", _frames(), point, NOW) is None


@pytest.mark.parametrize("condition", ["stationary", "neighbor", "missing"])
def test_ambiguous_or_missing_motion_is_not_projected(condition):
    assert projected_nearby_window("storm", _frames(**{condition: True}), (33, -110.1), NOW) is None


def test_stale_scan_is_not_projected():
    assert (
        projected_nearby_window("storm", _frames(), (33, -110.1), NOW + timedelta(minutes=5))
        is None
    )
