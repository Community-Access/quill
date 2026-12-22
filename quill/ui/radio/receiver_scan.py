"""Scan a receiver's presets, and find a station on other receivers (#5028 phase 3).

The policy is written down in :mod:`quill.core.radio.receiver_scan`; this is
the part that runs it.  Both jobs are bounded, sequential, cancellable, run off
the UI thread on the task manager, are off in Safe Mode, and say their result in
plain sentences through ``host._announce`` (spoken and brailled).  Neither ever
connects anywhere the listener has not already said yes to, and neither ever
leaves a connection open.
"""

from __future__ import annotations

import threading
from decimal import Decimal
from typing import Any

import wx

from quill.core.radio.hf_dial import format_khz, mode_profile
from quill.core.radio.receiver_adapter import ReceiverRefused, TuneRequest
from quill.core.radio.receiver_dial import remembered_identities
from quill.core.radio.receiver_presets import load_presets
from quill.core.radio.receiver_scan import (
    FIND_MAX_RECEIVERS,
    SCAN_DWELL_SECONDS,
    CooldownLedger,
    Reading,
    Sighting,
    band_scan_targets,
    find_candidates,
    find_sentences,
    parse_find_query,
    scan_signal_threshold,
    scan_targets,
)
from quill.core.radio.receivers import ReceiverBand, ReceiverLiveState

__all__ = ["ReceiverScanner", "scanner_for"]

_BUSY = "A scan or a search is already running. Stop Scan ends it."


def scanner_for(host: Any) -> ReceiverScanner:
    """The one scanner for *host* (Radio's app), built on first use."""
    scanner = getattr(host, "_receiver_scanner", None)
    if scanner is None:
        from quill.ui.radio.receiver_listening import session_for

        scanner = ReceiverScanner(host, session_for(host))
        host._receiver_scanner = scanner
    return scanner  # type: ignore[no-any-return]


class ReceiverScanner:
    def __init__(self, host: Any, session: Any, *, data_dir: Any = None) -> None:
        self._host = host
        self._session = session
        self._data_dir = data_dir
        self._stop: threading.Event | None = None
        self._ledger = CooldownLedger()

    # -- plumbing -----------------------------------------------------------

    def _say(self, message: str) -> None:
        self._host._announce(message)

    def _dir(self) -> Any:
        return self._data_dir if self._data_dir is not None else self._session._dir()

    @property
    def running(self) -> bool:
        return self._stop is not None

    def _begin(self) -> threading.Event | None:
        if self._stop is not None:
            self._say(_BUSY)
            return None
        self._stop = threading.Event()
        return self._stop

    def _finish(self, stop: threading.Event) -> None:
        if self._stop is stop:
            self._stop = None
        if self._session.scan_cancel == self.cancel:
            self._session.scan_cancel = None

    def cancel(self) -> None:
        """End whatever is running, quietly (a manual tune calls this)."""
        if self._stop is not None:
            self._stop.set()

    def stop(self) -> None:
        """The Stop Scan command: end it and say so."""
        if self._stop is None:
            self._say("Nothing is scanning.")
            return
        self._stop.set()
        self._say("Scan stopped.")

    def _submit(self, name: str, work: Any, ok: Any, failed: Any, stop: threading.Event) -> None:
        def _ok(_operation: str, result: Any) -> None:
            wx.CallAfter(ok, result)

        def _failed(_operation: str, error: BaseException) -> None:
            wx.CallAfter(failed, error)

        manager = getattr(self._host, "_task_manager", None)
        if manager is None:
            self._finish(stop)
            self._say("Background work is not available.")
            return
        try:
            manager.submit(name, work, on_success=_ok, on_failure=_failed)
        except RuntimeError:
            self._finish(stop)
            self._say("Background work is not available.")

    # -- scan ---------------------------------------------------------------

    def scan(self, *, band: bool = False) -> bool:
        """Step through presets or the current band; stop on a strong signal."""
        session = self._session
        if getattr(self._host, "_safe_mode", False):
            self._say("Remote receivers are off in Safe Mode.")
            return False
        if self._stop is not None:
            self._say(_BUSY)
            return False
        if not session._ready():
            return False
        adapter, prepared, receiver = session._adapter, session._prepared, session.receiver
        if adapter is None or prepared is None or receiver is None:
            return False
        if not adapter.per_listener:
            self._say(
                "Scanning is for shortwave receivers. An FM-DX tuner is shared by everyone "
                "listening, so Radio does not sweep it."
            )
            return False
        presets = (
            band_scan_targets(session.dial, receiver.identity, session.mode)
            if band
            else scan_targets(
                load_presets(self._dir()), receiver.identity, session.dial and _band_of(session)
            )
        )
        if not presets and band:
            self._say("No higher frequencies in this band. Tune lower to scan again.")
            return False
        if not presets:
            self._say(
                "This receiver has no saved presets inside its range to scan. "
                "Save some in Radio Receivers."
            )
            return False
        stop = self._begin()
        if stop is None:
            return False
        session.scan_cancel = self.cancel
        generation = session._generation
        self._say(
            f"Scanning {len(presets)} {'band positions' if band else 'presets'}, "
            f"{SCAN_DWELL_SECONDS:g} seconds each. "
            "Stop Scan ends it."
        )

        def _work(**_kw: object) -> tuple[str, ReceiverLiveState | None, Any]:
            last = None
            for preset in presets:
                if stop.is_set() or session._generation != generation:
                    return "cancelled", None, None
                profile = mode_profile(preset.mode if adapter.khz_dial else "")
                try:
                    adapter.tune(
                        receiver,
                        prepared,
                        TuneRequest(preset.frequency_mhz, profile.key if profile else ""),
                    )
                except ReceiverRefused:
                    continue  # one preset the receiver would not take; the scan goes on
                last = preset
                if stop.wait(SCAN_DWELL_SECONDS):
                    return "cancelled", None, None
                state = adapter.read_state(receiver, prepared)
                if state is None or state.signal_dbm is None:
                    continue
                threshold = scan_signal_threshold(state.signal_unit)
                if threshold is not None and state.signal_dbm >= threshold:
                    return "found", state, preset
            return "none", None, last

        def _ok(result: tuple[str, ReceiverLiveState | None, Any]) -> None:
            self._finish(stop)
            if stop.is_set() or session._generation != generation:
                return
            kind, state, preset = result
            if kind == "found" and state is not None and state.signal_dbm is not None:
                profile = mode_profile(preset.mode)
                label = profile.label if profile is not None else preset.mode
                session.adopt(preset.frequency_mhz, profile.key if profile else "")
                self._say(
                    f"Scan stopped on {preset.name}, {format_khz(preset.frequency_mhz)} {label}, "
                    f"signal {_level(state.signal_dbm)} {state.signal_unit}."
                )
            elif kind == "none":
                if band and preset is not None:
                    session.adopt(preset.frequency_mhz, preset.mode)
                self._say(
                    "Band scan finished. No strong signal; Scan Band resumes from here."
                    if band
                    else "Scan finished. No preset had a strong signal."
                )

        def _failed(error: BaseException) -> None:
            self._finish(stop)
            self._say(f"Scan ended: {str(error).strip() or 'the receiver stopped answering.'}")

        self._submit("radio-receiver-scan", _work, _ok, _failed, stop)
        return True

    # -- find this station elsewhere ---------------------------------------

    def find_prompt(self) -> None:
        """Ask for a station name or frequency, then look."""
        if getattr(self._host, "_safe_mode", False):
            self._say("Remote receivers are off in Safe Mode.")
            return
        from quill.ui.dialog_contract import show_modal_dialog

        session = self._session
        value = session.dial_text() if session.listening and session.dial is not None else ""
        dialog = wx.TextEntryDialog(
            self._host.frame,
            "Station name from your presets, or a frequency in kHz with a mode, "
            "for example 5975 AM:",
            "Find This Station Elsewhere",
            value=value,
        )
        try:
            if show_modal_dialog(dialog, "Find This Station Elsewhere") != wx.ID_OK:
                return
            text = dialog.GetValue()
        finally:
            dialog.Destroy()
        self.find(text)

    def find(self, text: str) -> bool:
        """Look at the receivers the listener already allowed, one at a time."""
        session = self._session
        if getattr(self._host, "_safe_mode", False):
            self._say("Remote receivers are off in Safe Mode.")
            return False
        if self._stop is not None:
            self._say(_BUSY)
            return False
        presets = load_presets(self._dir())
        parsed = parse_find_query(text, presets)
        if parsed is None:
            self._say("Enter a station name you saved, or a frequency such as 5975 kHz AM.")
            return False
        mhz, mode, label = parsed
        from quill.io.receiver_adapters import adapter_for

        here = self._here(mhz, mode)
        candidates = find_candidates(
            tuple(session.known.values()),
            consented=remembered_identities(self._dir()),
            adapter_for=adapter_for,
            frequency_mhz=mhz,
            mode=mode,
            exclude=session.receiver.identity if session.listening and session.receiver else "",
            ledger=self._ledger,
        )
        if not candidates:
            self._say(
                "No other receiver you have allowed covers that frequency. Listen to a "
                "receiver and choose Remember my choice, and it is included next time."
            )
            return False
        stop = self._begin()
        if stop is None:
            return False
        session.scan_cancel = self.cancel
        name = label or f"{format_khz(mhz)}"
        self._say(
            f"Looking for {name} on {len(candidates)} receivers, one at a time. Stop Scan ends it."
        )
        request = TuneRequest(mhz, mode)

        def _work(**_kw: object) -> tuple[list[Sighting], int]:
            found: list[Sighting] = []
            failed = 0
            for receiver in candidates[:FIND_MAX_RECEIVERS]:
                if stop.is_set():
                    break
                adapter = adapter_for(receiver.receiver_type)
                if adapter is None:
                    continue
                self._ledger.mark(receiver.identity)
                try:
                    state = adapter.probe(receiver, request, stop)
                except ReceiverRefused:
                    failed += 1
                    continue
                if state.signal_dbm is not None:
                    found.append(
                        Sighting(
                            receiver,
                            Reading(mhz, state.mode or mode, state.signal_dbm, state.signal_unit),
                        )
                    )
            return found, failed

        def _ok(result: tuple[list[Sighting], int]) -> None:
            cancelled = stop.is_set()
            self._finish(stop)
            if cancelled:
                return
            found, failed = result
            sentences = find_sentences(found, here=here)
            if not sentences:
                self._say("None of those receivers could be read just now.")
                return
            for sentence in sentences:
                self._say(sentence)
            if failed:
                self._say(f"{failed} could not be reached.")
            self._say("Radio did not stay connected to any. Choose one in Radio Receivers.")

        def _failed(error: BaseException) -> None:
            self._finish(stop)
            self._say(f"The search ended: {str(error).strip() or 'a receiver stopped answering.'}")

        self._submit("radio-receiver-find", _work, _ok, _failed, stop)
        return True

    def _here(self, mhz: Decimal, mode: str) -> Reading | None:
        """The open receiver's own reading, only when it is already on that frequency."""
        session = self._session
        if not session.listening or session.dial is None or session._adapter is None:
            return None
        if session.dial.frequency_mhz != mhz or session._prepared is None:
            return None
        state = session._adapter.read_state(session.receiver, session._prepared)
        if state is None or state.signal_dbm is None:
            return None
        return Reading(mhz, session.mode or mode, state.signal_dbm, state.signal_unit)


def _band_of(session: Any) -> Any:
    dial = session.dial
    return ReceiverBand(dial.minimum_mhz, dial.maximum_mhz) if dial is not None else None


def _level(value: Decimal) -> str:
    return f"{value.normalize():f}".replace("-", "minus ")
