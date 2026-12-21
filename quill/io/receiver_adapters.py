"""The receiver protocols Radio can listen to: FM-DX and KiwiSDR (#5028).

Each adapter implements :class:`~quill.core.radio.receiver_adapter.ReceiverAdapter`
for one protocol, so the listening session (``quill.ui.radio.receiver_listening``)
knows nothing about either.  :func:`adapter_for` is the one place a receiver
type is mapped to a transport; a type with no adapter (OpenWebRX, WebSDR)
is simply not playable inside Radio yet.

Nothing here connects at import or construction.  ``prepare`` is called by the
session only after the listener has consented, and off the UI thread.
"""

from __future__ import annotations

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

__all__ = ["FmDxAdapter", "KiwiAdapter", "adapter_for"]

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


class KiwiAdapter:
    """KiwiSDR: one guest WebSocket carries the audio and the tune commands."""

    receiver_type = ReceiverType.KIWI_SDR
    tag = "KiwiSDR"
    khz_dial = True
    modes = tuple(profile.key.upper() for profile in HF_MODES)
    default_mode = "am"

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


_ADAPTERS: tuple[ReceiverAdapter, ...] = (FmDxAdapter(), KiwiAdapter())


def adapter_for(receiver_type: ReceiverType) -> ReceiverAdapter | None:
    """The adapter that can play *receiver_type* inside Radio, or None."""
    for adapter in _ADAPTERS:
        if adapter.receiver_type is receiver_type:
            return adapter
    return None
