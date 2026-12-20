"""NOAA county transmitter list, with optional community radio listening links.

Read the JavaScript data table used by NOAA's county coverage page as plain data,
never execute it. County and partial-county alerting codes are not a prediction of
whether a receiver will get the over-the-air signal at the saved coordinates.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from quill.core.weather._http import HTTP_ERRORS, http_get, http_json, request_timeout
from quill.core.weather.models import WeatherLocation

_COVERAGE_URL = "https://www.weather.gov/source/nwr/JS/CCL.js"
_STREAM_URL = "https://icestats.weatherradio.org/"
_COUNTY_ZONE = re.compile(r"[A-Z]{2}C[0-9]{3}")
_ASSIGN = re.compile(
    r"^\s*(ST|COUNTY|SAME|SITENAME|FREQ|CALLSIGN|STATUS|REMARKS)\[([0-9]+)\]"
    r'\s*=\s*"([^"\r\n]*)";\s*$',
    re.MULTILINE,
)
_CALL = r"[A-Z]{2,3}[0-9]{1,4}"
_FREQUENCIES = {"162.400", "162.425", "162.450", "162.475", "162.500", "162.525", "162.550"}
_AUDIO_TYPES = {
    "audio/aac",
    "audio/aacp",
    "audio/mpeg",
    "audio/mp3",
    "audio/ogg",
    "application/ogg",
}
_MOUNT_URL = re.compile(
    rf"https://wxr\.gwes-cdn\.net/{_CALL}(?:-[a-zA-Z0-9-]{{1,20}})?",
    re.I | re.ASCII,
)


@dataclass(frozen=True, slots=True)
class Transmitter:
    call_sign: str
    frequency: str
    name: str
    status: str
    county_ranges: tuple[tuple[str, str], ...]


@dataclass(frozen=True, slots=True)
class Stream:
    call_sign: str
    label: str
    url: str


@dataclass(frozen=True, slots=True)
class RadioReport:
    text: str
    streams: tuple[Stream, ...] = ()


@dataclass(frozen=True, slots=True)
class RadioHandoff:
    """A listener-confirmed station handoff to Quill Radio."""

    call_sign: str
    frequency: str
    label: str
    stream_url: str = ""
    radio_available: bool = False

    @property
    def has_feed(self) -> bool:
        return bool(self.stream_url)


def radio_handoff(
    report: RadioReport,
    *,
    radio_available: bool,
    selected_stream_index: int = 0,
) -> RadioHandoff:
    """Build an explicit handoff without implying that a feed is a guarantee."""
    if not report.streams:
        return RadioHandoff(
            call_sign="",
            frequency="",
            label="No verified internet feed is available.",
            radio_available=radio_available,
        )
    index = max(0, min(selected_stream_index, len(report.streams) - 1))
    stream = report.streams[index]
    return RadioHandoff(
        call_sign=stream.call_sign,
        frequency="",
        label=stream.label,
        stream_url=stream.url,
        radio_available=radio_available,
    )


def _county(location: WeatherLocation) -> str | None:
    if _COUNTY_ZONE.fullmatch(location.zone_id):
        return location.zone_id
    # A forecast zone can span counties; its representative point cannot tell
    # us which county the listener wanted. Do not silently select that county.
    if location.zone_id:
        return None
    data = http_json(f"https://api.weather.gov/points/{location.point}")
    properties = data.get("properties") if isinstance(data, dict) else None
    url = properties.get("county") if isinstance(properties, dict) else None
    if not isinstance(url, str):
        return None
    prefix = "https://api.weather.gov/zones/county/"
    code = url.removeprefix(prefix)
    return code if url.startswith(prefix) and _COUNTY_ZONE.fullmatch(code) else None


def parse_coverage(body: str, county_zone: str) -> tuple[str, tuple[Transmitter, ...]]:
    """Return only this NWS county zone's listed transmitters, never nearest towers."""
    if not _COUNTY_ZONE.fullmatch(county_zone):
        raise ValueError("Invalid county zone.")
    rows: dict[str, dict[str, str]] = {}
    for match in _ASSIGN.finditer(body):
        field, index, value = match.groups()
        row = rows.setdefault(index, {})
        if field in row:
            raise ValueError("Duplicated coverage data field.")
        row[field] = value.strip()
    if not rows:
        raise ValueError("NOAA coverage table unavailable.")
    county_name = ""
    by_call: dict[str, Transmitter] = {}
    for row in rows.values():
        code = row.get("SAME", "")
        if (
            row.get("ST") != county_zone[:2]
            or not re.fullmatch(r"[0-9]{6}", code)
            or code[-3:] != county_zone[-3:]
        ):
            continue
        county_name = row.get("COUNTY", county_name)
        call = row.get("CALLSIGN", "").upper()
        frequency = row.get("FREQ", "")
        if not call and not frequency:
            continue
        if not re.fullmatch(_CALL, call) or frequency not in _FREQUENCIES:
            raise ValueError("Incomplete transmitter record.")
        previous = by_call.get(call)
        ranges = previous.county_ranges if previous is not None else ()
        if previous is not None and previous.frequency != frequency:
            raise ValueError("Conflicting transmitter frequencies.")
        item = (code, row.get("REMARKS", "") if code[0] != "0" else "")
        if not any(existing[0] == code for existing in ranges):
            ranges += (item,)
        by_call[call] = Transmitter(
            call,
            frequency,
            row.get("SITENAME", ""),
            row.get("STATUS", ""),
            ranges,
        )
    return county_name, tuple(sorted(by_call.values(), key=lambda row: row.call_sign))


def parse_streams(payload: object, stations: tuple[Transmitter, ...]) -> tuple[Stream, ...]:
    """Accept published live audio mounts only, and only on exact call-sign matches."""
    stats = payload.get("icestats") if isinstance(payload, dict) else None
    if not isinstance(stats, dict) or stats.get("host") != "wxr.gwes-cdn.net":
        raise ValueError("Unrecognized GWES stream inventory.")
    sources = stats.get("source", [])
    if isinstance(sources, dict):
        sources = [sources]  # Icecast uses an object when only one mount is active.
    if not isinstance(sources, list) or any(not isinstance(entry, dict) for entry in sources):
        raise ValueError("Invalid GWES stream inventory.")
    calls = {station.call_sign for station in stations}
    mounts: dict[tuple[str, str], Stream] = {}
    for entry in sources:
        url = entry.get("listenurl")
        name = entry.get("server_name")
        audio = entry.get("server_type")
        if (
            not isinstance(url, str)
            or not isinstance(name, str)
            or not isinstance(audio, str)
            or audio not in _AUDIO_TYPES
        ):
            continue
        if not _MOUNT_URL.fullmatch(url):
            continue
        mount = urlsplit(url).path[1:]
        call, _, alternate = mount.partition("-")
        call = call.upper()
        if call not in calls or name.rpartition(" - ")[2].upper() != call:
            continue
        label = f"{call} — {alternate} (GWES)" if alternate else f"{call} — Primary (GWES)"
        mounts[(call, alternate.lower())] = Stream(call, label, url)
    return tuple(mounts[key] for key in sorted(mounts))


def _format(
    location: WeatherLocation,
    county_name: str,
    stations: tuple[Transmitter, ...],
    streams: tuple[Stream, ...] | None,
) -> RadioReport:
    lines = [f"NOAA Weather Radio for {location.label}."]
    if county_name:
        lines.append(f"NOAA county listing: {county_name}.")
    lines.append("County listings are not a guarantee of signal reception at your location.")
    if not stations:
        lines.append("No transmitter is listed for this county in the NOAA directory.")
    for station in stations:
        name = f" — {station.name}" if station.name else ""
        state = f"; transmitter status: {station.status.lower()}" if station.status else ""
        lines.append(f"{station.call_sign}{name}: {station.frequency} MHz{state}.")
        for code, area in station.county_ranges:
            if code[0] == "0":
                lines.append(f"County-wide SAME code: {code}.")
            else:
                detail = f" ({area})" if area else ""
                lines.append(
                    f"Partial-county SAME code: {code}{detail}. Verify which part applies."
                )
        matching = sum(stream.call_sign == station.call_sign for stream in streams or ())
        if streams is None:
            lines.append("GWES stream availability could not be checked.")
        elif matching:
            plural = "" if matching == 1 else "s"
            lines.append(f"GWES lists {matching} listening option{plural}.")
        else:
            lines.append("No matching online stream is currently listed by GWES.")
    lines.append("Community streams can be delayed or go offline. Keep official alerts enabled.")
    return RadioReport("\n".join(lines), streams or ())


def lookup(location: WeatherLocation, *, safe_mode: bool = False) -> RadioReport:
    if safe_mode:
        return RadioReport("NOAA Weather Radio is unavailable in Safe Mode.")
    if location.country_code.upper() not in {"", "US", "PR", "VI", "GU", "AS", "MP"}:
        return RadioReport("NOAA Weather Radio does not cover this selected country.")
    with request_timeout(12):
        try:
            county = _county(location)
            if county is None:
                return RadioReport(
                    "NOAA Weather Radio county coverage could not be determined "
                    f"for {location.label}. Choose a city, ZIP code, or specific point."
                )
            name, stations = parse_coverage(http_get(_COVERAGE_URL).text(), county)
        except HTTP_ERRORS:
            return RadioReport(
                f"NOAA Weather Radio coverage data is unavailable for {location.label}."
            )
        streams: tuple[Stream, ...] = ()
        if stations:
            try:
                streams = parse_streams(http_json(_STREAM_URL), stations)
            except HTTP_ERRORS:
                return _format(location, name, stations, None)
    return _format(location, name, stations, streams)
