"""Convert one Radio Browser station to a validated directory entry."""

from __future__ import annotations

from quill.core.radio.models import RadioStation, _coerce_int, is_retired_somafm_station
from quill.core.url_guard import web_url


def _coerce_check(value: object) -> bool | None:
    """Radio Browser's ``lastcheckok`` as a tri-state, or ``None`` if absent.

    Absent must stay ``None`` rather than collapsing to False: "nobody has
    checked" and "the check failed" are the difference between a row that says
    nothing and a row that warns you off a station, and the API omits the field
    on some endpoints. It arrives as ``1``/``0`` today and has been seen as
    ``"1"`` and as a JSON boolean, so all three are read rather than trusting
    one shape of a field this app does not control.
    """
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    text = str(value).strip().lower()
    if text in {"1", "true", "yes"}:
        return True
    if text in {"0", "false", "no"}:
        return False
    return None


def _station_from_json(entry: dict[str, object]) -> RadioStation | None:
    name = str(entry.get("name", "")).strip()
    # A community directory is not trusted: only http(s) stream addresses reach
    # the player (a UNC or file path would leak the user's NTLM hash).
    stream_url = web_url(str(entry.get("url_resolved") or entry.get("url") or ""))
    homepage = web_url(str(entry.get("homepage", "")))
    if (
        not name
        or not stream_url
        or is_retired_somafm_station(stream_url=stream_url, homepage=homepage)
    ):
        return None
    tags_raw = str(entry.get("tags", ""))
    tags = tuple(t.strip() for t in tags_raw.split(",") if t.strip())
    bitrate = _coerce_int(entry.get("bitrate"))
    votes = _coerce_int(entry.get("votes"))
    return RadioStation(
        name=name,
        stream_url=stream_url,
        station_uuid=str(entry.get("stationuuid", "")),
        homepage=homepage,
        favicon=str(entry.get("favicon", "")),
        country=str(entry.get("country", "")),
        language=str(entry.get("language", "")),
        tags=tags,
        codec=str(entry.get("codec", "")),
        bitrate_kbps=bitrate,
        votes=votes,
        last_check_ok=_coerce_check(entry.get("lastcheckok")),
    )
