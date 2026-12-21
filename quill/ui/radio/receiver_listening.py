"""Listening to and tuning a remote FM-DX receiver from inside Quill Radio.

Phase 1 of #5028.  One :class:`ReceiverListening` per Radio window, reached
through :func:`session_for`.  It owns the *session*: which receiver, the dial,
the loopback audio relay, and the generation counter that drops a stale answer.
The audio itself plays through the ordinary ``RadioPlayerController`` as a
station whose URL is the relay's loopback address, so volume, pause, Stop,
recording, Pinned Listening and Mark Live Moment all work unchanged.

Rules this keeps (see the issue's "Is it allowed?"):

* Safe Mode: no receiver connection is made.
* Consent first: nothing is contacted before the person has said yes (or has
  asked Radio to remember a yes for that receiver).
* ``denied`` plays and tunes nothing; a receiver that only listens plays and
  never gets a tune command; only guest-tunable receivers are tuned.
* A held arrow key moves the dial and sends one command once it settles.
* Everything off the UI thread runs on the task manager; results come back
  through ``wx.CallAfter`` and are dropped when a newer request exists.
* What is spoken goes through ``host._announce`` (spoken and brailled), and
  only what the screen reader does not already say.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from decimal import Decimal
from typing import Any

import wx

from quill.core.paths import app_data_dir
from quill.core.radio.models import RadioStation
from quill.core.radio.receiver_dial import (
    SETTLE_MS,
    FrequencyDial,
    format_frequency,
    is_consent_remembered,
    listen_policy,
    remember_consent,
    tuned_sentence,
)
from quill.core.radio.receiver_presets import load_presets
from quill.core.radio.receivers import (
    ReceiverAccess,
    ReceiverBand,
    ReceiverLiveState,
    ReceiverType,
    RemoteReceiver,
    parse_frequency,
    preview_tuning,
)

__all__ = ["ReceiverListening", "session_for"]

_NOT_LISTENING = "Listen to a receiver first. Choose one in Radio Receivers."
_NO_GUEST_TUNING = "Guests cannot tune this receiver, so it only plays."


@dataclass(frozen=True, slots=True)
class _Prepared:
    access: ReceiverAccess
    state: ReceiverLiveState | None
    band: ReceiverBand | None
    url: str
    relay: Any


def session_for(host: Any) -> ReceiverListening:
    """The one session for *host* (Radio's app), built on first use."""
    session = getattr(host, "_receiver_session", None)
    if session is None:
        session = ReceiverListening(host)
        host._receiver_session = session
    return session  # type: ignore[no-any-return]


class ReceiverListening:
    def __init__(
        self,
        host: Any,
        *,
        ask_consent: Callable[[Any, RemoteReceiver], tuple[bool, bool]] | None = None,
        schedule: Callable[[int, Callable[[], None]], Any] | None = None,
        data_dir: Any = None,
    ) -> None:
        self._host = host
        self._ask_consent = ask_consent or self._default_consent
        self._schedule = schedule or (lambda ms, fn: wx.CallLater(ms, fn))
        self._data_dir = data_dir
        self.receiver: RemoteReceiver | None = None
        self.dial: FrequencyDial | None = None
        self._relay: Any = None
        self._url = ""
        self._settle: Any = None
        self._generation = 0
        self._preset_index = -1
        self._pending_label = ""

    # -- plumbing -----------------------------------------------------------

    def _say(self, message: str) -> None:
        self._host._announce(message)

    def _dir(self) -> Any:
        return self._data_dir if self._data_dir is not None else app_data_dir()

    def _default_consent(self, parent: Any, receiver: RemoteReceiver) -> tuple[bool, bool]:
        from quill.ui.radio.receiver_consent_dialog import ask_receiver_consent

        return ask_receiver_consent(parent, receiver, self._host._announce)

    def _submit(
        self,
        name: str,
        work: Callable[..., Any],
        ok: Callable[[Any], None],
        failed: Callable[[BaseException], None],
    ) -> None:
        generation = self._generation

        def _arrived(result: Any) -> None:
            if generation == self._generation:
                ok(result)
                return
            # Superseded while it ran: release anything it opened.
            leftover = getattr(result, "relay", None)
            if leftover is not None:
                leftover.stop()

        def _ok(_operation: str, result: Any) -> None:
            wx.CallAfter(_arrived, result)

        def _failed(_operation: str, error: BaseException) -> None:
            wx.CallAfter(lambda: generation == self._generation and failed(error))

        manager = getattr(self._host, "_task_manager", None)
        if manager is None:
            failed(RuntimeError("Background work is not available."))
            return
        try:
            manager.submit(name, work, on_success=_ok, on_failure=_failed)
        except RuntimeError as error:
            failed(error)

    @property
    def listening(self) -> bool:
        """True while the player is on this session's receiver audio."""
        if self.receiver is None or not self._url:
            return False
        controller = getattr(self._host, "_radio_controller", None)
        state = getattr(controller, "state", None)
        station = getattr(state, "station", None)
        if station is None or getattr(station, "stream_url", "") != self._url:
            return False
        return str(getattr(getattr(state, "state", None), "name", "")) != "STOPPED"

    # -- listen / stop ------------------------------------------------------

    def listen(self, receiver: RemoteReceiver, parent: Any = None) -> bool:
        """Consent, probe, then play *receiver*'s audio.  False when refused now."""
        if getattr(self._host, "_safe_mode", False):
            self._say("Remote receivers are off in Safe Mode.")
            return False
        can_listen, _can_tune, reason = listen_policy(receiver)
        if not can_listen:
            self._say(reason)
            return False
        if receiver.receiver_type is not ReceiverType.FM_DX:
            self._say(
                f"Playing {receiver.receiver_type.value} receivers inside Radio is not "
                "available yet. Open the receiver website to listen."
            )
            return False
        if not is_consent_remembered(self._dir(), receiver.identity):
            go, remember = self._ask_consent(parent or self._host.frame, receiver)
            if not go:
                self._say("No connection was made.")
                return False
            if remember:
                remember_consent(self._dir(), receiver.identity)
        self._teardown()
        self._generation += 1
        self._say(f"Connecting to {receiver.name}...")
        self._submit(
            "radio-receiver-listen",
            lambda **_kw: self._prepare(receiver),
            lambda prepared: self._begin(receiver, prepared),
            self._listen_failed,
        )
        return True

    def _prepare(self, receiver: RemoteReceiver) -> _Prepared:
        """Off the UI thread: probe access, read live state and band, open the relay."""
        from quill.io.fmdx_audio import FmDxAudioRelay
        from quill.io.radio_receivers import (
            fm_dx_guest_access,
            fm_dx_live_state,
            fm_dx_static_data,
        )

        probed = fm_dx_guest_access(receiver.address)
        state: ReceiverLiveState | None
        try:
            state = fm_dx_live_state(receiver.address)
        except (OSError, ValueError, RuntimeError):
            state = None
        band = fm_dx_static_data(receiver.address)
        relay = FmDxAudioRelay()
        url = relay.start(receiver.address)
        # A fresh probe can grant tuning only to a receiver not already marked
        # listen-only by its operator notes; it never upgrades such a mark.
        if probed == "allowed" and receiver.access is not ReceiverAccess.LISTEN_ONLY:
            access = ReceiverAccess.ALLOWED
        else:
            access = ReceiverAccess.LISTEN_ONLY
        return _Prepared(access, state, band, url, relay)

    def _begin(self, receiver: RemoteReceiver, prepared: _Prepared) -> None:
        resolved = replace(
            receiver,
            access=prepared.access,
            band=prepared.band or receiver.band,
        )
        self.receiver = resolved
        self._url = prepared.url
        self._relay = prepared.relay
        band = resolved.band
        start = (
            prepared.state.frequency_mhz
            if prepared.state is not None and prepared.state.frequency_mhz is not None
            else None
        )
        if band is not None:
            self.dial = FrequencyDial(
                start if start is not None else band.minimum_mhz,
                band.minimum_mhz,
                band.maximum_mhz,
            )
        else:
            self.dial = (
                FrequencyDial(start) if start is not None else FrequencyDial(Decimal("87.5"))
            )
        station = RadioStation(
            name=receiver.name,
            stream_url=prepared.url,
            station_uuid=f"receiver:{receiver.identity}",
            homepage=receiver.website,
            source="Remote receiver",
            tags=("remote receiver", "FM-DX"),
        )
        controller = getattr(self._host, "_radio_controller", None)
        if controller is None:
            self._listen_failed(RuntimeError("The Radio player is not ready."))
            return
        controller.play_station(station)
        if prepared.state is not None and prepared.state.frequency_mhz is not None:
            self._say(tuned_sentence(prepared.state, receiver_name=receiver.name))
        else:
            self._say(f"Listening to {receiver.name}.")
        if prepared.access is not ReceiverAccess.ALLOWED:
            self._say(_NO_GUEST_TUNING)

    def _listen_failed(self, error: BaseException) -> None:
        self._teardown()
        text = str(error).strip() or "The receiver could not be reached."
        self._say(f"Could not listen: {text} Choose another receiver, or try again later.")

    def stop(self) -> None:
        """Stop the audio if it is this receiver's, and release the connection."""
        name = self.receiver.name if self.receiver is not None else ""
        was = self.listening
        if was:
            controller = getattr(self._host, "_radio_controller", None)
            if controller is not None:
                controller.stop()
        self._teardown()
        if was:
            self._say(f"Stopped listening to {name}.")

    def _teardown(self) -> None:
        self._generation += 1
        if self._settle is not None:
            try:
                self._settle.Stop()
            except (RuntimeError, AttributeError):
                pass
            self._settle = None
        relay, self._relay = self._relay, None
        if relay is not None:
            relay.stop()
        self.receiver = None
        self.dial = None
        self._url = ""
        self._preset_index = -1

    def shutdown(self) -> None:
        self._teardown()

    # -- tuning -------------------------------------------------------------

    def _ready(self) -> bool:
        if not self.listening or self.receiver is None or self.dial is None:
            self._say(_NOT_LISTENING)
            return False
        if self.receiver.access is not ReceiverAccess.ALLOWED:
            self._say(_NO_GUEST_TUNING)
            return False
        return True

    def step(self, direction: int, *, big: bool = False) -> None:
        """Move the dial; the tune is sent once the key has been left alone."""
        if not self._ready() or self.dial is None:
            return
        moved, at_edge = self.dial.moved(direction, big=big)
        if moved == self.dial:
            edge = "top" if direction > 0 else "bottom"
            self._say(f"{edge.capitalize()} of the band, {format_frequency(moved.frequency_mhz)}.")
            return
        self.dial = moved
        self._pending_label = ""
        self._settle_then_commit()

    def edge(self, *, high: bool) -> None:
        if not self._ready() or self.dial is None:
            return
        self.dial = self.dial.edge(high=high)
        self._pending_label = ""
        self._settle_then_commit()

    def _settle_then_commit(self) -> None:
        if self._settle is not None:
            try:
                self._settle.Stop()
            except (RuntimeError, AttributeError):
                pass
        self._settle = self._schedule(SETTLE_MS, self._commit)

    def tune_to(self, mhz: Decimal) -> bool:
        """A deliberate frequency (typed and confirmed): refused or sent at once."""
        if not self._ready() or self.receiver is None or self.dial is None:
            return False
        preview = preview_tuning(self.receiver, mhz)
        if not preview.can_apply:
            self._say(preview.reason)
            return False
        refusal = self.dial.refusal(mhz)
        if refusal:
            self._say(refusal)
            return False
        self.dial = replace(self.dial, frequency_mhz=mhz)
        self._pending_label = ""
        self._commit()
        return True

    def tune_to_prompt(self) -> None:
        """Ask for a frequency and tune to it; Enter confirms, Escape leaves it."""
        if not self._ready() or self.dial is None:
            return
        from quill.ui.dialog_contract import show_modal_dialog

        dialog = wx.TextEntryDialog(
            self._host.frame,
            "Frequency in MHz, for example 98.5 or 98500 kHz:",
            "Tune to Frequency",
            value=f"{self.dial.frequency_mhz.normalize():f}",
        )
        try:
            if show_modal_dialog(dialog, "Tune to Frequency") != wx.ID_OK:
                return
            text = dialog.GetValue()
        finally:
            dialog.Destroy()
        mhz = parse_frequency(text)
        if mhz is None:
            self._say("Enter a valid frequency, such as 88.1 MHz or 7100 kHz.")
            return
        self.tune_to(mhz)

    def preset_step(self, direction: int) -> None:
        """Recall the next or previous saved preset for this receiver."""
        if not self._ready() or self.receiver is None or self.dial is None:
            return
        presets = [
            item
            for item in load_presets(self._dir())
            if item.receiver_identity == self.receiver.identity
        ]
        if not presets:
            self._say("This receiver has no saved presets. Save one in Radio Receivers.")
            return
        index = (self._preset_index + (1 if direction > 0 else -1)) % len(presets)
        self._preset_index = index
        chosen = presets[index]
        refusal = self.dial.refusal(chosen.frequency_mhz)
        if refusal:
            self._say(f"Preset {chosen.name}: {refusal}")
            return
        self.dial = replace(self.dial, frequency_mhz=chosen.frequency_mhz)
        self._pending_label = f"Preset {chosen.name}"
        self._settle_then_commit()

    def _commit(self) -> None:
        self._settle = None
        if self.receiver is None or self.dial is None or not self.listening:
            return
        address = self.receiver.address
        target = self.dial.frequency_mhz
        label = self._pending_label

        def _work(**_kw: object) -> ReceiverLiveState:
            from quill.io.radio_receivers import fm_dx_tune

            return fm_dx_tune(address, target)

        def _ok(state: ReceiverLiveState) -> None:
            sentence = tuned_sentence(state)
            self._say(f"{label}: {sentence}" if label else sentence)

        def _failed(error: BaseException) -> None:
            self._say(str(error).strip() or "The receiver did not accept the tune.")

        self._submit("radio-receiver-tune", _work, _ok, _failed)
