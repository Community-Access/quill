"""Network adapters for public remote-receiver directories.

These functions make explicit, bounded directory requests.  They never start
audio, occupy a receiver slot, or infer tuning permission.
"""

from __future__ import annotations

import json
import time
from contextlib import AbstractContextManager
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from importlib import import_module
from typing import Protocol, cast
from urllib.parse import urlsplit

import httpx

from quill.core.radio.receivers import (
    ReceiverCache,
    ReceiverLiveState,
    RemoteReceiver,
    normalize_receivers,
    parse_fmdx_payload,
    parse_kiwi_payload,
)


class _TuneSocket(Protocol):
    def send(self, message: str, /) -> None: ...


class _WebSocketConnect(Protocol):
    def __call__(
        self, uri: str, /, *, additional_headers: dict[str, str], open_timeout: float
    ) -> AbstractContextManager[_TuneSocket]: ...


def _load_websocket_connect() -> _WebSocketConnect | None:
    """Load the optional Radio transport at the typed dependency boundary."""
    try:
        client = import_module("websockets.sync.client")
    except ImportError:
        return None
    return cast(_WebSocketConnect, client.connect)


websocket_connect = _load_websocket_connect()

FMDX_URL = "https://servers.fmdx.org/api/"
KIWI_URL = "https://cdn.aethersdr.com/kiwi.json"
MAX_BYTES = 2 * 1024 * 1024
TIMEOUT_SECONDS = 15.0


def _get_json(url: str) -> object:
    with httpx.Client(
        timeout=TIMEOUT_SECONDS,
        follow_redirects=False,
        headers={"User-Agent": "QUILL-Radio/4.0"},
    ) as client:
        response = client.get(url)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        if content_type != "application/json":
            raise ValueError("The receiver directory returned an unexpected content type.")
        if len(response.content) > MAX_BYTES:
            raise ValueError("The receiver directory response is too large.")
        return json.loads(response.content)


def fetch_receivers() -> tuple[ReceiverCache, tuple[RemoteReceiver, ...]]:
    """Fetch FM-DX and Kiwi directories independently, preserving partial results."""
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
