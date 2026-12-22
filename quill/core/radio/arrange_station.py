"""Stable, private presentation identities for station directory results."""

from __future__ import annotations

import hashlib

from quill.core.radio.models import RadioStation


def station_view_key(station: RadioStation) -> str:
    # The URL may carry user credentials: it must never appear in a view record.
    value = station.stream_url or station.station_uuid
    return hashlib.sha256(value.encode("utf-8")).hexdigest() if value else ""
