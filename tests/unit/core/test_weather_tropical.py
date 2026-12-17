"""National Hurricane Center cases based on its published status JSON schema."""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from quill.core.weather.models import WeatherLocation
from quill.core.weather.tropical import (
    is_tropical_alert,
    parse_tropical,
    tropical_report,
)

NOW = datetime(2017, 9, 9, 16, 2, tzinfo=UTC)
MIAMI = WeatherLocation("Miami", 25.7617, -80.1918)
TUCSON = WeatherLocation("85746", 32.09, -111.04)
IRMA = {
    "id": "al112017",
    "name": "Irma",
    "classification": "HU",
    "intensity": 125,
    "latitude_numeric": 22.9,
    "longitude_numeric": -79.9,
    "lastUpdate": "2017-09-09T16:00:00.000Z",
}


class TropicalReportTest(TestCase):
    def test_active_historical_schema_nearby(self):
        r = parse_tropical({"activeStorms": [IRMA]}, MIAMI, now=NOW)
        self.assertEqual(r.state, "relevant")
        self.assertIn("Hurricane Irma: center about 200 miles away", r.text)
        self.assertIn("144 mph", r.text)
        self.assertIn("not a local wind", r.text)

    def test_distant_storm_does_not_show_in_tucson(self):
        r = parse_tropical({"activeStorms": [IRMA]}, TUCSON, now=NOW)
        self.assertEqual(r.state, "none")
        self.assertNotIn("Irma", r.text)

    def test_inland_storm_is_not_hidden_by_coastal_gating(self):
        r = parse_tropical(
            {"activeStorms": [{**IRMA, "latitude_numeric": 32.5, "longitude_numeric": -111.2}]},
            TUCSON,
            now=NOW,
        )
        self.assertEqual(r.state, "relevant")

    def test_old_active_rows_and_invalid_payload_are_unavailable(self):
        for payload in (
            {},
            {"activeStorms": [{"bad": True}]},
            {"activeStorms": [{**IRMA, "lastUpdate": "2017-09-08T16:00:00Z"}]},
        ):
            with self.subTest(payload=payload):
                self.assertEqual(parse_tropical(payload, MIAMI, now=NOW).state, "unavailable")

    def test_fresh_inactive_response_has_no_relevant_storms(self):
        official = SimpleNamespace(
            status=200,
            body=b'{"activeStorms":[]}',
            headers={"date": "Sat, 09 Sep 2017 16:01:00 GMT"},
        )
        with patch("quill.core.weather.tropical.http_get", return_value=official) as get:
            self.assertEqual(tropical_report(TUCSON, now=NOW).state, "none")
            get.assert_called_once_with(
                "https://www.nhc.noaa.gov/CurrentStorms.json", accept="application/json"
            )

    def test_stale_inactive_response_is_not_no_storms(self):
        official = SimpleNamespace(
            status=200,
            body=b'{"activeStorms":[]}',
            headers={"date": "Sat, 09 Sep 2017 16:01:00 GMT", "age": "5000"},
        )
        with patch("quill.core.weather.tropical.http_get", return_value=official):
            self.assertEqual(tropical_report(TUCSON, now=NOW).state, "unavailable")

    def test_safe_mode_never_fetches(self):
        with patch("quill.core.weather.tropical.http_get") as get:
            self.assertEqual(tropical_report(TUCSON, safe_mode=True, now=NOW).state, "unavailable")
            get.assert_not_called()

    def test_local_alert_families(self):
        self.assertTrue(is_tropical_alert("Storm Surge Warning"))
        self.assertTrue(is_tropical_alert("Tropical Storm Watch"))
        self.assertFalse(is_tropical_alert("Flood Warning"))
