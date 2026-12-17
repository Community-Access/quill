from dataclasses import replace
from datetime import UTC, datetime

import pytest

from quill.core.weather.models import WeatherAlert, WeatherLocation
from quill.core.weather.nws_pathcasts import official_timing

_NOW = datetime(2026, 1, 10, 22, 30, tzinfo=UTC)
_PLACE = WeatherLocation(
    "Saved place", 32.0, -97.0, resolved_name="Twin Oak Reservoir, TX", country_code="US"
)
_WARNING = WeatherAlert(
    id="urn:oid:2.49.0.1.840.0.42",
    event="Severe Thunderstorm Warning",
    sent="2026-01-10T16:20:00-06:00",
    expires="2026-01-10T17:00:00-06:00",
    description="Storm reported.\n\nThis is issuer text.\n\n"
    "This severe storm will be near...\n"
    "Twin Oak Reservoir around 445 PM CST.\n"
    "Other Town around 455 PM CST.",
)


def test_exact_locality_reports_issuer_time():
    assert official_timing(_WARNING, _PLACE, now=_NOW) == (
        "National Weather Service timing: Twin Oak Reservoir around 445 PM CST."
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"id": "another-provider"},
        {"event": "Severe Thunderstorm Watch"},
        {"description": "Twin Oak Reservoir around 445 PM CST."},
        {"description": "The storm will be near...\nTwin Oak Reservoir around 445 PM."},
        {"expires": "2026-01-10T16:40:00-06:00"},
        {"ends": "2026-01-10T16:44:00-06:00"},
        {"description": "The tornado will be near...\nTwin Oak Reservoir around 410 PM CST."},
        {
            "description": "The tornado will be near...\nTwin Oak Reservoir around 445 PM CST.\n"
            "Twin Oak Reservoir around 455 PM CST."
        },
    ],
)
def test_does_not_infer_timing(changes):
    assert official_timing(replace(_WARNING, **changes), _PLACE, now=_NOW) is None


@pytest.mark.parametrize(
    "changes",
    [{"resolved_name": "Twin Oak, TX"}, {"zone_id": "TXZ123"}, {"country_code": "CA"}],
)
def test_does_not_apply_by_proximity_or_zone(changes):
    assert official_timing(_WARNING, replace(_PLACE, **changes), now=_NOW) is None
