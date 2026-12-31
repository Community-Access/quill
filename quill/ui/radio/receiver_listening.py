"""Listening to and tuning a remote receiver (FM-DX, KiwiSDR, OpenWebRX) from inside Quill Radio.

Phases 1 to 3 of #5028.  One :class:`ReceiverListening` per Radio window, reached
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
* The protocol is an adapter's business (``quill.io.receiver_adapters``): the
  session asks it to prepare (probe, open, report a refusal as a plain reason)
  and to tune, and keeps the dial, the mode and the announcements itself.
* What is spoken goes through ``host._announce`` (spoken and brailled), and
  only what the screen reader does not already say.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from decimal import Decimal
from typing import Any

import wx

from quill.core.paths import app_data_dir
from quill.core.radio.hf_dial import (
    AM_STEPS_KHZ,
    DEFAULT_AM_STEP_KHZ,
    bands_for,
    dial_for,
    format_khz,
    mode_profile,
    next_mode,
    parse_tune_text,
    step_band,
)
from quill.core.radio.models import RadioStation
from quill.core.radio.receiver_adapter import (
    PreparedReceiver,
    ReceiverAdapter,
    ReceiverRefused,
    TuneRequest,
)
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
    OPENWEBRX_PROFILE_GUIDANCE,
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
        self._adapter: ReceiverAdapter | None = None
        self._prepared: PreparedReceiver | None = None
        #: Receive mode key on a shortwave receiver (``"usb"``); empty on FM-DX.
        self.mode = ""
        self.am_step_khz = DEFAULT_AM_STEP_KHZ
        self._url = ""
        self._settle: Any = None
        self._generation = 0
        self._preset_index = -1
        self._pending_label = ""
        #: Receivers this window has seen (the directory, manual entries, what was
        #: listened to), by identity, for Find This Station Elsewhere; in memory only.
        self.known: dict[str, RemoteReceiver] = {}
        #: Set by the scanner while a scan runs; any manual tune calls it first.
        self.scan_cancel: Callable[[], None] | None = None

    # -- plumbing -----------------------------------------------------------

    def _say(self, message: str) -> None:
        self._host._announce(message)

    def note_receivers(self, receivers: Any) -> None:
        """Remember receivers the listener has seen, so Find Elsewhere can consider them."""
        for receiver in receivers:
            if receiver.identity:
                self.known[receiver.identity] = receiver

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
            if isinstance(result, PreparedReceiver):
                result.release()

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
        from quill.io.receiver_adapters import adapter_for

        adapter: ReceiverAdapter | None
        if receiver.bridge_initial is not None and receiver.receiver_type in (
            ReceiverType.PHANTOM_SDR,
            ReceiverType.UBER_SDR,
        ):
            from quill.io.receiver_bridge import PhantomBridgeAdapter, UberBridgeAdapter

            adapter = (
                UberBridgeAdapter()
                if receiver.receiver_type is ReceiverType.UBER_SDR
                else PhantomBridgeAdapter()
            )
        else:
            adapter = adapter_for(receiver.receiver_type)
        if adapter is None:
            self._say(
                f"Playing {receiver.receiver_type.value} receivers inside Radio is not "
                "available yet. Open the receiver website to listen."
            )
            return False
        if not getattr(adapter, "playable", True):
            # Said before the consent question: no connection will be made at all.
            self._say(
                getattr(adapter, "unplayable_reason", "") or "This receiver cannot be played."
            )
            return False
        self.note_receivers((receiver,))
        if receiver.bridge_initial is not None or not is_consent_remembered(
            self._dir(), receiver.identity
        ):
            go, remember = self._ask_consent(parent or self._host.frame, receiver)
            if not go:
                self._say("No connection was made.")
                return False
            if remember and receiver.bridge_initial is None:
                remember_consent(self._dir(), receiver.identity)
        self._teardown()
        self._generation += 1
        self._say(f"Connecting to {receiver.name}...")
        self._submit(
            "radio-receiver-listen",
            # Off the UI thread: the adapter probes, opens and may refuse.
            lambda **_kw: adapter.prepare(receiver),
            lambda prepared: self._begin(receiver, adapter, prepared),
            self._listen_failed,
        )
        return True

    def _begin(
        self, receiver: RemoteReceiver, adapter: ReceiverAdapter, prepared: PreparedReceiver
    ) -> None:
        resolved = replace(
            receiver,
            access=prepared.access,
            band=prepared.band or receiver.band,
        )
        self.receiver = resolved
        self._url = prepared.url
        self._adapter = adapter
        self._prepared = prepared
        self.mode = prepared.mode
        band = resolved.band
        start = (
            prepared.state.frequency_mhz
            if prepared.state is not None and prepared.state.frequency_mhz is not None
            else None
        )
        if receiver.bridge_initial is not None:
            self.dial = None
        elif adapter.khz_dial and band is not None and start is not None:
            self.dial = dial_for(start, band, self.mode, am_step_khz=self.am_step_khz)
        elif band is not None:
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
            tags=("remote receiver", adapter.tag),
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
        if receiver.bridge_initial is not None:
            self._say(
                "The bridge started audio but its frequency is unconfirmed. "
                "Retuning is unavailable."
            )
        elif prepared.access is not ReceiverAccess.ALLOWED:
            self._say(_NO_GUEST_TUNING)

    def _listen_failed(self, error: BaseException) -> None:
        self._teardown()
        text = str(error).strip() or "The receiver could not be reached."
        if isinstance(error, ReceiverRefused):
            # A refusal is already a whole sentence with its own next step.
            self._say(f"Could not listen: {text}")
            return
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
        prepared, self._prepared = self._prepared, None
        if prepared is not None:
            prepared.release()
        self._adapter = None
        self.mode = ""
        self.receiver = None
        self.dial = None
        self._url = ""
        self._preset_index = -1

    def shutdown(self) -> None:
        self._teardown()

    # -- tuning -------------------------------------------------------------

    @property
    def khz_dial(self) -> bool:
        """True on a shortwave receiver, whose dial is read and typed in kHz."""
        return bool(self._adapter is not None and self._adapter.khz_dial)

    def _fmt(self, mhz: Decimal) -> str:
        return format_khz(mhz) if self.khz_dial else format_frequency(mhz)

    def dial_text(self) -> str:
        """The dial as the Frequency box holds it: kHz on shortwave, MHz on FM."""
        if self.dial is None:
            return ""
        value = self.dial.frequency_mhz * 1000 if self.khz_dial else self.dial.frequency_mhz
        return f"{value.normalize():f}"

    def _ready(self) -> bool:
        if self.scan_cancel is not None:
            self.scan_cancel()  # a hand on the dial ends a scan
        if (
            self.listening
            and self.receiver is not None
            and self.receiver.bridge_initial is not None
        ):
            self._say("This bridge cannot confirm frequency changes. Use its own website to tune.")
            return False
        if not self.listening or self.receiver is None or self.dial is None:
            self._say(_NOT_LISTENING)
            return False
        if self.receiver.access is not ReceiverAccess.ALLOWED:
            self._say(_NO_GUEST_TUNING)
            return False
        return True

    def _rebuild(self, mhz: Decimal, mode: str) -> None:
        """Re-seat the dial on *mhz* with *mode*'s step grid, inside the same band."""
        if self.dial is None:
            return
        profile = mode_profile(mode)
        if self.khz_dial and profile is not None:
            band = ReceiverBand(self.dial.minimum_mhz, self.dial.maximum_mhz)
            self.mode = profile.key
            self.dial = dial_for(mhz, band, self.mode, am_step_khz=self.am_step_khz)
        else:
            self.dial = replace(self.dial, frequency_mhz=mhz)

    def step(self, direction: int, *, big: bool = False) -> None:
        """Move the dial; the tune is sent once the key has been left alone."""
        if not self._ready() or self.dial is None:
            return
        moved, _at_edge = self.dial.moved(direction, big=big)
        if moved == self.dial:
            edge = "top" if direction > 0 else "bottom"
            self._say(f"{edge.capitalize()} of the band, {self._fmt(moved.frequency_mhz)}.")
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

    def mode_step(self, direction: int) -> None:
        """Next or previous receive mode (AM, USB, LSB, CW ...); one tune once settled."""
        if not self._ready() or self.dial is None:
            return
        if not self.khz_dial:
            self._say("This receiver has a single mode.")
            return
        offered = {key.lower() for key in (self._adapter.modes if self._adapter else ())}
        mode = next_mode(self.mode, direction)
        for _ in range(len(offered) + 8):
            if not offered or mode in offered or (mode == "nbfm" and "nfm" in offered):
                break
            mode = next_mode(mode, direction)
        self._rebuild(self.dial.frequency_mhz, mode)
        self._pending_label = ""
        self._settle_then_commit()

    def band_step(self, direction: int) -> None:
        """Jump to the next or previous broadcast or amateur band the receiver covers."""
        if not self._ready() or self.receiver is None or self.dial is None:
            return
        if not self.khz_dial:
            self._say("Band jumps are for shortwave receivers.")
            return
        bands = bands_for(ReceiverBand(self.dial.minimum_mhz, self.dial.maximum_mhz))
        band = step_band(self.dial.frequency_mhz, direction, bands)
        if band is None:
            edge = "last" if direction > 0 else "first"
            self._say(f"That is the {edge} band this receiver covers.")
            return
        self._rebuild(band.low_khz / 1000, band.mode)
        self._pending_label = band.name.capitalize()
        self._settle_then_commit()

    def toggle_am_step(self) -> None:
        """Switch broadcast AM between the 9 kHz and 10 kHz grids (regional)."""
        index = AM_STEPS_KHZ.index(self.am_step_khz) if self.am_step_khz in AM_STEPS_KHZ else 0
        self.am_step_khz = AM_STEPS_KHZ[(index + 1) % len(AM_STEPS_KHZ)]
        if self.dial is not None and self.khz_dial:
            self._rebuild(self.dial.frequency_mhz, self.mode)
        self._say(f"AM steps are {self.am_step_khz} kilohertz.")

    def adopt(self, mhz: Decimal, mode: str) -> None:
        """Seat the dial on a frequency a scan stopped at (the receiver is already there)."""
        if self.dial is not None:
            self._rebuild(mhz, mode or self.mode)

    def _settle_then_commit(self) -> None:
        if self._settle is not None:
            try:
                self._settle.Stop()
            except (RuntimeError, AttributeError):
                pass
        self._settle = self._schedule(SETTLE_MS, self._commit)

    def tune_to(self, mhz: Decimal, mode: str | None = None) -> bool:
        """A deliberate frequency (typed and confirmed): refused or sent at once."""
        if not self._ready() or self.receiver is None or self.dial is None:
            return False
        profile = mode_profile(mode) if mode else None
        wanted = profile.key if profile is not None else self.mode
        preview = preview_tuning(self.receiver, mhz, mode=(wanted or "FM").upper())
        if not preview.can_apply:
            self._say(
                preview.reason
                + (
                    " " + OPENWEBRX_PROFILE_GUIDANCE
                    if self.receiver.receiver_type is ReceiverType.OPENWEBRX
                    and not self.dial.within_band(mhz)
                    else ""
                )
            )
            return False
        refusal = self.dial.refusal(mhz)
        if refusal:
            self._say(
                refusal
                + (
                    " " + OPENWEBRX_PROFILE_GUIDANCE
                    if self.receiver.receiver_type is ReceiverType.OPENWEBRX
                    else ""
                )
            )
            return False
        self._rebuild(mhz, wanted)
        self._pending_label = ""
        self._commit()
        return True

    def tune_to_prompt(self) -> None:
        """Ask for a frequency and tune to it; Enter confirms, Escape leaves it."""
        if not self._ready() or self.dial is None:
            return
        from quill.ui.dialog_contract import show_modal_dialog

        if self.khz_dial:
            question = (
                "Frequency in kHz, then a mode if you like, for example 7200 LSB or 9.7 MHz AM:"
            )
        else:
            question = "Frequency in MHz, for example 98.5 or 98500 kHz:"
        dialog = wx.TextEntryDialog(
            self._host.frame, question, "Tune to Frequency", value=self.dial_text()
        )
        try:
            if show_modal_dialog(dialog, "Tune to Frequency") != wx.ID_OK:
                return
            text = dialog.GetValue()
        finally:
            dialog.Destroy()
        if self.khz_dial:
            mhz, mode = parse_tune_text(text, khz_dial=True)
        else:
            mhz, mode = parse_frequency(text), None
        if mhz is None:
            self._say("Enter a valid frequency, such as 88.1 MHz or 7100 kHz.")
            return
        self.tune_to(mhz, mode)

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
            self._say(
                f"Preset {chosen.name}: {refusal}"
                + (
                    " " + OPENWEBRX_PROFILE_GUIDANCE
                    if self.receiver.receiver_type is ReceiverType.OPENWEBRX
                    else ""
                )
            )
            return
        self._rebuild(chosen.frequency_mhz, chosen.mode if self.khz_dial else "")
        self._pending_label = f"Preset {chosen.name}"
        self._settle_then_commit()

    def _commit(self) -> None:
        self._settle = None
        adapter, prepared = self._adapter, self._prepared
        if (
            self.receiver is None
            or self.dial is None
            or adapter is None
            or prepared is None
            or not self.listening
        ):
            return
        receiver = self.receiver
        request = TuneRequest(self.dial.frequency_mhz, self.mode)
        label = self._pending_label

        def _work(**_kw: object) -> ReceiverLiveState:
            return adapter.tune(receiver, prepared, request)

        def _ok(state: ReceiverLiveState) -> None:
            sentence = tuned_sentence(state)
            self._say(f"{label}: {sentence}" if label else sentence)

        def _failed(error: BaseException) -> None:
            self._say(str(error).strip() or "The receiver did not accept the tune.")

        self._submit("radio-receiver-tune", _work, _ok, _failed)
