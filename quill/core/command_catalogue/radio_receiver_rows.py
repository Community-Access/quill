"""Receiver commands in the Radio catalogue."""

from __future__ import annotations

from quill.core.command_catalogue.spec import CommandSpec, Risk

_S = Risk.SAFE
_C = Risk.CONFIRM
_N = Risk.NEVER
_R = ("radio",)

RECEIVER_ROWS: tuple[CommandSpec, ...] = (
    CommandSpec(
        "radio.receiver_tune_up",
        "Tune Receiver Up",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_tune_down",
        "Tune Receiver Down",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_tune_big_up",
        "Tune Receiver Up by a Big Step",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_tune_big_down",
        "Tune Receiver Down by a Big Step",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_band_low",
        "Tune Receiver to the Lowest Frequency",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_band_high",
        "Tune Receiver to the Highest Frequency",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_tune_to",
        "Tune Receiver to a Frequency",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_preset_next",
        "Next Receiver Preset",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_preset_previous",
        "Previous Receiver Preset",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_mode_next",
        "Next Receiver Mode",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_mode_previous",
        "Previous Receiver Mode",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_band_next",
        "Next Receiver Band",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_band_previous",
        "Previous Receiver Band",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_am_step",
        "Switch the Receiver AM Step Between 9 and 10 kHz",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_scan",
        "Scan the Receiver's Presets",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_scan_band",
        "Scan the Current Receiver Band",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_scan_stop",
        "Stop Scanning or Searching Receivers",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
    CommandSpec(
        "radio.receiver_find_elsewhere",
        "Find This Station on Other Receivers",
        risk=_N,
        group="Receivers",
        where="the Station menu, Receiver Dial",
        apps=_R,
    ),
)
