"""Refresh the bundled NOAA directory, keeping the last good copy on failure."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime

from quill.core.radio.wxindex_http import WxIndexError, http_json
from quill.core.radio.wxindex_snapshot import snapshot_path
from quill.core.storage import write_text_atomic


def _rows(path: str, key: str) -> list[dict]:
    rows = http_json(path)
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"Expected a nonempty list from {path}.")
    for row in rows:
        value = row.get(key) if isinstance(row, dict) else None
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Missing or invalid {key} in {path}.")
    return rows


def main() -> int:
    out = snapshot_path()
    try:
        states = _rows("/v1/states", "state_slug")
        stations = _rows("/v1/stations/all-known", "callsign")
        # Radio iterates these optional fields on load. A changed response
        # shape must not replace the directory that is usable offline.
        for station in stations:
            for field in ("feeds", "counties", "same"):
                if station.get(field) is not None and not isinstance(station[field], list):
                    raise ValueError(f"Invalid station {field}.")
        doc = {
            "generated_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
            "states": states,
            "stations": stations,
        }
        write_text_atomic(out, json.dumps(doc, separators=(",", ":"), allow_nan=False))
    except (WxIndexError, OSError, ValueError, TypeError) as error:
        print(f"NOAA directory not updated. {error}", file=sys.stderr)
        return 1
    print(f"Wrote {out} ({len(stations)} stations, {len(states)} states)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
