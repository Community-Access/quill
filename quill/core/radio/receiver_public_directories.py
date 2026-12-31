"""Public listing contracts for UberSDR and PhantomSDR, without receiver I/O.

Source formats: madpsy/ka9q_ubersdr clients/python/public_instances_display.py
and instance_reporter.go; PhantomSDR/serverlist src/api.rs and src/servers.rs.
Neither listing establishes guest native-protocol permission or a compatible
Kiwi bridge. Discovery never infers either one.
"""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal, InvalidOperation

from quill.core.radio.receivers import (
    ReceiverBand,
    ReceiverType,
    RemoteReceiver,
    normalize_receivers,
    public_https_address,
    receiver_identity,
)


def _text(value: object, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join("".join(c if c.isprintable() else " " for c in value[: limit * 4]).split())[
        :limit
    ]


def _integer(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= 1_000_000_000 else None


def _notes(row: Mapping[str, object], fields: tuple[tuple[str, str], ...]) -> str:
    return "; ".join(
        f"{label}: {value}" for key, label in fields if (value := _text(row.get(key), 240))
    )


def _band(low: object, high: object) -> ReceiverBand | None:
    try:
        if type(low) not in (int, float) or type(high) not in (int, float):
            return None
        lo, hi = Decimal(str(low)), Decimal(str(high))
        if not lo.is_finite() or not hi.is_finite() or not 0 <= lo < hi <= 100_000_000_000:
            return None
        minimum = max(Decimal("0.001"), lo / 1_000_000)
        maximum = hi / 1_000_000
        if maximum <= minimum:
            return None
        # These are advertised range limits, not a claimed mode list.
        return ReceiverBand(minimum, maximum, ())
    except (InvalidOperation, ValueError):
        return None


def parse_ubersdr_payload(payload: object) -> tuple[RemoteReceiver, ...]:
    rows = payload.get("instances") if isinstance(payload, Mapping) else payload
    if not isinstance(rows, list):
        return ()
    found: list[RemoteReceiver] = []
    for row in rows[:2048]:
        if not isinstance(row, Mapping):
            continue
        address = public_https_address(row.get("public_url"))
        name = _text(row.get("name"), 180)
        if not address or not name:
            continue
        limits = []
        available, total = _integer(row.get("available_clients")), _integer(row.get("max_clients"))
        if available is not None and total is not None and available <= total:
            limits.append(f"{available} of {total} listener slots reported available")
        seconds = _integer(row.get("max_session_time"))
        if seconds:
            limits.append(f"Maximum session {seconds} seconds")
        if row.get("bypassed_users_only") is True:
            limits.append("Operator restricts connections to approved users")
        if row.get("human_check") is True:
            limits.append("Operator requires a human check")
        limits.append("Directory information; live access not checked")
        tuning_range = row.get("tuning_range")
        band = (
            _band(tuning_range.get("min_frequency"), tuning_range.get("max_frequency"))
            if isinstance(tuning_range, Mapping)
            else None
        )
        found.append(
            RemoteReceiver(
                identity=receiver_identity(address),
                name=name,
                location=_text(row.get("location"), 180),
                country=_text(row.get("country"), 180),
                receiver_type=ReceiverType.UBER_SDR,
                address=address,
                website=address,
                source="UberSDR public instance directory",
                operator_notes=_notes(
                    row,
                    (
                        ("callsign", "Call sign"),
                        ("description", "Description"),
                        ("antenna", "Antenna"),
                        ("hardware", "Equipment"),
                    ),
                ),
                band=band,
                session_limit="; ".join(limits),
            )
        )
    return normalize_receivers(found)


def parse_phantomsdr_payload(payload: object) -> tuple[RemoteReceiver, ...]:
    if not isinstance(payload, list):
        return ()
    found: list[RemoteReceiver] = []
    for row in payload[:2048]:
        if not isinstance(row, Mapping):
            continue
        address = public_https_address(row.get("url"))
        name = _text(row.get("name"), 180)
        if not address or not name:
            continue
        base, width = row.get("base_frequency"), row.get("bandwidth")
        band = (
            _band(base, base + width)
            if isinstance(base, (float, int))
            and not isinstance(base, bool)
            and isinstance(width, (float, int))
            and not isinstance(width, bool)
            else None
        )
        users = _integer(row.get("users"))
        session = (
            f"{users} listeners reported; limits unknown"
            if users is not None
            else "Listener limits unknown"
        )
        found.append(
            RemoteReceiver(
                identity=receiver_identity(address),
                name=name,
                location=_text(row.get("location"), 180),
                country=_text(row.get("country"), 180),
                receiver_type=ReceiverType.PHANTOM_SDR,
                address=address,
                website=address,
                source="PhantomSDR public server directory",
                operator_notes=_notes(
                    row,
                    (
                        ("hardware", "Equipment"),
                        ("antenna", "Antenna"),
                        ("remarks", "Remarks"),
                        ("description", "Description"),
                    ),
                ),
                band=band,
                session_limit=session,
            )
        )
    return normalize_receivers(found)
