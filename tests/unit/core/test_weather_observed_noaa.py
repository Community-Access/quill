"""Offline checks for radar QPE and satellite lightning summaries."""

from __future__ import annotations

import types
import unittest
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

from quill.core.weather import lightning_nearby as glm
from quill.core.weather import rain_recent as rain
from quill.core.weather.models import WeatherLocation

_NOW = datetime(2026, 12, 14, 3, 44, tzinfo=UTC)
_END = _NOW.replace(minute=0)
_PLACE = WeatherLocation("Tucson", 32.09, -111.04)
_KEY = (
    "GLM-L2-LCFA/2026/348/03/OR_GLM-L2-LCFA_G18_s20263480340200_e20263480340400_c20263480340418.nc"
)


class TestRecentRain(unittest.TestCase):
    def test_exact_mosaic_and_timestamp(self) -> None:
        actual = {
            "features": [
                {
                    "attributes": {
                        "objectid": 1,
                        "name": "conus_QPE_01H",
                        "idp_validendtime": int(_END.timestamp() * 1000),
                    }
                },
                {
                    "attributes": {
                        "objectid": 2,
                        "name": "conus_QPE_24H",
                        "idp_validendtime": int((_END - timedelta(hours=4)).timestamp() * 1000),
                    }
                },
                {
                    "attributes": {
                        "objectid": 3,
                        "name": "alaska_QPE_24H",
                        "idp_validendtime": int(_END.timestamp() * 1000),
                    }
                },
            ]
        }
        self.assertEqual(rain.rasters_for_point(actual, _NOW), {1: rain.Raster(1, 1, _END)})

    def test_zero_and_missing_are_distinct(self) -> None:
        raster = rain.Raster(1, 1, _END)

        def response(value: object, oid: int = 1) -> dict[str, object]:
            return {
                "value": value,
                "catalogItems": {
                    "features": [
                        {
                            "attributes": {
                                "objectid": oid,
                                "idp_validendtime": int(_END.timestamp() * 1000),
                            }
                        }
                    ]
                },
            }

        self.assertEqual(rain.parse_pixel(response("0"), raster), 0)
        self.assertEqual(rain.parse_pixel(response("0.14"), raster), 0.14)
        self.assertIsNone(rain.parse_pixel(response("0", 2), raster))
        for value in ("NoData", -3, None, "NaN", "Infinity"):
            self.assertIsNone(rain.parse_pixel(response(value), raster))
        report = rain.describe_rain("Tucson", {1: (raster, 0)}, inches=True)
        self.assertIn("Radar-only NOAA MRMS estimate, hour ending", report)
        self.assertIn(": no measurable precipitation estimated.", report)
        self.assertIn("Radar-only NOAA MRMS estimate, 24 hours: unavailable", report)
        mm_report = rain.describe_rain("Tucson", {1: (raster, 0.3)}, inches=False)
        self.assertIn("0.3 millimeters", mm_report)

    def test_pass2_units_and_window_are_explicit(self) -> None:
        ending = datetime(2026, 12, 25, 12, tzinfo=UTC)
        pass2 = rain.MultiSensorEstimate(
            "CONUS_MRMS_MultiSensor_QPE_24H_Pass2_00.00_20261225-120000",
            ending,
            2.9,
        )
        report = rain.describe_rain(
            "Asheville, NC",
            {},
            inches=True,
            time_zone="America/New_York",
            pass2=pass2,
            requested_end=ending,
        )
        self.assertIn("Asheville, NC", report)
        self.assertIn("24 hours ending 7:00 AM Eastern time", report)
        self.assertIn("gauge-informed estimate", report)
        mm_report = rain.describe_rain(
            "Asheville, NC",
            {},
            inches=False,
            time_zone="America/New_York",
            pass2=pass2,
            requested_end=ending,
        )
        self.assertIn("millimeters", mm_report)

    def test_same_window_material_disagreement_is_called_out(self) -> None:
        end = datetime(2026, 12, 25, 12, tzinfo=UTC)
        pass2 = rain.MultiSensorEstimate("item-12", end, 2.9)
        radar = rain.Raster(24, 170040438, end)
        report = rain.describe_rain(
            "Asheville, NC",
            {24: (radar, 20.0)},  # millimeters, like Pass 2's 2.9
            inches=True,
            time_zone="America/New_York",
            pass2=pass2,
            requested_end=end,
        )
        self.assertIn("differ materially", report)
        self.assertIn("both values are shown", report)

    def test_dst_local_end_and_nearby_window_mismatch(self) -> None:
        end = datetime(2026, 12, 25, 15, tzinfo=UTC)
        pass2 = rain.MultiSensorEstimate("item-14", end - timedelta(hours=1), 25.4)
        report = rain.describe_rain(
            "Asheville, NC",
            {},
            inches=True,
            time_zone="America/New_York",
            pass2=pass2,
            requested_end=end,
        )
        self.assertIn("9:00 AM Eastern time", report)
        self.assertIn("not the requested ending", report)
        winter = rain.local_end_phrase(end, "America/New_York")
        summer = rain.local_end_phrase(datetime(2026, 7, 25, 15, tzinfo=UTC), "America/New_York")
        self.assertEqual(winter, "10:00 AM Eastern time on December 25, 2026")
        self.assertEqual(summer, "11:00 AM Eastern time on July 25, 2026")

    def test_safe_mode_does_not_fetch(self) -> None:
        with patch.object(rain, "http_json", side_effect=AssertionError):
            self.assertIn("No request", rain.recent_rain_report(_PLACE, safe_mode=True))


class TestLightning(unittest.TestCase):
    def test_listing_checks_official_paths_and_time(self) -> None:
        listing = (
            '<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">'
            "<Name>noaa-goes18</Name><IsTruncated>false</IsTruncated>"
            f"<Contents><Key>{_KEY}</Key><Size>197369</Size></Contents>"
            "<Contents><Key>https://example.org/payload</Key><Size>1</Size></Contents>"
            "</ListBucketResult>"
        ).encode()
        frames = glm.parse_listing(listing, 18)
        self.assertEqual(len(frames), 1)
        self.assertEqual(frames[0].start, _NOW.replace(minute=40, second=20))
        self.assertEqual(frames[0].end, _NOW.replace(minute=40, second=40))
        self.assertEqual(glm.parse_listing(listing, 19), [])
        self.assertEqual(glm.parse_listing(listing.replace(b"false", b"true"), 18), [])
        self.assertEqual(glm.parse_listing(b"<!DOCTYPE a><a/>", 18), [])

    def test_only_contiguous_fresh_windows(self) -> None:
        latest = _NOW - timedelta(seconds=20)
        frames = [
            glm.Frame(
                str(i), latest - timedelta(seconds=20 * (i + 1)), latest - timedelta(seconds=20 * i)
            )
            for i in range(9)
        ]
        rows = glm.recent_window(frames, _NOW)
        self.assertEqual(len(rows), 9)
        self.assertEqual(rows[0].start, _NOW - timedelta(seconds=200))
        self.assertEqual(glm.recent_window(frames[:-1], _NOW), [])
        self.assertEqual(glm.recent_window(frames, _NOW + timedelta(minutes=5)), [])

    def test_proximity_and_cautious_zero_wording(self) -> None:
        self.assertEqual(glm.count_nearby([(32.09, -111.04), (33.4, -111.04)], _PLACE), 1)
        rows = [glm.Frame("", _NOW - timedelta(minutes=3), _NOW)]
        report = glm.describe_lightning("Tucson", 18, rows, 0)
        self.assertIn("did not detect", report)
        self.assertIn("UTC", report)
        self.assertIn("not an all-clear", report)

    def test_flash_time_uses_product_utc_epoch_and_signed_offset(self) -> None:
        class Array(list):
            shape = (2,)
            units = "seconds since 2026-12-14 03:40:20.000"

            def __getitem__(self, index):  # type: ignore[no-untyped-def]
                return self if isinstance(index, slice) else super().__getitem__(index)

            def tolist(self):  # type: ignore[no-untyped-def]
                return list(self)

        class Dataset:
            platform_ID = "G18"
            time_coverage_start = "2026-12-14T03:40:20.0Z"
            time_coverage_end = "2026-12-14T03:40:40.0Z"
            variables = {
                "flash_time_offset_of_first_event": Array([-1.25, 3.5]),
                "flash_lat": Array([32.0, 31.0]),
                "flash_lon": Array([-111.0, -112.0]),
            }

            def __enter__(self):  # type: ignore[no-untyped-def]
                return self

            def __exit__(self, *exc):  # type: ignore[no-untyped-def]
                return None

        start = _NOW.replace(minute=40, second=20)
        frame = glm.Frame(_KEY, start, start + timedelta(seconds=20))
        decoder = types.SimpleNamespace(Dataset=lambda *_a, **_kw: Dataset())
        flashes = glm.decode_flashes(b"\x89HDF\r\n\x1a\n", frame, 18, decoder)
        self.assertEqual(flashes[0], (start - timedelta(seconds=1.25), 32.0, -111.0))
        self.assertEqual(flashes[1], (start + timedelta(seconds=3.5), 31.0, -112.0))
        with self.assertRaises(ValueError):
            glm.decode_flashes(b"\x89HDF\r\n\x1a\n", frame, 19, decoder)

    def test_offline_and_uninstalled_do_not_fetch(self) -> None:
        with patch.object(glm, "_fetch", side_effect=AssertionError):
            self.assertIn("No request", glm.lightning_report(_PLACE, safe_mode=True))
            with patch.object(glm.importlib, "import_module", side_effect=ImportError):
                self.assertIn(
                    "does not have the satellite-data reader",
                    glm.lightning_report(_PLACE, safe_mode=False),
                )
