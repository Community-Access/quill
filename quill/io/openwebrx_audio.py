"""OpenWebRX audio, tuned and handed to Radio's ordinary player (#5028 phase 3).

An OpenWebRX receiver publishes no audio URL.  Its audio is a WebSocket of its
own at ``<address>/ws/``: the client says hello with a text line, sends JSON
control messages, and receives JSON status messages and binary frames whose
first byte is the frame type (``0x01`` spectrum, ``0x02`` audio, ``0x04`` HD
audio).  :class:`OwrxConnection` speaks that for one session on a reader
thread.  Radio holds it in :class:`~quill.io.kiwisdr_audio.KiwiStream`, which is
protocol-neutral despite its name (it only needs ``tune``, ``chunks``, ``close``
and ``signal_dbm`` on the connection), so the one-slot, reconnect-opens-a-new-
connection and release-on-Stop behaviour is identical for both receivers.

Protocol facts come from the public ``jketterl/openwebrx`` source
(``htdocs/openwebrx.js`` and ``owrx/connection.py``, read 2026-12-21):

* verified in that source: the ``SERVER DE CLIENT client=... type=receiver``
  hello and ``CLIENT DE SERVER`` reply; the ``connectionproperties`` message;
  ``dspcontrol`` with ``action: start`` and ``params``; the ``config`` message
  keys ``center_freq``, ``samp_rate``, ``audio_compression``; the ``smeter``
  message (a linear power the web client shows as ``10 * log10``); the
  ``backoff`` (too many clients) and ``sdr_error`` messages; frame type bytes.
* **unverified** (not stated in what was read, and never run against a real
  server from this code): the ``dspcontrol`` parameter names ``mod``,
  ``offset_freq``, ``low_cut``, ``high_cut`` and ``squelch_level`` (taken from
  memory of the web client's demodulator panel); that ``0x02`` audio is
  little-endian 16-bit PCM at the ``output_rate`` the client asked for when the
  server's ``audio_compression`` is ``none``; and that the S-meter is in dB
  relative to the receiver's own full scale, not dBm.  A server that sends
  ADPCM audio uses the synchronized IMA stream framing documented in the public
  OpenWebRX AudioEngine.js client (read 2026-12-22); no real receiver tested.

A receiver covers only the slice of spectrum its current *profile* streams
(``center_freq`` plus or minus half of ``samp_rate``).  Radio never switches a
profile -- that changes the receiver for every other listener -- so a tune
outside the slice is refused with a sentence that says what the slice is.

Rules this keeps (the same as FM-DX and KiwiSDR): nothing is opened until the
listener has consented; nothing is sent but the protocol's own messages (no
account, cookie, file or identity); the receiver is untrusted (frame sizes are
bounded, unknown messages ignored); a refusal is a plain sentence.
"""

from __future__ import annotations

import contextlib
import json
import math
import queue
import struct
import threading
import time
from collections.abc import Iterator
from decimal import Decimal
from typing import Any

from quill.core.radio.receivers import OPENWEBRX_PROFILE_GUIDANCE
from quill.io import kiwisdr_audio as _kiwi
from quill.io.fmdx_audio import ReceiverAudioError

__all__ = [
    "AUDIO_RATE",
    "OPENWEBRX_MODES",
    "OpenWebRxAudioError",
    "OwrxConnection",
    "owrx_connector",
    "owrx_mode_name",
]

#: The mono audio rate Radio asks for (``output_rate``).  unverified: honoured as asked.
AUDIO_RATE = 12000
_MAX_FRAME = 256 * 1024
_MAX_TEXT = 64 * 1024
_CONNECT_TIMEOUT = 15.0
_SETUP_TIMEOUT = 20.0
_QUEUE_FRAMES = 200

#: Mode keys (the hf_dial profile keys, upper case) Radio offers on OpenWebRX,
#: and the name OpenWebRX uses for each on the wire.
_WIRE_MODE = {"am": "am", "usb": "usb", "lsb": "lsb", "cw": "cw", "nbfm": "nfm", "nfm": "nfm"}
OPENWEBRX_MODES: tuple[str, ...] = ("AM", "USB", "LSB", "CW", "NBFM")


def owrx_mode_name(mode: str) -> str:
    """OpenWebRX's name for a Radio mode key, or ``""`` when it has none."""
    return _WIRE_MODE.get(str(mode).strip().lower(), "")


class OpenWebRxAudioError(ReceiverAudioError):
    """An OpenWebRX receiver refused, dropped or never answered; the message is the plain reason."""

    code = "QUILL-IO-RADIO-OPENWEBRX-AUDIO"


class _SynchronizedAdpcm:
    """Decode OpenWebRX IMA ADPCM with periodic SYNC + little-endian state.

    Wire reference: jketterl/openwebrx, htdocs/lib/AudioEngine.js,
    decodeWithSync. Exactly 1001 compressed bytes follow each state header.
    Keep bounded partial-header state across WebSocket frame boundaries.
    """

    def __init__(self) -> None:
        self._codec = _kiwi.ImaAdpcmDecoder()
        self._pending = bytearray()
        self._remaining = 0

    def decode(self, data: bytes) -> bytes:
        self._pending.extend(data)
        result = bytearray()
        while self._pending:
            if self._remaining:
                size = min(self._remaining, len(self._pending))
                result.extend(self._codec.decode(bytes(self._pending[:size])))
                del self._pending[:size]
                self._remaining -= size
                continue
            start = self._pending.find(b"SYNC")
            if start < 0:
                self._pending[:] = self._pending[-3:]
                break
            if start:
                del self._pending[:start]
            if len(self._pending) < 8:
                break
            index, predictor = struct.unpack_from("<hh", self._pending, 4)
            del self._pending[:8]
            if not 0 <= index <= 88:
                continue
            self._codec.index, self._codec.prev = index, predictor
            self._remaining = 1001
        return bytes(result)


class OwrxConnection:
    """One tuned OpenWebRX audio session with a reader thread."""

    def __init__(
        self,
        socket: Any,
        *,
        mode: str,
        freq_mhz: Decimal | None,
        low: int,
        high: int,
        stack: contextlib.ExitStack | None = None,
    ) -> None:
        self._socket = socket
        self._stack = stack
        self._send_lock = threading.Lock()
        self._cond = threading.Condition()
        self._audio: queue.Queue[bytes | None] = queue.Queue(maxsize=_QUEUE_FRAMES)
        self._mode, self._low, self._high = mode, low, high
        #: None until the receiver says where it is, when none was asked for.
        self.freq_mhz: Decimal | None = freq_mhz
        self.rate = AUDIO_RATE
        self.frames = 0
        self.readings = 0
        self.signal_dbm: Decimal | None = None
        self.problem = ""
        self.closed = threading.Event()
        self.center_hz: int | None = None
        self.span_hz: int | None = None
        self._started = False
        self._compression = "none"
        self._adpcm = _SynchronizedAdpcm()
        self._thread: threading.Thread | None = None

    # -- opening ----------------------------------------------------------

    @classmethod
    def open(
        cls,
        address: str,
        *,
        mode: str,
        freq_mhz: Decimal | None,
        low_hz: int,
        high_hz: int,
        timeout: float = _SETUP_TIMEOUT,
    ) -> OwrxConnection:
        """Connect, say hello, tune and wait for the first audio.

        Raises :class:`OpenWebRxAudioError` with the plain reason when the
        receiver is full, has no SDR, streams something Radio cannot play, or
        says nothing within *timeout*.
        """
        if _kiwi.websocket_connect is None:
            raise OpenWebRxAudioError("The WebSocket audio transport is unavailable.")
        if not owrx_mode_name(mode):
            raise OpenWebRxAudioError(f"{mode} is not a mode this receiver offers.")
        try:
            base, origin = _kiwi._ws_base(address)
        except _kiwi.KiwiAudioError as error:
            raise OpenWebRxAudioError(str(error)) from error
        stack = contextlib.ExitStack()
        try:
            socket = stack.enter_context(
                _kiwi.websocket_connect(
                    f"{base}/ws/",
                    additional_headers={"Origin": origin},
                    open_timeout=_CONNECT_TIMEOUT,
                    max_size=_MAX_FRAME,
                )
            )
        except (OSError, TimeoutError) as error:
            raise OpenWebRxAudioError("The receiver could not be reached.") from error
        except Exception as error:  # noqa: BLE001 - a rejected handshake is a refusal
            raise OpenWebRxAudioError("The receiver refused the connection.") from error
        connection = cls(
            socket, mode=mode, freq_mhz=freq_mhz, low=low_hz, high=high_hz, stack=stack
        )
        try:
            connection._handshake(timeout)
        except BaseException:
            connection.close()
            raise
        connection._thread = threading.Thread(
            target=connection._run, name="openwebrx-audio", daemon=True
        )
        connection._thread.start()
        return connection

    def _send(self, payload: str) -> None:
        with self._send_lock:
            self._socket.send(payload)

    def _send_json(self, message: dict[str, Any]) -> None:
        self._send(json.dumps(message, separators=(",", ":")))

    def _handshake(self, timeout: float) -> None:
        self._send("SERVER DE CLIENT client=quill-radio type=receiver")
        self._send_json({
            "type": "connectionproperties",
            "params": {"output_rate": AUDIO_RATE},
        })
        deadline = time.monotonic() + timeout
        while self.frames == 0:
            if time.monotonic() > deadline:
                raise OpenWebRxAudioError("The receiver did not start sending audio in time.")
            self._pump(1.0)
            if self.problem:
                raise OpenWebRxAudioError(self.problem)
            if self.closed.is_set():
                raise OpenWebRxAudioError("The receiver closed the connection.")

    def _pump(self, wait: float) -> None:
        try:
            frame = self._socket.recv(timeout=wait)
        except TimeoutError:
            return
        except Exception as error:  # noqa: BLE001 - a closed socket is the normal end
            self.closed.set()
            if not type(error).__name__.startswith("ConnectionClosed") and not self.problem:
                self.problem = "The receiver connection dropped."
            return
        if isinstance(frame, str):
            self._handle_text(frame)
        elif isinstance(frame, (bytes, bytearray)):
            self._handle_binary(bytes(frame))

    # -- frames -----------------------------------------------------------

    def _handle_text(self, text: str) -> None:
        if len(text) > _MAX_TEXT or not text.startswith("{"):
            return  # the "CLIENT DE SERVER" reply and anything unknown
        try:
            message = json.loads(text)
        except ValueError:
            return
        if not isinstance(message, dict):
            return
        kind = message.get("type")
        value = message.get("value")
        if kind == "config" and isinstance(value, dict):
            self._on_config(value)
        elif kind == "smeter":
            self._on_smeter(value)
        elif kind == "backoff":
            self.problem = (
                "This receiver is full or busy right now. Try another receiver, or try again later."
            )
        elif kind == "sdr_error":
            self.problem = (
                "This receiver has no radio available at the moment. Try another receiver."
            )

    def _on_config(self, config: dict[str, Any]) -> None:
        compression = str(config.get("audio_compression") or "none").lower()
        if compression not in {"none", "adpcm"}:
            self.problem = (
                "This receiver sends compressed audio that Radio cannot play yet. "
                "Open its website to listen."
            )
            return
        if compression != self._compression:
            self._compression = compression
            self._adpcm = _SynchronizedAdpcm()
        try:
            center = int(float(config["center_freq"]))
            span = int(float(config["samp_rate"]))
        except (KeyError, TypeError, ValueError, OverflowError):
            return
        if span <= 0 or center < 0:
            return
        with self._cond:
            self.center_hz, self.span_hz = center, span
        if self._started:
            return
        if self.freq_mhz is None:
            # No frequency asked for: begin where the receiver itself begins.
            try:
                start = int(float(config.get("start_freq", center)))
            except (TypeError, ValueError, OverflowError):
                start = center
            self.freq_mhz = Decimal(start) / 1_000_000
        refusal = self._coverage_refusal(self.freq_mhz)
        if refusal:
            self.problem = refusal
            return
        self._started = True
        self._send_dsp(self._mode, self.freq_mhz, self._low, self._high)
        self._send_json({"type": "dspcontrol", "action": "start"})

    def _on_smeter(self, value: object) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return
        if not math.isfinite(value) or value <= 0:
            return
        level = Decimal(str(round(10 * math.log10(value), 1)))
        with self._cond:
            self.signal_dbm = level
            self.readings += 1
            self._cond.notify_all()

    def _handle_binary(self, frame: bytes) -> None:
        if len(frame) < 2 or len(frame) > _MAX_FRAME or frame[0] != 0x02:
            return  # spectrum, secondary and HD audio are not for a listener here
        body = frame[1:]
        if self._compression == "adpcm":
            pcm = self._adpcm.decode(body)
        else:
            pcm = body[: len(body) - (len(body) % 2)]
        if not pcm:
            return
        with self._cond:
            self.frames += 1
            self._cond.notify_all()
        try:
            self._audio.put_nowait(pcm)
        except queue.Full:
            try:
                self._audio.get_nowait()
                self._audio.put_nowait(pcm)
            except (queue.Empty, queue.Full):
                pass

    # -- control ----------------------------------------------------------

    def coverage_text(self) -> str:
        if self.center_hz is None or self.span_hz is None:
            return ""
        low = Decimal(self.center_hz - self.span_hz // 2) / 1_000_000
        high = Decimal(self.center_hz + self.span_hz // 2) / 1_000_000
        return f"{low.normalize():f} to {high.normalize():f} megahertz"

    def _coverage_refusal(self, freq_mhz: Decimal) -> str:
        if self.center_hz is None or self.span_hz is None:
            return ""
        offset = int(freq_mhz * 1_000_000) - self.center_hz
        if abs(offset) > self.span_hz // 2:
            return (
                f"That frequency is outside what this receiver is streaming now, "
                f"{self.coverage_text()}. {OPENWEBRX_PROFILE_GUIDANCE}"
            )
        return ""

    def _send_dsp(self, mode: str, freq_mhz: Decimal, low: int, high: int) -> None:
        offset = int(freq_mhz * 1_000_000) - (self.center_hz or 0)
        self._send_json({
            "type": "dspcontrol",
            "params": {
                "mod": owrx_mode_name(mode),
                "offset_freq": offset,
                "low_cut": low,
                "high_cut": high,
                "squelch_level": -150,
            },
        })

    def tune(
        self, mode: str, freq_khz: Decimal, low_hz: int, high_hz: int, *, timeout: float = 4.0
    ) -> Decimal | None:
        """Move the demodulator and wait for fresh S-meter readings; the level in dB.

        There is no explicit acknowledgement (unverified), so new ``smeter``
        messages arriving after the command are the evidence.
        """
        freq_mhz = freq_khz / 1000  # KiwiStream hands every connection kHz
        if self.closed.is_set():
            raise OpenWebRxAudioError(self.problem or "The receiver connection has ended.")
        if not owrx_mode_name(mode):
            raise OpenWebRxAudioError(f"{mode} is not a mode this receiver offers.")
        refusal = self._coverage_refusal(freq_mhz)
        if refusal:
            raise OpenWebRxAudioError(refusal)
        with self._cond:
            before = self.readings
        self._send_dsp(mode, freq_mhz, low_hz, high_hz)
        self._mode, self.freq_mhz, self._low, self._high = mode, freq_mhz, low_hz, high_hz
        with self._cond:
            moved = self._cond.wait_for(
                lambda: self.readings >= before + 2 or self.closed.is_set(), timeout
            )
        if self.closed.is_set():
            raise OpenWebRxAudioError(self.problem or "The receiver connection has ended.")
        if not moved:
            raise OpenWebRxAudioError("The receiver did not confirm the tune.")
        return self.signal_dbm

    # -- running ----------------------------------------------------------

    def _run(self) -> None:
        while not self.closed.is_set():
            self._pump(1.0)
            if self.problem:
                self.closed.set()
        with self._cond:
            self._cond.notify_all()
        try:
            self._audio.put_nowait(None)
        except queue.Full:
            pass

    def chunks(self, stop: threading.Event) -> Iterator[bytes]:
        """The WAV header, then PCM, until stopped or the receiver ends."""
        yield _kiwi.wav_header(self.rate)
        while not stop.is_set():
            try:
                item = self._audio.get(timeout=0.5)
            except queue.Empty:
                if self.closed.is_set():
                    break
                continue
            if item is None:
                break
            yield item
        if self.problem and not stop.is_set():
            raise OpenWebRxAudioError(self.problem)

    def close(self) -> None:
        self.closed.set()
        try:
            if self._stack is not None:
                self._stack.close()
            else:
                self._socket.close()
        except Exception:  # noqa: BLE001 - already gone
            pass
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2.0)


def owrx_connector(
    address: str, *, mode: str, freq_khz: Decimal, low_hz: int, high_hz: int
) -> OwrxConnection:
    """The :class:`KiwiStream` connector for OpenWebRX (it speaks kHz, this speaks MHz)."""
    # Zero means "where the receiver itself begins" (its slice is not known yet).
    return OwrxConnection.open(
        address,
        mode=mode,
        freq_mhz=freq_khz / 1000 if freq_khz else None,
        low_hz=low_hz,
        high_hz=high_hz,
    )
