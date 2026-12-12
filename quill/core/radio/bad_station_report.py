"""Prefill Report Bad Station for the support form, mail draft and clipboard.

An episode row uses the feed address for its homepage and the enclosure for
its stream. Either address can be personal all the way down to the path.
Keep the addresses out of the report at its source, for every kind of row,
including a saved favorite whose original directory is unknown (#3555).
"""

from __future__ import annotations

import re

from quill.core.radio.models import RadioStation
from quill.stability.redaction import redact_outbound_line

# A missing title can leave an address in a display label. A saved place's
# "UUID" can also contain a whole browse path. Drop the field in those cases.
_ADDRESS = re.compile(r"[/\\@?=%]|\b[\w-]+\.[^\W\d_]{2,}\b|\b(?:\d{1,3}\.){3}\d{1,3}\b")


def report_label(value: str) -> str:
    """Return a single support label, omitting links even inside metadata."""
    if not value or len(value) > 200 or _ADDRESS.search(value):
        return ""
    return redact_outbound_line(value)


def build_bad_station_report(station: RadioStation) -> tuple[str, str]:
    """Return the editable subject and details without changing the playable row."""
    name = report_label(station.name) or "Unknown station"
    country = report_label(station.country)
    display = f"{name} ({country})" if country else name
    summary = f"Bad station: {display}"
    lines = ["This station would not play.", "", f"Station: {display}"]
    if source := report_label(station.source):
        lines.append(f"Source: {source}")
    if identifier := report_label(station.station_uuid):
        lines.append(f"Station UUID: {identifier}")
    status = "(withheld for privacy)" if station.stream_url else "(none resolved)"
    lines.append(f"Stream URL: {status}")
    codec = report_label(station.codec)
    rate = station.bitrate_kbps
    bitrate = f"{rate} kbps" if isinstance(rate, int) and rate > 0 else ""
    if codec or bitrate:
        lines.append(f"Format: {codec} {bitrate}".strip())
    lines.append("")
    lines.append(f"Please look into why {name} will not play.")
    return summary, "\n".join(lines)
