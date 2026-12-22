"""KiwiSDR audio, tuned and handed to Radio's ordinary player (#5028 phase 2).

A KiwiSDR's audio is a WebSocket of its own (``/<timestamp>/SND``): the client
authenticates, announces its audio rate, tunes with ``SET`` text commands, keeps
alive with ``SET keepalive``, and receives ``SND`` frames (a header, then 16-bit
PCM or IMA-ADPCM at 12 kHz) and ``MSG`` frames (``key=value`` status, refusals).

:class:`KiwiConnection` speaks that for one session on a reader thread.
:class:`KiwiStream` owns it for Radio: it reports a refusal as a plain sentence
*before* anything plays, hands the same connection to the first player request
(one slot, not two), opens a new one if the player reconnects, and sends tune
commands down the live socket.  Audio reaches the player as a streaming WAV
through FM-DX's loopback relay (:class:`~quill.io.fmdx_audio.FmDxAudioRelay`).

Protocol facts are taken from the public ``kiwiclient`` source
(github.com/jks-prv/kiwiclient).  Login, tuning and 12 kHz PCM were confirmed
on a real KiwiSDR (v1.902) on 2026-12-22 (#5028); ``unverified`` marks the rest.

Rules this keeps (the same as FM-DX):

* Nothing is opened until the listener has consented; nothing is sent but the
  protocol's own commands: a guest login (``p=#``), the audio rate, mode,
  passband and frequency.  No account, password, cookie, file or identity.
* A receiver is untrusted: frame sizes are bounded, unknown messages are
  ignored, and a malformed frame ends nothing but itself.
"""

from __future__ import annotations

import contextlib
import importlib
import queue
import struct
import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from decimal import Decimal
from typing import Any
from urllib.parse import unquote, urlsplit

from quill.io.fmdx_audio import ReceiverAudioError

websocket_connect: Any
try:
    # Resolved by name, like fmdx_audio: the package is optional.
    websocket_connect = importlib.import_module("websockets.sync.client").connect
except (ImportError, AttributeError):  # pragma: no cover - optional transport
    websocket_connect = None

__all__ = [
    "AUDIO_RATE",
    "KiwiAudioError",
    "KiwiConnection",
    "KiwiStream",
    "ImaAdpcmDecoder",
    "SndFrame",
    "parse_msg",
    "parse_snd",
    "probe_signal",
    "refusal_sentence",
    "wav_header",
]

#: Audio sample rate every Kiwi sends mono audio at (``audio_rate`` MSG; it is
#: read from the server when stated).  unverified: some builds differ.
AUDIO_RATE = 12000
#: ``out=`` of ``SET AR OK``: the rate the client plays at.  kiwiclient sends 44100.
_PLAY_RATE = 44100
_SND_FLAG_STEREO = 0x08
_SND_FLAG_COMPRESSED = 0x10
_MAX_FRAME = 64 * 1024
_CONNECT_TIMEOUT = 15.0
_SETUP_TIMEOUT = 20.0
_KEEPALIVE_EVERY = 1.0
#: Open socket, no audio this long: the session ends so Radio's one reconnect can run.
_STALL_SECONDS = 10.0
_QUEUE_FRAMES = 200


class KiwiAudioError(ReceiverAudioError):
    """A KiwiSDR refused, dropped or never answered; the message is the plain reason."""

    code = "QUILL-IO-RADIO-KIWI-AUDIO"


# --- IMA ADPCM -------------------------------------------------------------

_STEP_TABLE = (
    7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55,
    60, 66, 73, 80, 88, 97, 107, 118, 130, 143, 157, 173, 190, 209, 230, 253, 279, 307,
    337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411,
    1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358,
    5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899, 15289, 16818, 18500,
    20350, 22385, 24623, 27086, 29794, 32767,
)  # fmt: skip
_INDEX_ADJUST = (-1, -1, -1, -1, 2, 4, 6, 8)


class ImaAdpcmDecoder:
    """Standard IMA ADPCM, low nibble first, state carried across frames.

    unverified against a real Kiwi: the nibble order and the carried state are
    from ``kiwiclient``'s decoder; the Kiwi's own encoder was not available.
    """

    def __init__(self) -> None:
        self.index = 0
        self.prev = 0

    def decode(self, data: bytes) -> bytes:
        """Little-endian 16-bit PCM for *data* (two samples per input byte)."""
        out = bytearray()
        for byte in data:
            for code in (byte & 0x0F, byte >> 4):
                step = _STEP_TABLE[self.index]
                diff = step >> 3
                if code & 4:
                    diff += step
                if code & 2:
                    diff += step >> 1
                if code & 1:
                    diff += step >> 2
                self.prev += -diff if code & 8 else diff
                self.prev = max(-32768, min(32767, self.prev))
                self.index = max(0, min(88, self.index + _INDEX_ADJUST[code & 7]))
                out += struct.pack("<h", self.prev)
        return bytes(out)


# --- frames ----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class SndFrame:
    flags: int
    sequence: int
    #: S-meter in dBm: ``0.1 * raw - 127`` (kiwiclient).
    signal_dbm: Decimal
    #: Little-endian 16-bit mono PCM, ready for a WAV body.
    pcm: bytes


def parse_snd(frame: bytes, decoder: ImaAdpcmDecoder) -> SndFrame | None:
    """Decode one ``SND`` frame, or None for anything this client does not play.

    Header after the 3-byte tag: flags (1), sequence (u32 little-endian),
    S-meter (u16 big-endian); then the audio.  Uncompressed audio is big-endian
    int16; compressed is IMA ADPCM.  Stereo (I/Q) frames are not audio for a
    listener and are dropped.
    """
    if len(frame) < 10 or frame[:3] != b"SND" or len(frame) > _MAX_FRAME:
        return None
    flags, sequence = struct.unpack_from("<BI", frame, 3)
    (raw,) = struct.unpack_from(">H", frame, 8)
    body = frame[10:]
    if flags & _SND_FLAG_STEREO:
        return None
    if flags & _SND_FLAG_COMPRESSED:
        pcm = decoder.decode(body)
    else:
        even = len(body) - (len(body) % 2)
        samples = struct.unpack(f">{even // 2}h", body[:even])
        pcm = struct.pack(f"<{len(samples)}h", *samples)
    signal = (Decimal(raw) / 10 - 127).quantize(Decimal("0.1"))
    return SndFrame(flags, sequence, signal, pcm)


def parse_msg(frame: bytes) -> dict[str, str]:
    """``MSG`` frame -> ``{key: value}``; bare words map to an empty string."""
    if frame[:3] != b"MSG" or len(frame) > _MAX_FRAME:
        return {}
    text = frame[3:].decode("utf-8", "replace").replace("\x00", " ")
    found: dict[str, str] = {}
    for word in text.split()[:64]:
        key, _, value = word.partition("=")
        if key:
            found[key] = unquote(value)[:256]
    return found


def refusal_sentence(items: dict[str, str]) -> str:
    """The plain reason for a refusing ``MSG``, or ``""`` when it is not one.

    Keys are those ``kiwiclient`` raises on (too_busy, badp, down, redirect).
    The queue wording is unverified: a Kiwi has no queue that this client has
    seen, so none is claimed.
    """
    if "too_busy" in items:
        slots = items["too_busy"]
        count = f"All {slots}" if slots.isdigit() else "All"
        return f"{count} listener slots on this receiver are busy. Try another receiver."
    # A real Kiwi sends ``badp=0`` to every guest it accepts (#5028).
    if "badp" in items and items["badp"] != "0":
        code = items["badp"]
        if code == "1":
            return (
                "This receiver needs a password, or all of its open channels are in "
                "use. Radio does not use passwords. Try another receiver."
            )
        if code == "5":
            return "This receiver allows only one connection from your address."
        return "This receiver refused the connection. Try another receiver."
    if "down" in items:
        return "This receiver is down at the moment. Try another receiver."
    if "redirect" in items:
        return "This receiver has moved to another address. Open its website to find it."
    if "inactivity_timeout" in items or "timeout" in items:
        return "This receiver ended the session because of its time limit."
    return ""


def wav_header(rate: int = AUDIO_RATE) -> bytes:
    """A streaming 16-bit mono WAV header: sizes are 0xFFFFFFFF (length unknown)."""
    return (
        b"RIFF"
        + struct.pack("<I", 0xFFFFFFFF)
        + b"WAVEfmt "
        + struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16)
        + b"data"
        + struct.pack("<I", 0xFFFFFFFF)
    )


# --- one live session ------------------------------------------------------


def _ws_base(address: str) -> tuple[str, str]:
    parts = urlsplit(address.rstrip("/"))
    if not parts.hostname:
        raise KiwiAudioError("The receiver address is not valid.")
    scheme = "wss" if parts.scheme == "https" else "ws"
    return (
        f"{scheme}://{parts.netloc}{parts.path.rstrip('/')}",
        f"{parts.scheme}://{parts.netloc}",
    )


class KiwiConnection:
    """One authenticated, tuned Kiwi audio session with a reader thread."""

    def __init__(
        self,
        socket: Any,
        *,
        mode: str,
        freq_khz: Decimal,
        low: int,
        high: int,
        stack: contextlib.ExitStack | None = None,
    ) -> None:
        self._socket = socket
        self._stack = stack
        self._send_lock = threading.Lock()
        self._cond = threading.Condition()
        self._decoder = ImaAdpcmDecoder()
        self._audio: queue.Queue[bytes | None] = queue.Queue(maxsize=_QUEUE_FRAMES)
        self._mode, self._freq_khz, self._low, self._high = mode, freq_khz, low, high
        self.rate = AUDIO_RATE
        self.frames = 0
        self.signal_dbm: Decimal | None = None
        self.problem = ""
        self.closed = threading.Event()
        self._setup_sent = False
        self._thread: threading.Thread | None = None
        self._last_keepalive = 0.0
        self._last_audio = time.monotonic()

    # -- opening ----------------------------------------------------------

    @classmethod
    def open(
        cls,
        address: str,
        *,
        mode: str,
        freq_khz: Decimal,
        low_hz: int,
        high_hz: int,
        timeout: float = _SETUP_TIMEOUT,
    ) -> KiwiConnection:
        """Connect, log in as a guest, tune and wait for the first audio.

        Raises :class:`KiwiAudioError` with the plain reason when the receiver
        refuses (busy, password, down) or says nothing within *timeout*.
        """
        if websocket_connect is None:
            raise KiwiAudioError("The WebSocket audio transport is unavailable.")
        base, origin = _ws_base(address)
        url = f"{base}/{int(time.time())}/SND"
        # websockets' connect() is a context manager in current releases and a
        # plain call in older ones; an ExitStack serves both and owns the close.
        stack = contextlib.ExitStack()
        try:
            socket = stack.enter_context(
                websocket_connect(
                    url,
                    additional_headers={"Origin": origin},
                    open_timeout=_CONNECT_TIMEOUT,
                    max_size=_MAX_FRAME,
                )
            )
        except (OSError, TimeoutError) as error:
            raise KiwiAudioError("The receiver could not be reached.") from error
        except Exception as error:  # noqa: BLE001 - a rejected handshake is a refusal
            raise KiwiAudioError("The receiver refused the connection.") from error
        connection = cls(
            socket, mode=mode, freq_khz=freq_khz, low=low_hz, high=high_hz, stack=stack
        )
        try:
            connection._handshake(timeout)
        except BaseException:
            connection.close()
            raise
        connection._thread = threading.Thread(
            target=connection._run, name="kiwi-audio", daemon=True
        )
        connection._thread.start()
        return connection

    def _send(self, text: str) -> None:
        with self._send_lock:
            self._socket.send(text)

    def _handshake(self, timeout: float) -> None:
        # "p=#" is the guest login kiwiclient uses when it has no password.
        self._send("SET auth t=kiwi p=#")
        deadline = time.monotonic() + timeout
        while self.frames == 0:
            if time.monotonic() > deadline:
                raise KiwiAudioError("The receiver did not start sending audio in time.")
            self._pump(1.0)
            if self.problem:
                raise KiwiAudioError(self.problem)
            if self.closed.is_set():
                raise KiwiAudioError("The receiver closed the connection.")

    def _pump(self, wait: float) -> None:
        """Read and handle one frame (or time out quietly)."""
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
            frame = frame.encode("utf-8", "replace")
        if not isinstance(frame, (bytes, bytearray)) or len(frame) < 3:
            return
        self._handle(bytes(frame))

    def _handle(self, frame: bytes) -> None:
        tag = frame[:3]
        if tag == b"SND":
            parsed = parse_snd(frame, self._decoder)
            if parsed is None:
                return
            with self._cond:
                self.frames += 1
                self._last_audio = time.monotonic()
                self.signal_dbm = parsed.signal_dbm
                self._cond.notify_all()
            if parsed.pcm:
                try:
                    self._audio.put_nowait(parsed.pcm)
                except queue.Full:
                    # A paused player: drop the oldest, keep the stream live.
                    try:
                        self._audio.get_nowait()
                        self._audio.put_nowait(parsed.pcm)
                    except (queue.Empty, queue.Full):
                        pass
        elif tag == b"MSG":
            items = parse_msg(frame)
            reason = refusal_sentence(items)
            if reason:
                self.problem = reason
                return
            if "audio_rate" in items or "sample_rate" in items:
                self._on_rates(items)

    def _on_rates(self, items: dict[str, str]) -> None:
        raw = items.get("audio_rate") or items.get("sample_rate") or ""
        try:
            rate = int(float(raw))
        except ValueError:
            rate = 0
        if 4000 <= rate <= 48000:
            self.rate = rate
        if "audio_rate" in items:
            self._send(f"SET AR OK in={self.rate} out={_PLAY_RATE}")
        if "sample_rate" in items and not self._setup_sent:
            self._setup_sent = True
            for command in (
                "SET squelch=0 max=0",
                "SET genattn=0",
                "SET gen=0 mix=-1",
                self._mod_command(self._mode, self._freq_khz, self._low, self._high),
                "SET agc=1 hang=0 thresh=-100 slope=6 decay=1000 manGain=50",
                # PCM rather than ADPCM: no decoder state to lose on a retune.
                # (Compressed frames are still decoded if a server sends them.)
                "SET compression=0",
                "SET keepalive",
            ):
                self._send(command)

    @staticmethod
    def _mod_command(mode: str, freq_khz: Decimal, low: int, high: int) -> str:
        return f"SET mod={mode} low_cut={low} high_cut={high} freq={freq_khz:.3f}"

    # -- running ----------------------------------------------------------

    def _run(self) -> None:
        while not self.closed.is_set():
            self._pump(_KEEPALIVE_EVERY)
            now = time.monotonic()
            if now - self._last_keepalive >= _KEEPALIVE_EVERY and not self.closed.is_set():
                self._last_keepalive = now
                try:
                    self._send("SET keepalive")
                except Exception:  # noqa: BLE001 - the next recv reports the close
                    self.closed.set()
            if not self.problem and now - self._last_audio > _STALL_SECONDS:
                self.problem = "The receiver stopped sending audio."
            if self.problem:
                self.closed.set()
        with self._cond:
            self._cond.notify_all()
        try:
            self._audio.put_nowait(None)
        except queue.Full:
            pass

    def tune(
        self, mode: str, freq_khz: Decimal, low_hz: int, high_hz: int, *, timeout: float = 4.0
    ) -> Decimal | None:
        """Send a tune and wait for the receiver's audio to move on; the S-meter in dBm.

        Confirmation is the next few audio frames arriving: a Kiwi has no
        explicit acknowledgement (unverified), so audio flowing is the evidence.
        """
        if self.closed.is_set():
            raise KiwiAudioError(self.problem or "The receiver connection has ended.")
        with self._cond:
            before = self.frames
        self._send(self._mod_command(mode, freq_khz, low_hz, high_hz))
        self._mode, self._freq_khz, self._low, self._high = mode, freq_khz, low_hz, high_hz
        with self._cond:
            moved = self._cond.wait_for(
                lambda: self.frames >= before + 3 or self.closed.is_set(), timeout
            )
        if self.closed.is_set():
            raise KiwiAudioError(self.problem or "The receiver connection has ended.")
        if not moved:
            raise KiwiAudioError("The receiver did not confirm the tune.")
        return self.signal_dbm

    def chunks(self, stop: threading.Event) -> Iterator[bytes]:
        """The WAV header, then PCM, until stopped or the receiver ends."""
        yield wav_header(self.rate)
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
            raise KiwiAudioError(self.problem)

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


# --- what Radio holds ------------------------------------------------------


class KiwiStream:
    """Owns the Kiwi connection for one listening session.

    The first :meth:`opener` call is the player's first request and takes the
    connection :meth:`connect` already opened, so the operator's slot is used
    once.  Each later call (Radio's bounded reconnect) opens a fresh
    connection at the current tuning.  A connection is closed the moment its
    stream ends, which is when Stop releases the slot.
    """

    def __init__(
        self,
        address: str,
        *,
        connector: Callable[..., Any] = KiwiConnection.open,
    ) -> None:
        self._address = address
        self._connector = connector
        self._lock = threading.Lock()
        self._spare: Any = None
        self._live: Any = None
        self._tuning: tuple[str, Decimal, int, int] | None = None
        self._closed = False

    def connect(self, mode: str, freq_khz: Decimal, low_hz: int, high_hz: int) -> Any:
        connection = self._connector(
            self._address, mode=mode, freq_khz=freq_khz, low_hz=low_hz, high_hz=high_hz
        )
        with self._lock:
            self._tuning = (mode, freq_khz, low_hz, high_hz)
            if self._closed:
                connection.close()
                raise KiwiAudioError("The listening session ended.")
            self._spare = self._live = connection
        return connection

    def opener(self, stop: threading.Event) -> Iterator[bytes]:
        with self._lock:
            connection, self._spare = self._spare, None
            tuning = self._tuning
        if connection is None:
            if tuning is None or self._closed:
                raise KiwiAudioError("The listening session ended.")
            mode, freq_khz, low_hz, high_hz = tuning
            connection = self._connector(
                self._address, mode=mode, freq_khz=freq_khz, low_hz=low_hz, high_hz=high_hz
            )
            with self._lock:
                self._live = connection
        try:
            yield from connection.chunks(stop)
        finally:
            connection.close()
            with self._lock:
                if self._live is connection:
                    self._live = None

    def tune(self, mode: str, freq_khz: Decimal, low_hz: int, high_hz: int) -> Decimal | None:
        """Retune the live connection; the S-meter in dBm once the audio has moved."""
        with self._lock:
            connection = self._live
            self._tuning = (mode, freq_khz, low_hz, high_hz)
        if connection is None:
            raise KiwiAudioError("The receiver is not connected.")
        return connection.tune(mode, freq_khz, low_hz, high_hz)  # type: ignore[no-any-return]

    def close(self) -> None:
        with self._lock:
            self._closed = True
            spare, self._spare = self._spare, None
            live, self._live = self._live, None
        for connection in (spare, live):
            if connection is not None:
                connection.close()

    @property
    def signal_dbm(self) -> Decimal | None:
        """The live connection's latest S-meter reading, read without sending anything."""
        with self._lock:
            connection = self._live
        return connection.signal_dbm if connection is not None else None  # type: ignore[no-any-return]


def probe_signal(
    connector: Callable[..., Any],
    address: str,
    *,
    mode: str,
    freq_khz: Decimal,
    low_hz: int,
    high_hz: int,
    dwell: float,
    stop: threading.Event,
) -> Decimal | None:
    """Open one short session at a frequency, let the AGC settle, read the S-meter, close.

    This is what "find this station elsewhere" does to one receiver: one
    connection, held for *dwell* seconds, never kept, never retried.  *stop*
    ends the wait early (the caller cancelled).  The connection is closed on
    every path, including an error, so the operator's slot is released.
    """
    connection = connector(address, mode=mode, freq_khz=freq_khz, low_hz=low_hz, high_hz=high_hz)
    try:
        stop.wait(dwell)
        return connection.signal_dbm  # type: ignore[no-any-return]
    finally:
        connection.close()
