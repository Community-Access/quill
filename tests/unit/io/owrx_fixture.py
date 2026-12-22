"""A fake OpenWebRX on loopback, for tests that must never reach a real one.

Speaks the part of the public OpenWebRX protocol that ``quill.io.openwebrx_audio``
uses: a WebSocket at ``/ws/``; the client's hello line, ``connectionproperties``
and ``dspcontrol`` JSON; the server's ``CLIENT DE SERVER`` reply, ``config`` and
``smeter`` JSON, ``backoff``/``sdr_error`` refusals, and binary frames whose
first byte is the type (``0x02`` audio).

This is *our reading* of the protocol serving *our* client: it proves the client
does what it was written to do, not that a real OpenWebRX agrees.
"""

from __future__ import annotations

import json
import math
import struct
import threading
import time
from typing import Any

from websockets.sync.server import serve

_SAMPLES = 256


class FakeOpenWebRx:
    def __init__(
        self,
        *,
        refuse: str = "",
        compression: str = "none",
        center_hz: int = 7_150_000,
        span_hz: int = 2_400_000,
        signal_db: float = -50.0,
    ) -> None:
        self.refuse = refuse  # "", "full", "nosdr"
        self.compression = compression
        self.center_hz = center_hz
        self.span_hz = span_hz
        self.signal_db = signal_db
        self.messages: list[Any] = []
        self.paths: list[str] = []
        self.connections = 0
        self.open_sockets = 0
        self.params: dict[str, Any] = {}
        self._server: Any = None
        self._lock = threading.Lock()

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
        hello = str(connection.recv(timeout=5))
        self.messages.append(hello)
        if not hello.startswith("SERVER DE CLIENT"):
            return
        connection.send("CLIENT DE SERVER server=openwebrx version=fake")
        if self.refuse == "full":
            connection.send(json.dumps({"type": "backoff", "reason": "Too many clients"}))
            return
        if self.refuse == "nosdr":
            connection.send(json.dumps({"type": "sdr_error", "value": "No SDR Devices available"}))
            return
        connection.send(
            json.dumps({
                "type": "config",
                "value": {
                    "center_freq": self.center_hz,
                    "samp_rate": self.span_hz,
                    "audio_compression": self.compression,
                    "start_freq": self.center_hz + 50_000,
                    "start_mod": "am",
                },
            })
        )
        started = False
        seq = 0
        while True:
            try:
                message = connection.recv(timeout=0.01)
            except TimeoutError:
                message = None
            if message is not None:
                data = json.loads(message)
                self.messages.append(data)
                if data.get("params", {}).get("mod"):
                    self.params = dict(data["params"])
                if data.get("action") == "start":
                    started = True
            if started:
                samples = [
                    int(6000 * math.sin((seq * _SAMPLES + n) * 0.07)) for n in range(_SAMPLES)
                ]
                if self.compression == "adpcm":
                    # One synchronized block with nonzero initial predictor.
                    pcm = b"SYNC" + struct.pack("<hh", 0, 100) + b"\0" * 1001
                else:
                    pcm = struct.pack(f"<{_SAMPLES}h", *samples)
                connection.send(b"\x02" + pcm)
                connection.send(b"\x01" + b"\x00" * 8)  # a spectrum frame: ignored by listeners
                connection.send(
                    json.dumps({"type": "smeter", "value": 10 ** (self.signal_db / 10)})
                )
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
