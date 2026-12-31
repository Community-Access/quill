"""Network adapters for public remote-receiver directories.

These functions make explicit, bounded directory requests.  They never start
audio, occupy a receiver slot, or infer tuning permission.
"""

from __future__ import annotations

import importlib
import json
import time
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.parse import urlsplit

import httpx

from quill.core.radio.receiver_dial import band_from_static_data
from quill.core.radio.receiver_public_directories import (
    parse_phantomsdr_payload,
    parse_ubersdr_payload,
)
from quill.core.radio.receivers import (
    ReceiverBand,
    ReceiverCache,
    ReceiverLiveState,
    RemoteReceiver,
    normalize_receivers,
    parse_fmdx_payload,
    parse_kiwi_payload,
)

websocket_connect: Any
try:
    # Resolved by name: the package is optional and ships no stub in CI's
    # type-check environment, so a static import cannot be typed there.
    websocket_connect = importlib.import_module("websockets.sync.client").connect
except (ImportError, AttributeError):  # pragma: no cover - an optional transport dependency
    websocket_connect = None

FMDX_URL = "https://servers.fmdx.org/api/"
KIWI_URL = "https://cdn.aethersdr.com/kiwi.json"
UBER_URL = "https://instances.ubersdr.org/api/instances"
PHANTOM_URL = "https://phantomsdr.duckdns.org/api/v1/all"
MAX_BYTES = 2 * 1024 * 1024
TIMEOUT_SECONDS = 15.0


def _get_json(url: str) -> object:
    with httpx.Client(
        timeout=TIMEOUT_SECONDS,
        follow_redirects=False,
        headers={"User-Agent": "QUILL-Radio/4.0"},
    ) as client:
        deadline = time.monotonic() + TIMEOUT_SECONDS
        with client.stream("GET", url) as response:
            response.raise_for_status()
            content_type = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
            if content_type != "application/json":
                raise ValueError("The receiver directory returned an unexpected content type.")
            body = bytearray()
            for block in response.iter_bytes(chunk_size=64 * 1024):
                if time.monotonic() > deadline:
                    raise ValueError("The receiver directory took too long to respond.")
                if len(body) + len(block) > MAX_BYTES:
                    raise ValueError("The receiver directory response is too large.")
                body.extend(block)
        return json.loads(body)


def fetch_receivers() -> tuple[ReceiverCache, tuple[RemoteReceiver, ...]]:
    """Fetch four directories independently, preserving partial results."""
    now = datetime.now(UTC)
    found: list[RemoteReceiver] = []
    failed: list[str] = []
    try:
        found.extend(parse_fmdx_payload(_get_json(FMDX_URL)))
    except (httpx.HTTPError, json.JSONDecodeError, ValueError, OSError):
        failed.append("FM-DX")
    try:
        found.extend(parse_kiwi_payload(_get_json(KIWI_URL)))
    except (httpx.HTTPError, json.JSONDecodeError, ValueError, OSError):
        failed.append("AetherSDR KiwiSDR")
    try:
        found.extend(parse_ubersdr_payload(_get_json(UBER_URL)))
    except (httpx.HTTPError, json.JSONDecodeError, ValueError, OSError):
        failed.append("UberSDR")
    try:
        found.extend(parse_phantomsdr_payload(_get_json(PHANTOM_URL)))
    except (httpx.HTTPError, json.JSONDecodeError, ValueError, OSError):
        failed.append("PhantomSDR")
    receivers = normalize_receivers(found)
    cache = ReceiverCache(receivers=receivers, fetched_at=now, failed_sources=tuple(failed))
    return cache, receivers


def mark_failed_receiver(receiver: RemoteReceiver) -> RemoteReceiver:
    """Mark a stale session as offline without changing operator permission."""
    return replace(receiver, offline=True)


def fm_dx_live_state(address: str) -> ReceiverLiveState:
    """Read FM-DX live frequency, RDS station name and optional signal."""
    clean = address.rstrip("/")
    with httpx.Client(timeout=TIMEOUT_SECONDS, follow_redirects=False) as client:
        response = client.get(f"{clean}/api", headers={"Cache-Control": "no-cache"})
        response.raise_for_status()
        payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("The FM-DX receiver returned an invalid status.")
    try:
        mhz = Decimal(str(payload["freq"]))
    except (KeyError, InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError("The FM-DX receiver did not report a frequency.") from exc
    station = str(payload.get("ps") or "").strip()
    signal_value = payload.get("sig")
    signal: Decimal | None = None
    try:
        candidate = Decimal(str(signal_value))
        if Decimal("-200") <= candidate <= Decimal("200"):
            signal = candidate
    except (InvalidOperation, ValueError, TypeError):
        signal = None
    mono_value = payload.get("stForced")
    mono = (
        True
        if mono_value is True or mono_value in (1, "1")
        else (False if mono_value is False or mono_value in (0, "0") else None)
    )
    return ReceiverLiveState(mhz, station, signal, mono)


def fm_dx_guest_access(address: str) -> str:
    """Recheck the FM-DX player page immediately before a tuning command."""
    clean = address.rstrip("/")
    with httpx.Client(timeout=TIMEOUT_SECONDS, follow_redirects=False) as client:
        response = client.get(clean)
        response.raise_for_status()
        html = response.text
    lowered = html.lower()
    if "tuner-status" in lowered:
        return "denied"
    if 'input id="commandinput"' in lowered or "input#commandinput" in lowered:
        if 'commandinput" disabled' in lowered or 'commandinput" readonly' in lowered:
            return "denied"
        return "allowed"
    return "unknown"


def fm_dx_tune(address: str, mhz: Decimal) -> ReceiverLiveState:
    """Send one confirmed FM-DX text-channel tune command."""
    access = fm_dx_guest_access(address)
    if access != "allowed":
        if access == "denied":
            raise RuntimeError("This receiver denies guest tuning.")
        raise RuntimeError("Tuning permission is unknown. Tuning was not changed.")
    if websocket_connect is None:
        raise RuntimeError("The WebSocket tuning transport is unavailable.")
    clean = address.rstrip("/")
    parts = urlsplit(clean)
    scheme = "wss" if parts.scheme == "https" else "ws"
    socket_url = f"{scheme}://{parts.netloc}{parts.path.rstrip('/')}/text"
    origin = f"{parts.scheme}://{parts.netloc}"
    command = f"T{(mhz * 1000).quantize(Decimal('1')):.0f}"
    with websocket_connect(
        socket_url,
        additional_headers={"Origin": origin},
        open_timeout=TIMEOUT_SECONDS,
    ) as socket:
        socket.send(command)
    deadline = time.monotonic() + 3.0
    while time.monotonic() < deadline:
        state = fm_dx_live_state(clean)
        if state.frequency_mhz == mhz:
            return state
        time.sleep(0.35)
    raise RuntimeError("The receiver did not confirm the tuned frequency.")


def fm_dx_static_data(address: str) -> ReceiverBand | None:
    """Read the server's own tuning limits from ``/static_data``, if it states them.

    Called once, after the listener has consented to connect.  A missing,
    unreadable or implausible answer is not an error: the caller falls back to
    the standard FM band.
    """
    clean = address.rstrip("/")
    try:
        with httpx.Client(timeout=TIMEOUT_SECONDS, follow_redirects=False) as client:
            response = client.get(f"{clean}/static_data")
            response.raise_for_status()
            if len(response.content) > MAX_BYTES:
                return None
            return band_from_static_data(response.json())
    except (httpx.HTTPError, ValueError, OSError):
        return None
