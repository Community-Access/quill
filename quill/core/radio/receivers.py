"""Public remote-receiver discovery and tuning policy.

This module is wx-free and owns the shared receiver contract used by Radio:
directory provenance, access states, receiver identity, range-aware tuning,
named presets, and preview-before-apply policy.

No network calls or live audio are made here.  Directory and protocol adapters
may fetch data, but they must feed this module and honor the consent gates.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from decimal import Decimal, DecimalException, InvalidOperation
from enum import StrEnum

OPENWEBRX_PROFILE_GUIDANCE = (
    "Changing the OpenWebRX profile can interrupt other listeners. "
    "In Radio Receivers, select this receiver and choose Open Receiver Website. "
    "Use the website's profile controls only if the operator permits it, "
    "then return to Radio and reconnect to read the new band."
)


class ReceiverAccess(StrEnum):
    """Whether guest tuning is known and allowed."""

    UNKNOWN = "unknown"
    LISTEN_ONLY = "listen_only"
    ALLOWED = "allowed"
    DENIED = "denied"


class ReceiverType(StrEnum):
    FM_DX = "FM-DX"
    KIWI_SDR = "KiwiSDR"
    OPENWEBRX = "OpenWebRX"
    WEBSDR = "WebSDR"
    UBER_SDR = "UberSDR"
    PHANTOM_SDR = "PhantomSDR"


@dataclass(frozen=True, slots=True)
class ReceiverBand:
    minimum_mhz: Decimal
    maximum_mhz: Decimal
    modes: tuple[str, ...] = ("FM",)


@dataclass(frozen=True, slots=True)
class RemoteReceiver:
    identity: str
    name: str
    location: str
    country: str
    receiver_type: ReceiverType
    address: str
    website: str
    source: str
    access: ReceiverAccess = ReceiverAccess.UNKNOWN
    operator_notes: str = ""
    band: ReceiverBand | None = None
    session_limit: str = ""
    offline: bool = False
    last_verified: datetime | None = None
    #: Manual, operator-confirmed bridge request. Never loaded from a directory or cache.
    bridge_initial: ReceiverPreset | None = None


@dataclass(frozen=True, slots=True)
class ReceiverPreset:
    name: str
    frequency_mhz: Decimal
    mode: str = "FM"
    filter_hz: int | None = None


@dataclass(frozen=True, slots=True)
class ReceiverCache:
    receivers: tuple[RemoteReceiver, ...] = ()
    fetched_at: datetime | None = None
    failed_sources: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class TuningPreview:
    receiver: RemoteReceiver
    frequency_mhz: Decimal
    mode: str
    filter_hz: int | None
    can_apply: bool
    reason: str = ""


@dataclass(frozen=True, slots=True)
class ReceiverLiveState:
    frequency_mhz: Decimal | None
    station_name: str = ""
    signal_dbm: Decimal | None = None
    mono: bool | None = None
    #: Receive mode key (``"usb"``) and the unit the signal figure is in, for
    #: receivers that report them (KiwiSDR does; FM-DX does not).
    mode: str = ""
    signal_unit: str = ""


def public_https_address(value: object) -> str:
    from quill.core.net_public import RefusedAddress, check_url

    if not isinstance(value, str):
        return ""
    text = value.strip()
    try:
        parts = check_url(text)
    except (RefusedAddress, ValueError):
        return ""
    if (
        parts.scheme.lower() != "https"
        or parts.query
        or parts.fragment
        or any(char.isspace() for char in text)
    ):
        return ""
    return text.rstrip("/")


def receiver_identity(address: str) -> str:
    clean = public_https_address(address)
    return clean.casefold() if clean else ""


def normalize_receivers(items: Iterable[RemoteReceiver]) -> tuple[RemoteReceiver, ...]:
    """Deduplicate by exact normalized address while preserving first listing order."""
    kept: dict[str, RemoteReceiver] = {}
    for item in items:
        identity = receiver_identity(item.address) or item.identity.strip().casefold()
        if not identity:
            continue
        normalized = replace(item, identity=identity)
        kept.setdefault(identity, normalized)
    return tuple(sorted(kept.values(), key=lambda item: item.name.casefold()))


def filter_receivers(
    receivers: Iterable[RemoteReceiver],
    *,
    query: str = "",
    receiver_type: str = "",
    country: str = "",
    access: str = "",
) -> tuple[RemoteReceiver, ...]:
    words = tuple(part for part in query.strip().casefold().split() if part)
    wanted_type = receiver_type.strip().casefold()
    wanted_country = country.strip().casefold()
    wanted_access = access.strip().casefold()
    found: list[RemoteReceiver] = []
    for receiver in receivers:
        searchable = " ".join((
            receiver.name,
            receiver.location,
            receiver.country,
            receiver.receiver_type.value,
            receiver.source,
            receiver.operator_notes,
            receiver.address,
        )).casefold()
        if words and not all(word in searchable for word in words):
            continue
        if wanted_type and wanted_type not in {"all", "any"}:
            if receiver.receiver_type.value.casefold() != wanted_type:
                continue
        if wanted_country and wanted_country not in {"all", "any"}:
            if receiver.country.casefold() != wanted_country:
                continue
        if wanted_access and wanted_access not in {"all", "any"}:
            if receiver.access.value.casefold() != wanted_access:
                continue
        found.append(receiver)
    return tuple(found)


def parse_frequency(value: str, *, default_khz: bool = False) -> Decimal | None:
    """Parse MHz, kHz, or a decimal MHz frequency without changing precision silently.

    A bare number is MHz, or kHz when *default_khz* is set (shortwave dials are
    read in kHz: ``7200`` means 7.2 MHz there).
    """
    text = " ".join(str(value or "").strip().lower().replace(",", "").split())
    if not text:
        return None
    multiplier = Decimal("1")
    if text.endswith("mhz"):
        text = text[:-3].strip()
    elif text.endswith("khz"):
        text = text[:-3].strip()
        multiplier = Decimal("0.001")
    elif text.endswith(" hz"):
        text = text[:-3].strip()
        multiplier = Decimal("0.000001")
    elif text.endswith("hz"):
        text = text[:-2].strip()
        multiplier = Decimal("0.000001")
    else:
        text = text.strip()
        if default_khz:
            multiplier = Decimal("0.001")
    try:
        mhz = Decimal(text) * multiplier
        if not mhz.is_finite() or mhz != mhz.quantize(Decimal("0.000001")):
            return None
    except (DecimalException, ValueError):
        return None
    return mhz.normalize()


def preview_tuning(
    receiver: RemoteReceiver,
    frequency_mhz: Decimal,
    *,
    mode: str = "FM",
    filter_hz: int | None = None,
) -> TuningPreview:
    """Preview without sending a protocol command."""
    if receiver.access is ReceiverAccess.UNKNOWN:
        return TuningPreview(
            receiver,
            frequency_mhz,
            mode,
            filter_hz,
            False,
            "Tuning permission is unknown. It has not been changed.",
        )
    if receiver.access is not ReceiverAccess.ALLOWED:
        return TuningPreview(
            receiver,
            frequency_mhz,
            mode,
            filter_hz,
            False,
            "This operator only permits listening. Tuning is unavailable.",
        )
    if receiver.offline:
        return TuningPreview(
            receiver,
            frequency_mhz,
            mode,
            filter_hz,
            False,
            "This receiver is offline.",
        )
    if receiver.band is not None:
        if frequency_mhz < receiver.band.minimum_mhz or frequency_mhz > receiver.band.maximum_mhz:
            return TuningPreview(
                receiver,
                frequency_mhz,
                mode,
                filter_hz,
                False,
                "The frequency is outside this receiver's advertised band.",
            )
        if mode.upper() not in {item.upper() for item in receiver.band.modes}:
            return TuningPreview(
                receiver,
                frequency_mhz,
                mode,
                filter_hz,
                False,
                f"{mode} is not available on this receiver.",
            )
    return TuningPreview(receiver, frequency_mhz, mode, filter_hz, True)


def apply_confirmed_tuning(preview: TuningPreview) -> TuningPreview:
    """Return the confirmed preview; transport adapters perform the actual command."""
    if not preview.can_apply:
        return preview
    return replace(preview, reason="Confirmed settings, ready to apply.")


def parse_fmdx_payload(payload: object) -> tuple[RemoteReceiver, ...]:
    if not isinstance(payload, Mapping):
        return ()
    rows = payload.get("dataset")
    if not isinstance(rows, list):
        return ()
    found: list[RemoteReceiver] = []
    for row in rows[:2048]:
        if not isinstance(row, Mapping) or row.get("status") != 1:
            continue
        address = public_https_address(row.get("url"))
        name = str(row.get("name") or "").strip()
        if not address or not name or len(name) > 180:
            continue
        location = str(row.get("city") or "").strip()
        country_name = str(row.get("countryName") or "").strip()
        country = str(row.get("country") or "").strip().upper()
        if country in {"GB", "UK"} or country_name.startswith("United Kingdom"):
            country = "GB"
            country_name = "United Kingdom"
        found.append(
            RemoteReceiver(
                identity=receiver_identity(address),
                name=name[:180],
                location=location[:100],
                country=country_name[:180] or country[:32],
                receiver_type=ReceiverType.FM_DX,
                address=address,
                website=address,
                source="FM-DX server directory",
            )
        )
    return normalize_receivers(found)


def parse_kiwi_payload(payload: object) -> tuple[RemoteReceiver, ...]:
    if not isinstance(payload, Mapping) or payload.get("schema") != 1:
        return ()
    rows = payload.get("receivers")
    if not isinstance(rows, list):
        return ()
    found: list[RemoteReceiver] = []
    for row in rows[:2048]:
        if not isinstance(row, Mapping):
            continue
        if row.get("ext_api", 0) <= 0 or row.get("offline") is not False:
            continue
        if row.get("flagged") is not False or row.get("status") != "active":
            continue
        address = public_https_address(row.get("url"))
        name = str(row.get("name") or "").strip()
        location = str(row.get("loc") or "").strip()
        bands = row.get("bands")
        if not address or not name or not isinstance(bands, list) or len(bands) != 2:
            continue
        try:
            low_hz = int(bands[0])
            high_hz = int(bands[1])
            minimum = Decimal(low_hz) / Decimal("1000000")
            maximum = Decimal(high_hz) / Decimal("1000000")
        except (TypeError, ValueError, InvalidOperation):
            continue
        # Most Kiwis list their range as "0 to 30 MHz" (685 of 814 in the live
        # directory on 2026-12-22).  A dial cannot start at 0 Hz, so a lower edge
        # under 1 kHz starts the dial at 1 kHz instead of dropping the receiver,
        # which had left Radio's Kiwi list empty.
        if low_hz < 0:
            continue
        minimum = max(minimum, Decimal("0.001"))
        if maximum <= minimum:
            continue
        found.append(
            RemoteReceiver(
                identity=receiver_identity(address),
                name=name[:180],
                location=location[:180],
                country="",
                receiver_type=ReceiverType.KIWI_SDR,
                address=address,
                website=address,
                source="AetherSDR public KiwiSDR directory",
                band=ReceiverBand(
                    minimum,
                    maximum,
                    ("AM", "AMN", "SAM", "LSB", "USB", "CW", "CWN", "NFM", "NBFM"),
                ),
            )
        )
    return normalize_receivers(found)


def cache_age_text(cache: ReceiverCache, now: datetime | None = None) -> str:
    if cache.fetched_at is None:
        return "No directory data has been fetched."
    clock = now or datetime.now(UTC)
    stamp = (
        cache.fetched_at
        if cache.fetched_at.tzinfo is not None
        else cache.fetched_at.replace(tzinfo=UTC)
    )
    minutes = max(0, int((clock - stamp).total_seconds() // 60))
    if minutes < 1:
        return "Directory data fetched just now."
    if minutes < 60:
        return f"Directory data fetched {minutes} minutes ago."
    hours = minutes // 60
    return f"Directory data fetched {hours} {'hour' if hours == 1 else 'hours'} ago."
