"""A fake KiwiSDR on loopback, for tests that must never reach a real one.

Speaks enough of the public ``kiwiclient`` protocol for the client in
``quill.io.kiwisdr_audio``: a WebSocket at ``/<timestamp>/SND``; the client's
``SET auth``, ``SET AR OK``, ``SET mod ... freq=`` and ``SET keepalive`` text
commands; ``MSG`` status frames; and ``SND`` audio frames (big-endian PCM, or
IMA ADPCM when ``adpcm`` is on).  The refusals a busy or protected receiver
sends (``too_busy``, ``badp``, ``down``) are one switch each.

This is *our reading* of the protocol serving *our* client: it proves the
client does what it was written to do, not that a real Kiwi agrees.
"""

from __future__ import annotations

import math
import struct
import threading
import time
from typing import Any

from websockets.sync.server import serve

from quill.io.kiwisdr_audio import _INDEX_ADJUST, _STEP_TABLE

_SAMPLES_PER_FRAME = 256


def adpcm_encode(samples: list[int]) -> bytes:
    """Standard IMA ADPCM encoder (low nibble first) with a fresh state."""
    index = 0
    prev = 0
    nibbles: list[int] = []
    for sample in samples:
        step = _STEP_TABLE[index]
        diff = sample - prev
        code = 0
        if diff < 0:
            code = 8
            diff = -diff
        vpdiff = step >> 3
        if diff >= step:
            code |= 4
            diff -= step
            vpdiff += step
        if diff >= step >> 1:
            code |= 2
            diff -= step >> 1
            vpdiff += step >> 1
        if diff >= step >> 2:
            code |= 1
            vpdiff += step >> 2
        prev += -vpdiff if code & 8 else vpdiff
        prev = max(-32768, min(32767, prev))
        index = max(0, min(88, index + _INDEX_ADJUST[code & 7]))
        nibbles.append(code)
    if len(nibbles) % 2:
        nibbles.append(0)
    return bytes(nibbles[i] | (nibbles[i + 1] << 4) for i in range(0, len(nibbles), 2))


class FakeKiwi:
    def __init__(
        self,
        *,
        refuse: str = "",
        adpcm: bool = False,
        silent: bool = False,
        signal_dbm: float = -73.0,
        live_order: bool = False,
        drop_after: int = 0,
        stall_after: int = 0,
    ) -> None:
        self.refuse = refuse  # "", "busy", "password", "down"
        # The order a real Kiwi (v1.902) sent on 2026-12-22: sample_rate first,
        # then ``badp=0`` (login accepted), then audio_rate.
        self.live_order = live_order
        self.drop_after = drop_after  # tear the TCP connection down after N frames
        self.stall_after = stall_after  # stop sending audio after N frames, stay open
        self.adpcm = adpcm
        self.silent = silent
        self.signal_dbm = signal_dbm
        self.commands: list[str] = []
        self.paths: list[str] = []
        self.connections = 0
        self.open_sockets = 0
        self.freq_khz = 0.0
        self.mode = ""
        self.sent_samples: list[int] = []
        self._server: Any = None
        self._lock = threading.Lock()

    def _samples(self, seq: int) -> list[int]:
        return [
            int(8000 * math.sin((seq * _SAMPLES_PER_FRAME + n) * 0.07))
            for n in range(_SAMPLES_PER_FRAME)
        ]

    def _frame(self, seq: int) -> bytes:
        samples = self._samples(seq)
        raw = int(round((self.signal_dbm + 127) * 10))
        if self.adpcm:
            flags, body = 0x10, adpcm_encode(samples)
        else:
            flags, body = 0, struct.pack(f">{len(samples)}h", *samples)
        if seq == 0:
            self.sent_samples = samples
        return b"SND" + struct.pack("<BI", flags, seq) + struct.pack(">H", raw) + body

    def _handle(self, connection: Any) -> None:
        with self._lock:
            self.connections += 1
            self.open_sockets += 1
            self.paths.append(connection.request.path)
        try:
            self._serve(connection)
        except Exception:  # noqa: BLE001 - the client hanging up is the normal end
            pass
        finally:
            with self._lock:
                self.open_sockets -= 1

    def _serve(self, connection: Any) -> None:
        first = connection.recv(timeout=5)
        self.commands.append(str(first))
        if self.refuse == "busy":
            connection.send(b"MSG too_busy=4")
            return
        if self.refuse == "password":
            connection.send(b"MSG badp=1")
            return
        if self.refuse == "down":
            connection.send(b"MSG down=1")
            return
        if self.live_order:
            connection.send(b"MSG sample_rate=11998.902088")
            connection.send(b"MSG rx_chans=8 chan_no_pwd=0 max_camp=4")
            connection.send(b"MSG badp=0")
            connection.send(b"MSG version_maj=1 version_min=902")
            connection.send(b"MSG audio_init=1 audio_rate=12000")
            configured = True
        else:
            connection.send(b"MSG version_maj=1 version_min=700")
            connection.send(b"MSG audio_rate=12000")
            configured = False
        seq = 0
        while True:
            try:
                message = connection.recv(timeout=0.01)
            except TimeoutError:
                message = None
            if message is not None:
                text = str(message)
                self.commands.append(text)
                if text.startswith("SET AR OK") and not configured:
                    connection.send(b"MSG sample_rate=12000.000")
                    configured = True
                if text.startswith("SET mod="):
                    fields = dict(part.split("=", 1) for part in text[4:].split() if "=" in part)
                    self.mode = fields.get("mod", "")
                    self.freq_khz = float(fields.get("freq", "0"))
            if self.drop_after and seq >= self.drop_after:
                connection.socket.close()  # no close frame: the line just goes dead
                return
            stalled = self.stall_after and seq >= self.stall_after
            if configured and self.mode and not self.silent and not stalled:
                connection.send(self._frame(seq))
                seq += 1
                time.sleep(0.005)

    def start(self) -> str:
        self._server = serve(self._handle, "127.0.0.1", 0)
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return f"http://127.0.0.1:{self._server.socket.getsockname()[1]}"

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()

    def wait_closed(self, timeout: float = 3.0) -> bool:
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if self.open_sockets == 0:
                return True
            time.sleep(0.02)
        return self.open_sockets == 0
