"""The receiver protocols Radio can listen to: FM-DX and KiwiSDR (#5028).

Each adapter implements :class:`~quill.core.radio.receiver_adapter.ReceiverAdapter`
for one protocol, so the listening session (``quill.ui.radio.receiver_listening``)
knows nothing about either.  :func:`adapter_for` is the one place a receiver
type is mapped to a transport; a type with no adapter (OpenWebRX, WebSDR)
is simply not playable inside Radio yet.  OpenWebRX is played the way a Kiwi is
(its own WebSocket); WebSDR's audio protocol is not published, so its adapter
exists only to say so in a plain sentence and point at the website.

Nothing here connects at import or construction.  ``prepare`` is called by the
session only after the listener has consented, and off the UI thread.
"""

from __future__ import annotations

import threading
from decimal import Decimal

from quill.core.radio.hf_dial import HF_MODES, mode_profile, start_frequency
from quill.core.radio.receiver_adapter import (
    PreparedReceiver,
    ReceiverAdapter,
    ReceiverRefused,
    TuneRequest,
)
from quill.core.radio.receivers import (
    ReceiverAccess,
    ReceiverBand,
    ReceiverLiveState,
    ReceiverType,
    RemoteReceiver,
)
from quill.io.openwebrx_audio import OPENWEBRX_MODES

__all__ = ["FmDxAdapter", "KiwiAdapter", "OpenWebRxAdapter", "WebSdrAdapter", "adapter_for"]

#: How long a probe holds a receiver, so its AGC settles before the S-meter is read.
PROBE_DWELL_SECONDS = 1.5

#: A Kiwi covers about 10 kHz to 30 MHz; used when the directory states no range.
_KIWI_DEFAULT_BAND = ReceiverBand(
    Decimal("0.01"), Decimal("30"), tuple(profile.key.upper() for profile in HF_MODES)
)


class FmDxAdapter:
    """FM-DX webserver: HTTP or WebSocket audio, a ``/text`` control socket."""

    receiver_type = ReceiverType.FM_DX
    tag = "FM-DX"
    khz_dial = False
    modes: tuple[str, ...] = ()
    default_mode = ""
    per_listener = False
    playable = True

    def prepare(self, receiver: RemoteReceiver) -> PreparedReceiver:
        from quill.io import radio_receivers as rr
        from quill.io.fmdx_audio import FmDxAudioRelay

        probed = rr.fm_dx_guest_access(receiver.address)
        state: ReceiverLiveState | None
        try:
            state = rr.fm_dx_live_state(receiver.address)
        except (OSError, ValueError, RuntimeError):
            state = None
        band = rr.fm_dx_static_data(receiver.address)
        relay = FmDxAudioRelay()
        url = relay.start(receiver.address)
        # A fresh probe can grant tuning only to a receiver not already marked
        # listen-only by its operator notes; it never upgrades such a mark.
        if probed == "allowed" and receiver.access is not ReceiverAccess.LISTEN_ONLY:
            access = ReceiverAccess.ALLOWED
        else:
            access = ReceiverAccess.LISTEN_ONLY
        return PreparedReceiver(access, state, band, url, relay)

    def tune(
        self, receiver: RemoteReceiver, prepared: PreparedReceiver, request: TuneRequest
    ) -> ReceiverLiveState:
        from quill.io import radio_receivers as rr

        return rr.fm_dx_tune(receiver.address, request.frequency_mhz)

    def read_state(
        self, receiver: RemoteReceiver, prepared: PreparedReceiver
    ) -> ReceiverLiveState | None:
        from quill.io import radio_receivers as rr

        try:
            return rr.fm_dx_live_state(receiver.address)
        except (OSError, ValueError, RuntimeError):
            return None

    def probe(
        self, receiver: RemoteReceiver, request: TuneRequest, stop: threading.Event
    ) -> ReceiverLiveState:
        raise ReceiverRefused(
            "An FM-DX receiver has one tuner for everybody, so Radio never moves it to look around."
        )


class KiwiAdapter:
    """KiwiSDR: one guest WebSocket carries the audio and the tune commands."""

    receiver_type = ReceiverType.KIWI_SDR
    tag = "KiwiSDR"
    khz_dial = True
    modes = tuple(profile.key.upper() for profile in HF_MODES)
    default_mode = "am"
    per_listener = True
    playable = True

    def prepare(self, receiver: RemoteReceiver) -> PreparedReceiver:
        from quill.io.fmdx_audio import ReceiverAudioRelay
        from quill.io.kiwisdr_audio import KiwiAudioError, KiwiStream

        band = receiver.band or _KIWI_DEFAULT_BAND
        frequency, mode = start_frequency(band)
        profile = mode_profile(mode)
        if profile is None:  # pragma: no cover - the plan only names known modes
            raise ReceiverRefused("This receiver's starting mode is not known.")
        stream = KiwiStream(receiver.address)
        try:
            connection = stream.connect(
                profile.key, frequency * 1000, profile.low_hz, profile.high_hz
            )
        except KiwiAudioError as error:
            stream.close()
            raise ReceiverRefused(str(error)) from error
        relay = ReceiverAudioRelay(stream.opener, content_type="audio/wav", extension="wav")
        url = relay.start(receiver.address)
        access = (
            ReceiverAccess.LISTEN_ONLY
            if receiver.access is ReceiverAccess.LISTEN_ONLY
            else ReceiverAccess.ALLOWED
        )
        state = ReceiverLiveState(frequency, "", connection.signal_dbm, None, profile.key, "dBm")
        return PreparedReceiver(
            access, state, band, url, relay, handle=stream, mode=profile.key, close=stream.close
        )

    def tune(
        self, receiver: RemoteReceiver, prepared: PreparedReceiver, request: TuneRequest
    ) -> ReceiverLiveState:
        from quill.io.kiwisdr_audio import KiwiAudioError

        profile = mode_profile(request.mode or prepared.mode)
        if profile is None:
            raise ReceiverRefused(f"{request.mode} is not a mode this receiver offers.")
        low = profile.low_hz if request.low_hz is None else request.low_hz
        high = profile.high_hz if request.high_hz is None else request.high_hz
        try:
            signal = prepared.handle.tune(profile.key, request.frequency_mhz * 1000, low, high)
        except KiwiAudioError as error:
            raise ReceiverRefused(str(error)) from error
        return ReceiverLiveState(request.frequency_mhz, "", signal, None, profile.key, "dBm")

    def read_state(
        self, receiver: RemoteReceiver, prepared: PreparedReceiver
    ) -> ReceiverLiveState | None:
        """The last S-meter reading the open session carries; nothing is sent."""
        signal = prepared.handle.signal_dbm if prepared.handle is not None else None
        if signal is None:
            return None
        return ReceiverLiveState(None, "", signal, None, prepared.mode, "dBm")

    def probe(
        self, receiver: RemoteReceiver, request: TuneRequest, stop: threading.Event
    ) -> ReceiverLiveState:
        from quill.io.kiwisdr_audio import KiwiAudioError, KiwiConnection, probe_signal

        profile = mode_profile(request.mode or self.default_mode)
        if profile is None:
            raise ReceiverRefused(f"{request.mode} is not a mode this receiver offers.")
        try:
            signal = probe_signal(
                KiwiConnection.open,
                receiver.address,
                mode=profile.key,
                freq_khz=request.frequency_mhz * 1000,
                low_hz=profile.low_hz,
                high_hz=profile.high_hz,
                dwell=PROBE_DWELL_SECONDS,
                stop=stop,
            )
        except KiwiAudioError as error:
            raise ReceiverRefused(str(error)) from error
        return ReceiverLiveState(request.frequency_mhz, "", signal, None, profile.key, "dBm")


#: OpenWebRX's S-meter is reported relative to the receiver's own scale (unverified).
_OWRX_UNIT = "dB"


class OpenWebRxAdapter:
    """OpenWebRX: one guest WebSocket at ``ws/`` carries the audio and the tune messages."""

    receiver_type = ReceiverType.OPENWEBRX
    tag = "OpenWebRX"
    khz_dial = True
    modes = OPENWEBRX_MODES
    default_mode = "am"
    per_listener = True
    playable = True

    def prepare(self, receiver: RemoteReceiver) -> PreparedReceiver:
        from quill.io.fmdx_audio import ReceiverAudioError, ReceiverAudioRelay
        from quill.io.kiwisdr_audio import KiwiStream
        from quill.io.openwebrx_audio import owrx_connector

        # The receiver's slice is only known once it has said so, so the first
        # connection starts where the receiver itself starts (frequency 0).
        band = receiver.band
        profile = mode_profile("am")
        if profile is None:  # pragma: no cover - the plan only names known modes
            raise ReceiverRefused("This receiver's starting mode is not known.")
        stream = KiwiStream(receiver.address, connector=owrx_connector)
        try:
            connection = stream.connect(profile.key, Decimal(0), profile.low_hz, profile.high_hz)
        except ReceiverAudioError as error:
            stream.close()
            raise ReceiverRefused(str(error)) from error
        relay = ReceiverAudioRelay(stream.opener, content_type="audio/wav", extension="wav")
        url = relay.start(receiver.address)
        access = (
            ReceiverAccess.LISTEN_ONLY
            if receiver.access is ReceiverAccess.LISTEN_ONLY
            else ReceiverAccess.ALLOWED
        )
        frequency = getattr(connection, "freq_mhz", None)
        # The slice the receiver streams is the truth about its band: use it.
        slice_band = _slice_band(connection) or band
        state = ReceiverLiveState(
            frequency, "", connection.signal_dbm, None, profile.key, _OWRX_UNIT
        )
        return PreparedReceiver(
            access,
            state,
            slice_band,
            url,
            relay,
            handle=stream,
            mode=profile.key,
            close=stream.close,
        )

    def tune(
        self, receiver: RemoteReceiver, prepared: PreparedReceiver, request: TuneRequest
    ) -> ReceiverLiveState:
        from quill.io.fmdx_audio import ReceiverAudioError

        profile = mode_profile(request.mode or prepared.mode)
        if profile is None:
            raise ReceiverRefused(f"{request.mode} is not a mode this receiver offers.")
        low = profile.low_hz if request.low_hz is None else request.low_hz
        high = profile.high_hz if request.high_hz is None else request.high_hz
        try:
            signal = prepared.handle.tune(profile.key, request.frequency_mhz * 1000, low, high)
        except ReceiverAudioError as error:
            raise ReceiverRefused(str(error)) from error
        return ReceiverLiveState(request.frequency_mhz, "", signal, None, profile.key, _OWRX_UNIT)

    def read_state(
        self, receiver: RemoteReceiver, prepared: PreparedReceiver
    ) -> ReceiverLiveState | None:
        signal = prepared.handle.signal_dbm if prepared.handle is not None else None
        if signal is None:
            return None
        return ReceiverLiveState(None, "", signal, None, prepared.mode, _OWRX_UNIT)

    def probe(
        self, receiver: RemoteReceiver, request: TuneRequest, stop: threading.Event
    ) -> ReceiverLiveState:
        from quill.io.fmdx_audio import ReceiverAudioError
        from quill.io.kiwisdr_audio import probe_signal
        from quill.io.openwebrx_audio import owrx_connector

        profile = mode_profile(request.mode or self.default_mode)
        if profile is None or profile.key.upper() not in OPENWEBRX_MODES:
            raise ReceiverRefused(f"{request.mode} is not a mode this receiver offers.")
        try:
            signal = probe_signal(
                owrx_connector,
                receiver.address,
                mode=profile.key,
                freq_khz=request.frequency_mhz * 1000,
                low_hz=profile.low_hz,
                high_hz=profile.high_hz,
                dwell=PROBE_DWELL_SECONDS,
                stop=stop,
            )
        except ReceiverAudioError as error:
            raise ReceiverRefused(str(error)) from error
        return ReceiverLiveState(request.frequency_mhz, "", signal, None, profile.key, _OWRX_UNIT)


def _slice_band(connection: object) -> ReceiverBand | None:
    """The spectrum slice an OpenWebRX connection reported, as a dial band."""
    center = getattr(connection, "center_hz", None)
    span = getattr(connection, "span_hz", None)
    if not isinstance(center, int) or not isinstance(span, int) or span <= 0:
        return None
    low = Decimal(center - span // 2) / 1_000_000
    high = Decimal(center + span // 2) / 1_000_000
    return ReceiverBand(max(low, Decimal("0.001")), high, OPENWEBRX_MODES)


class WebSdrAdapter:
    """WebSDR (websdr.org): audio is a private protocol Radio does not speak.

    The WebSDR software's audio and tuning protocol is not published, and
    guessing at it would mean sending a stranger's server traffic nobody has
    checked.  So this adapter does the one honest thing: it says so, in a plain
    sentence with the next step, and opens nothing.  Presets and the receiver
    website still work.  (unverified: whether a public description exists that
    was not found on 2026-12-21; if one does, this is the one place to build it.)
    """

    receiver_type = ReceiverType.WEBSDR
    tag = "WebSDR"
    khz_dial = True
    modes: tuple[str, ...] = ()
    default_mode = "am"
    per_listener = True
    playable = False
    unplayable_reason = (
        "WebSDR receivers play only on their own website, because their audio "
        "protocol is not public. Open the receiver website to listen."
    )

    def prepare(self, receiver: RemoteReceiver) -> PreparedReceiver:
        raise ReceiverRefused(self.unplayable_reason)

    def tune(
        self, receiver: RemoteReceiver, prepared: PreparedReceiver, request: TuneRequest
    ) -> ReceiverLiveState:
        raise ReceiverRefused("WebSDR receivers cannot be tuned from Radio.")

    def read_state(
        self, receiver: RemoteReceiver, prepared: PreparedReceiver
    ) -> ReceiverLiveState | None:
        return None

    def probe(
        self, receiver: RemoteReceiver, request: TuneRequest, stop: threading.Event
    ) -> ReceiverLiveState:
        raise ReceiverRefused("WebSDR receivers cannot be listened to from Radio.")


_ADAPTERS: tuple[ReceiverAdapter, ...] = (
    FmDxAdapter(),
    KiwiAdapter(),
    OpenWebRxAdapter(),
    WebSdrAdapter(),
)


def adapter_for(receiver_type: ReceiverType) -> ReceiverAdapter | None:
    """The adapter that can play *receiver_type* inside Radio, or None."""
    for adapter in _ADAPTERS:
        if adapter.receiver_type is receiver_type:
            return adapter
    return None
