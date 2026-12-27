import types
import unittest
from unittest.mock import patch

from quill.core.weather import next_hour as m


def payload(now, values):
    return {
        "minutely_15_units": {"precipitation": "mm"},
        "minutely_15": {"time": [now + i * 900 for i in range(1, 5)], "precipitation": values},
    }


class TestNextHour(unittest.TestCase):
    def test_shared_grid_converts_inches_without_converting_null_to_dry(self):
        data = {
            "timezone": "UTC",
            "minutely_15_units": {"precipitation": "inch"},
            "minutely_15": {
                "time": [
                    "1970-01-01T00:45",
                    "1970-01-01T01:00",
                    "1970-01-01T01:15",
                    "1970-01-01T01:30",
                ],
                "precipitation": [0, 1, None, 0],
            },
        }
        shared = m.normalize_shared_grid(data)
        self.assertIsNone(m.forecast_window(shared, 1800))
        data["minutely_15"]["precipitation"][2] = 0
        window = m.forecast_window(m.normalize_shared_grid(data), 1800)
        self.assertEqual(window.amounts_mm, (0, 25.4, 0, 0))

    def test_aligned_wet_break_and_total(self):
        w = m.forecast_window(payload(1800, [0, 2, 0, 4]), 1800)
        report = m.describe_precipitation(w, "Tucson", 1800, inches=False)
        self.assertIn("between 12:45 AM UTC and 1:00 AM UTC (15 to 30 minutes from now)", report)
        self.assertIn("covers the next 60 minutes, 12:30 AM UTC to 1:30 AM UTC", report)
        self.assertIn("includes breaks", report)
        self.assertIn(
            "still forecast in the last period, 1:15 AM UTC to 1:30 AM UTC, "
            "so it may go on after 1:30 AM UTC.",
            report,
        )
        self.assertIn("16.0 millimeters per hour", report)
        self.assertIn("6.0 millimeters", report)

    def test_unavailable_not_dry(self):
        for x in [None, -1, float("nan"), float("inf"), True, "0", 10**1000]:
            self.assertIsNone(m.forecast_window(payload(1800, [0, 0, x, 0]), 1800))
        self.assertIn("unavailable", m.describe_precipitation(None, "Tucson", 1800))

    def test_never_prorate_partial(self):
        w = m.forecast_window(payload(2700, [0, 0, 0, 0]), 1801)
        report = m.describe_precipitation(w, "Tucson", 1801)
        self.assertIn("covers 12:45 AM UTC to 1:45 AM UTC, in four 15-minute periods", report)
        self.assertIn(
            "The 15 minutes under way now, until 12:45 AM UTC, are not counted in the total.",
            report,
        )
        self.assertNotIn("partial", report)
        self.assertIn("No precipitation forecast in that window", report)

    def test_current_partial_period_is_not_claimed_dry(self):
        d = payload(2700, [0, 0, 0, 0])
        d["minutely_15"]["time"].insert(0, 2700)
        d["minutely_15"]["precipitation"].insert(0, 2)
        w = m.forecast_window(d, 1801)
        report = m.describe_precipitation(w, "Tucson", 1801)
        self.assertIn(
            "Precipitation is forecast for the 15 minutes under way now, until 12:45 AM UTC, "
            "but the model can't say how much will fall between now and 12:45 AM UTC.",
            report,
        )
        self.assertIn("Estimated total: 0.00 inches", report)

    def test_clock_times_use_the_place_time_zone(self):
        # 2026-12-27 15:07 UTC is 10:07 AM in New York: the 10:00 to 10:15
        # period is under way, so the window is 10:15 to 11:15.
        checked = 1798384020
        start = ((checked + 899) // 900) * 900
        w = m.forecast_window(payload(start, [0, 1, 1, 0]), checked)
        report = m.describe_precipitation(
            w, "New York", checked, inches=False, time_zone="America/New_York"
        )
        self.assertIn("This forecast covers 10:15 AM to 11:15 AM, in four", report)
        self.assertIn("until 10:15 AM, are not counted", report)
        self.assertIn(
            "first forecast between 10:30 AM and 10:45 AM (23 to 38 minutes from now)", report
        )
        self.assertIn("The last wet period ends at 11:00 AM, in about 53 minutes.", report)
        self.assertIn("Forecast fetched 2026-12-27 15:07 UTC", report)
        self.assertNotIn("AM UTC", report)

    def test_duplicate_period_and_stale_data(self):
        d = payload(1800, [0, 0, 0, 0])
        d["minutely_15"]["time"][-1] = d["minutely_15"]["time"][-2]
        self.assertIsNone(m.forecast_window(d, 1800))
        self.assertIsNone(m.forecast_window(payload(1800, [0, 0, 0, 0]), 2700))

    def test_safe_mode(self):
        with patch.object(m, "get_json", side_effect=AssertionError):
            self.assertIn("No request", m.next_hour_report(None, safe_mode=True))

    def test_entry_point_and_network_failure(self):
        place = types.SimpleNamespace(latitude=32, longitude=-110, label="Tucson")
        with patch.object(m, "get_json", return_value=payload(1800, [0, 0, 0, 0])) as fetch:
            with patch.object(m.time, "time", return_value=1800):
                self.assertIn("No precipitation", m.next_hour_report(place, safe_mode=False))
                self.assertIn("minutely_15=precipitation", fetch.call_args.args[0])
                self.assertIn("timeformat=unixtime", fetch.call_args.args[0])
                self.assertIn("timezone=auto", fetch.call_args.args[0])
        zoned = dict(payload(1800, [0, 0, 0, 0]), timezone="America/Phoenix")
        with patch.object(m, "get_json", return_value=zoned):
            with patch.object(m.time, "time", return_value=1800):
                report = m.next_hour_report(place, safe_mode=False)
                self.assertIn("5:30 PM to 6:30 PM", report)
                self.assertIn(
                    "7:30 PM to 8:30 PM",
                    m.next_hour_report(place, safe_mode=False, time_zone="America/New_York"),
                )
        with patch.object(m, "get_json", side_effect=OSError):
            self.assertIn("forecast is unavailable", m.next_hour_report(place, safe_mode=False))
