from datetime import UTC, datetime, timedelta

from quill.core.weather.storm_motion import Cell, Frame, _cell, observed_motion

NOW = datetime(2026, 12, 14, 3, 52, tzinfo=UTC)


def _frames(lons=(-111.00, -110.97, -110.94), *, other=False, intervals=(5, 3, 1)):
    return tuple(
        Frame(
            NOW - timedelta(minutes=age),
            {
                "track": Cell((32.0, lon), 22, 5),
                **({"neighbor": Cell((32.01, lon), 20, 4)} if other and i == 1 else {}),
            },
        )
        for i, (lon, age) in enumerate(zip(lons, intervals, strict=True))
    )


def test_clear_eastward_track():
    motion = observed_motion("track", _frames(), NOW)
    assert motion is not None and motion.direction == "east" and motion.minutes == 4


def test_reject_stationary_reversal_and_outlier():
    assert observed_motion("track", _frames((-111.0, -111.0, -111.0)), NOW) is None
    assert observed_motion("track", _frames((-111.0, -110.97, -111.0)), NOW) is None
    assert observed_motion("track", _frames((-111.0, -110.97, -110.50)), NOW) is None


def test_reject_stale_future_gap_and_neighbor():
    assert observed_motion("track", _frames(), NOW + timedelta(minutes=5)) is None
    assert observed_motion("track", _frames(intervals=(5, 3, -1)), NOW) is None
    assert observed_motion("track", _frames(intervals=(7, 3, 1)), NOW) is None
    assert observed_motion("track", _frames(other=True), NOW) is None


def test_reject_nonfinite_geometry():
    point = [-110.0, 32.0]
    polygon = {"type": "Polygon", "coordinates": [[point, [float("nan"), 31.0], [1, 2], point]]}
    try:
        _cell(polygon)
    except ValueError:
        return
    raise AssertionError("NaN polygon accepted")


def test_centroid_uses_polygon_area_not_bbox_or_vertex_density():
    geometry = {
        "type": "Polygon",
        "coordinates": [
            [
                [-112.0, 32.0],
                [-111.99, 32.0],
                [-111.96, 32.0],
                [-112.0, 32.06],
                [-112.0, 32.0],
            ]
        ],
    }
    lat, lon = _cell(geometry).center
    assert abs(lat - 32.02) < 1e-8
    assert abs(lon - (-112 + 0.04 / 3)) < 1e-8
