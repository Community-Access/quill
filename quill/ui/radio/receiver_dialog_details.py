"""Readable, non-interactive detail panel for the radio receiver browser."""

from __future__ import annotations

from pathlib import Path

from quill.core.radio.receiver_presets import load_presets
from quill.core.radio.receivers import (
    OPENWEBRX_PROFILE_GUIDANCE,
    ReceiverType,
    RemoteReceiver,
)
from quill.ui.radio.receiver_dialog import access_text


def receiver_details(receiver: RemoteReceiver, data_dir: Path, native_unverified: bool) -> str:
    notes = receiver.operator_notes or "No operator notes are available."
    website = receiver.website or "No website address is available."
    session = receiver.session_limit or "Session limits are unknown."
    names = [
        preset.name
        for preset in load_presets(data_dir)
        if preset.receiver_identity == receiver.identity
    ]
    preset_text = ", ".join(names) if names else "No named presets."
    band = receiver.band
    range_text = (
        f"{band.minimum_mhz:f} to {band.maximum_mhz:f} MHz (directory range)"
        if band is not None
        else "Range unknown"
    )
    return (
        f"{notes}\n\nSource: {receiver.source}\nWebsite: {website}\n"
        f"Access: {access_text(receiver.access)}\nSession: {session}\n"
        f"Range: {range_text}\n"
        f"Presets: {preset_text}"
        + (
            "\n\n" + OPENWEBRX_PROFILE_GUIDANCE
            if receiver.receiver_type is ReceiverType.OPENWEBRX
            else ""
        )
        + (
            f"\n\nManual bridge initial request: {receiver.bridge_initial.frequency_mhz:f} MHz "
            f"{receiver.bridge_initial.mode}. Frequency cannot be confirmed; no retune or scan."
            if receiver.bridge_initial is not None
            else ""
        )
        + (
            "\n\nNative listening and tuning are not verified for this receiver type. "
            "Open Receiver Website to use its own controls."
            if native_unverified
            else ""
        )
    )
