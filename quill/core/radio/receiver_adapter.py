"""What a receiver protocol must offer Radio, so Radio need not know the protocol.

Phase 2 of #5028.  Phase 1 wrote the session around one protocol (FM-DX); a
KiwiSDR speaks a different one entirely.  The session now talks to a
:class:`ReceiverAdapter` and the adapters live beside their transports in
``quill.io``.  An adapter has three jobs:

* **probe and open** (:meth:`ReceiverAdapter.prepare`): find out what the
  receiver allows, open its audio, and say *why* in a plain sentence when it
  will not -- "all slots are busy", "you are number three in the queue" -- by
  raising :class:`ReceiverRefused`, never a traceback;
* **tune** (:meth:`ReceiverAdapter.tune`): move the receiver and report the
  settled state;
* **describe itself**: the modes it offers and whether its dial reads in kHz.

wx-free; this module makes no network calls.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Protocol

from quill.core.error_codes import CodedError
from quill.core.radio.receivers import (
    ReceiverAccess,
    ReceiverBand,
    ReceiverLiveState,
    ReceiverType,
    RemoteReceiver,
)

__all__ = [
    "PreparedReceiver",
    "ReceiverAdapter",
    "ReceiverRefused",
    "TuneRequest",
]


class ReceiverRefused(CodedError):
    """The receiver would not play or tune; the message is the plain reason."""

    code = "QUILL-CORE-RADIO-RECEIVER-REFUSED"

    def __str__(self) -> str:
        return Exception.__str__(self)  # spoken as written; see ReceiverAudioError


@dataclass(frozen=True, slots=True)
class TuneRequest:
    frequency_mhz: Decimal
    mode: str = ""
    low_hz: int | None = None
    high_hz: int | None = None


@dataclass(frozen=True, slots=True)
class PreparedReceiver:
    """The result of :meth:`ReceiverAdapter.prepare`, made off the UI thread."""

    access: ReceiverAccess
    state: ReceiverLiveState | None
    band: ReceiverBand | None
    url: str
    relay: Any
    #: The adapter's own live handle (a Kiwi stream), passed back to tune.
    handle: Any = None
    mode: str = ""
    #: Closes what the adapter opened beyond the relay (a connection nobody has read yet).
    close: Callable[[], None] | None = None

    def release(self) -> None:
        """Stop the relay and close the adapter's connection; safe to call twice."""
        relay = self.relay
        if relay is not None:
            relay.stop()
        if self.close is not None:
            self.close()


class ReceiverAdapter(Protocol):
    receiver_type: ReceiverType
    #: Tag the station carries in the player ("FM-DX", "KiwiSDR").
    tag: str
    #: True when the dial is read and typed in kHz (shortwave), MHz otherwise.
    khz_dial: bool
    #: Receive modes offered, as the dialog shows them; empty when there is one.
    modes: tuple[str, ...]
    default_mode: str
    #: True when each listener has a receiver of their own (a Kiwi, an OpenWebRX
    #: slice), so tuning, scanning and probing disturb nobody else.  FM-DX tunes
    #: one shared tuner for every listener, so it is False: Radio never scans it
    #: and never probes it.
    per_listener: bool
    #: False when Radio cannot play this protocol at all (WebSDR): the listener is
    #: told so *before* being asked to consent to a connection that will not happen.
    playable: bool

    def prepare(self, receiver: RemoteReceiver) -> PreparedReceiver: ...

    def tune(
        self, receiver: RemoteReceiver, prepared: PreparedReceiver, request: TuneRequest
    ) -> ReceiverLiveState: ...

    def read_state(
        self, receiver: RemoteReceiver, prepared: PreparedReceiver
    ) -> ReceiverLiveState | None:
        """Where the open session is, read without sending a tune; None if not known yet."""
        ...

    def probe(
        self, receiver: RemoteReceiver, request: TuneRequest, stop: threading.Event
    ) -> ReceiverLiveState:
        """One short, separate session at *request*: connect, settle, read the signal, close.

        Raises :class:`ReceiverRefused` with the plain reason (including "this
        protocol cannot be probed").  Only called for receivers the listener
        already consented to, one at a time, by the scan and find-elsewhere
        features.
        """
        ...
