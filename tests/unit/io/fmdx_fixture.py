"""A fake FM-DX webserver on loopback, for tests that must never reach a real one.

One port serves what a real webserver does: the player page, ``/api`` status,
``/static_data``, a finite ``/audio`` MP3-like body (or a WebSocket ``/audio``
when ``http_audio`` is off), and the ``/text`` control socket that accepts
``T<kHz>`` tune commands.
"""

from __future__ import annotations

import json
import threading
from http import HTTPStatus
from typing import Any

from websockets.sync.server import serve


class FakeFmDx:
    def __init__(self, *, http_audio: bool = True, tuning_allowed: bool = True) -> None:
        self.freq = "98.5"
        self.ps = "KTEST"
        self.sig = "45"
        self.http_audio = http_audio
        self.tuning_allowed = tuning_allowed
        self.static: dict[str, Any] = {
            "tuningLimit": True,
            "tuningLowerLimit": "87.5",
            "tuningUpperLimit": "108",
        }
        self.audio = [b"ID3\x04" + b"a" * 600, b"b" * 700, b"c" * 800]
        self.commands: list[str] = []
        self.audio_opens = 0
        self.audio_sockets_open = 0
        self.requests: list[str] = []
        self._server: Any = None

    # -- HTTP --------------------------------------------------------------
    def _process(self, connection: Any, request: Any) -> Any:
        path = request.path.split("?", 1)[0]
        self.requests.append(path)
        if path in ("/text", "/audio") and "Upgrade" in request.headers:
            return None  # a WebSocket handshake
        if path == "/":
            tag = '<input id="commandinput">' if self.tuning_allowed else "<div>tuner-status</div>"
            return self._respond(connection, tag.encode(), "text/html")
        if path == "/api":
            body = json.dumps({"freq": self.freq, "ps": self.ps, "sig": self.sig})
            return self._respond(connection, body.encode(), "application/json")
        if path == "/static_data":
            return self._respond(connection, json.dumps(self.static).encode(), "application/json")
        if path == "/audio" and self.http_audio:
            self.audio_opens += 1
            return self._respond(connection, b"".join(self.audio), "audio/mpeg")
        return connection.respond(HTTPStatus.NOT_FOUND, "not found\n")

    @staticmethod
    def _respond(connection: Any, body: bytes, kind: str) -> Any:
        response = connection.respond(HTTPStatus.OK, "")
        response.body = body
        for name in ("Content-Type", "Content-Length"):
            del response.headers[name]  # websockets' Headers appends rather than replaces
        response.headers["Content-Type"] = kind
        response.headers["Content-Length"] = str(len(body))
        return response

    # -- WebSocket ---------------------------------------------------------
    def _handle(self, connection: Any) -> None:
        path = connection.request.path
        if path == "/text":
            for message in connection:
                self.commands.append(str(message))
                if str(message).startswith("T"):
                    khz = int(str(message)[1:])
                    self.freq = f"{khz / 1000:.1f}"
            return
        if path == "/audio":
            self.audio_opens += 1
            self.audio_sockets_open += 1
            try:
                connection.send(json.dumps({"type": "hello"}))  # a text frame: must be dropped
                for chunk in self.audio:
                    connection.send(chunk)
            finally:
                self.audio_sockets_open -= 1

    def start(self) -> str:
        self._server = serve(self._handle, "127.0.0.1", 0, process_request=self._process)
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return f"http://127.0.0.1:{self._server.socket.getsockname()[1]}"

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
