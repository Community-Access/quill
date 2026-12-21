"""Stable audio-device routing choices for playback, monitoring, and capture."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DeviceRoute:
    kind: str
    identity: str
    name: str


@dataclass(frozen=True, slots=True)
class DeviceFallbackPolicy:
    missing_device: str = "fallback"
    wait_on_original: bool = False
    private_monitor_to_speakers: bool = False


@dataclass(frozen=True, slots=True)
class DeviceRoutingSnapshot:
    output: DeviceRoute | None = None
    monitor: DeviceRoute | None = None
    recording_inputs: tuple[DeviceRoute, ...] = ()
    policy: DeviceFallbackPolicy = DeviceFallbackPolicy()


def device_transition(
    policy: DeviceFallbackPolicy,
    *,
    route_kind: str,
    original_available: bool,
    fallback_available: bool,
) -> tuple[str, str]:
    """Return (action, announcement) for a device transition."""
    if original_available:
        if policy.wait_on_original:
            return "restore", "The original device is available again."
        return "keep", ""
    if route_kind == "monitor":
        if policy.private_monitor_to_speakers:
            if fallback_available:
                return "fallback", "The monitoring route moved to the fallback speaker."
            return "pause", "The private monitor stopped before any signal reached speakers."
        return "pause", "The private monitor stopped before any signal reached speakers."
    if policy.missing_device == "pause":
        return "pause", "Playback paused because the selected device became unavailable."
    if policy.missing_device == "wait":
        return "wait", "Waiting for the selected audio device."
    if fallback_available:
        return "fallback", "The selected device is unavailable; using the fallback device."
    return "pause", "The selected device is unavailable and no fallback is available."
