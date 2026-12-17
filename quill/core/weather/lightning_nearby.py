"""Experimental nearby lightning from actual NOAA GOES GLM flash observations."""

from __future__ import annotations

import importlib
import math
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from quill.core.safe_xml import ParseError, UnsafeXMLError, fromstring
from quill.core.weather._http import HTTP_ERRORS, http_get, request_timeout
from quill.core.weather.models import WeatherLocation

_KEY = re.compile(
    r"GLM-L2-LCFA/\d{4}/\d{3}/\d{2}/OR_GLM-L2-LCFA_G(18|19)"
    r"_s(\d{13})(\d)_e(\d{13})(\d)_c\d{14}\.nc\Z"
)
_SECONDS = timedelta(seconds=20)
_RADIUS_KM = 80.4672
_FILE_LIMIT = 2_000_000
_UNAVAILABLE = "Recent satellite lightning observations unavailable."


@dataclass(frozen=True, slots=True)
class Frame:
    key: str
    start: datetime
    end: datetime


def _time(source: str, tenths: str) -> datetime:
    return datetime.strptime(source, "%Y%j%H%M%S").replace(
        tzinfo=UTC, microsecond=int(tenths) * 100_000
    )


def parse_listing(raw: bytes, satellite: int) -> list[Frame]:
    """Restrict listing keys to the fixed NOAA product, host and routine granules."""
    if len(raw) > 500_000 or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        return []
    try:
        doc = fromstring(raw)
    except (ParseError, UnsafeXMLError):
        return []
    if doc.tag.rsplit("}", 1)[-1] != "ListBucketResult":
        return []
    if (
        doc.findtext("{*}IsTruncated") != "false"
        or doc.findtext("{*}Name") != f"noaa-goes{satellite}"
    ):
        return []
    frames: list[Frame] = []
    for entry in doc.findall("{*}Contents"):
        key = entry.findtext("{*}Key", "")
        match = _KEY.fullmatch(key)
        if not match or match[1] != str(satellite):
            continue
        try:
            size = int(entry.findtext("{*}Size", "0"))
            start, end = _time(match[2], match[3]), _time(match[4], match[5])
        except ValueError:
            continue
        if start.strftime("GLM-L2-LCFA/%Y/%j/%H/") != key[:24]:
            continue
        if 0 < size <= _FILE_LIMIT and end - start == _SECONDS:
            frames.append(Frame(key, start, end))
    return frames


def recent_window(frames: list[Frame], now: datetime) -> list[Frame]:
    """Nine contiguous 20-second windows, freshest complete 3 minutes."""
    by_end: dict[datetime, Frame] = {}
    for frame in frames:
        if frame.end <= now:
            prior = by_end.get(frame.end)
            if prior is None or frame.key > prior.key:
                by_end[frame.end] = frame
    if not by_end:
        return []
    newest = max(by_end)
    if now - newest > timedelta(minutes=3):
        return []
    ends = [newest - _SECONDS * i for i in reversed(range(9))]
    rows = [by_end[t] for t in ends if t in by_end]
    if len(rows) != len(ends):
        return []
    return rows if all(a.end == b.start for a, b in zip(rows, rows[1:], strict=False)) else []


def _distance_km(lat: float, lon: float, y: float, x: float) -> float:
    p, q = math.radians(lat), math.radians(y)
    s = (
        math.sin((p - q) / 2) ** 2
        + math.cos(p) * math.cos(q) * math.sin(math.radians(lon - x) / 2) ** 2
    )
    return 12_742 * math.asin(min(1.0, math.sqrt(s)))


def count_nearby(points: list[tuple[float, float]], location: WeatherLocation) -> int:
    return sum(
        _distance_km(location.latitude, location.longitude, y, x) <= _RADIUS_KM for y, x in points
    )


def _iso_utc(value: str) -> datetime:
    result = datetime.fromisoformat(value)
    if result.tzinfo is None or result.utcoffset() != timedelta(0):
        raise ValueError("Expected a signed UTC timestamp")
    return result


def decode_flashes(
    raw: bytes, frame: Frame, satellite: int, decoder: Any
) -> list[tuple[datetime, float, float]]:
    """Read flash centroids, not events/groups; require matching source metadata."""
    if len(raw) > _FILE_LIMIT or not raw.startswith(b"\x89HDF\r\n\x1a\n"):
        raise ValueError("Invalid GOES GLM file")
    with decoder.Dataset("glm.nc", memory=raw) as dataset:
        if dataset.platform_ID != f"G{satellite}":
            raise ValueError("Unexpected GOES GLM satellite")
        start = _iso_utc(dataset.time_coverage_start)
        end = _iso_utc(dataset.time_coverage_end)
        if abs(start - frame.start) > _SECONDS / 20 or abs(end - frame.end) > _SECONDS / 20:
            raise ValueError("GOES GLM timestamps do not match the catalog")
        lat, lon = dataset.variables["flash_lat"], dataset.variables["flash_lon"]
        when = dataset.variables["flash_time_offset_of_first_event"]
        if (
            lat.shape != lon.shape
            or lat.shape != when.shape
            or len(lat.shape) != 1
            or lat.shape[0] > 100_000
        ):
            raise ValueError("Invalid GOES GLM flash arrays")
        unit, separator, epoch = when.units.partition(" since ")
        if unit != "seconds" or not separator:
            raise ValueError("Unsupported GOES GLM flash time units")
        # The NOAA file's CF epoch is UTC even though its units omit an offset.
        anchor = datetime.fromisoformat(epoch)
        anchor = anchor.replace(tzinfo=UTC) if anchor.tzinfo is None else anchor.astimezone(UTC)
        if abs(anchor - start) > _SECONDS / 20:
            raise ValueError("GOES GLM flash epoch does not match the file start")
        result: list[tuple[datetime, float, float]] = []
        for seconds, y, x in zip(when[:].tolist(), lat[:].tolist(), lon[:].tolist(), strict=True):
            if (
                seconds is not None
                and -60 <= seconds <= 40
                and y is not None
                and x is not None
                and -90 <= y <= 90
                and -180 <= x <= 180
            ):
                result.append((anchor + timedelta(seconds=float(seconds)), float(y), float(x)))
        return result


def _fetch(url: str) -> bytes:
    with request_timeout(6.0):
        return http_get(url).body


def describe_lightning(location: str, satellite: int, frames: list[Frame], count: int) -> str:
    coverage = f"from {frames[0].start:%Y-%m-%d %H:%M:%S} UTC to {frames[-1].end:%H:%M:%S} UTC"
    if count:
        detail = (
            f"{count} satellite-detected {'flash' if count == 1 else 'flashes'} within 50 miles."
        )
    else:
        detail = "The satellite did not detect a flash within 50 miles in that window."
    return (
        f"Recent lightning near {location}.\n{detail}\nObservations {coverage}.\n"
        f"Source: NOAA GOES-{satellite} Geostationary Lightning Mapper. "
        "This counts approximate flash locations, not ground strikes. "
        "Satellite coverage and detection are imperfect; this is not an all-clear."
    )


def lightning_report(location: WeatherLocation, *, safe_mode: bool) -> str:
    if safe_mode:
        return "Recent lightning is unavailable in Safe Mode. No request was sent."
    from quill.core.weather.coverage import in_united_states

    if not (
        24 <= location.latitude <= 49.6
        and -125.5 <= location.longitude <= -66.5
        and in_united_states(location.latitude, location.longitude)
        and location.country_code.upper() in ("", "US")
    ):
        return "Recent lightning is only available in the lower 48 U.S. states."
    try:
        decoder = importlib.import_module("netCDF4")
    except (ImportError, OSError):
        return _UNAVAILABLE + " This installation does not have the satellite-data reader."
    satellite = 18 if location.longitude < -103 else 19
    host = f"https://noaa-goes{satellite}.s3.amazonaws.com/"
    now = datetime.now(UTC)
    start = now - timedelta(minutes=7)
    prefixes = {t.strftime("GLM-L2-LCFA/%Y/%j/%H/") for t in (start, now)}
    try:
        frames: list[Frame] = []
        for prefix in sorted(prefixes):
            query = urllib.parse.urlencode({"list-type": "2", "prefix": prefix, "max-keys": "250"})
            frames.extend(parse_listing(_fetch(host + "?" + query), satellite))
        window = recent_window(frames, datetime.now(UTC))
        if not window:
            return _UNAVAILABLE + " NOAA did not supply a recent, complete three-minute window."
        # Parallelize transport only. The native NetCDF library may not be thread-safe.
        with ThreadPoolExecutor(max_workers=3) as pool:
            files = list(pool.map(lambda frame: _fetch(host + frame.key), window))
        count = sum(
            count_nearby(
                [
                    (y, x)
                    for stamp, y, x in decode_flashes(content, frame, satellite, decoder)
                    if window[0].start <= stamp < window[-1].end
                ],
                location,
            )
            for content, frame in zip(files, window, strict=True)
        )
    except (*HTTP_ERRORS, KeyError, AttributeError, RuntimeError, TypeError):
        return _UNAVAILABLE + " The satellite files were missing or unreadable."
    return describe_lightning(location.label, satellite, window, count)
