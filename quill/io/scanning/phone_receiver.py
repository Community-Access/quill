"""Receive pages from a phone over Wi-Fi (qs.md Part 7.2, Route B).

While the Receive from Phone window is open -- and only then -- Scan listens on
this computer's own address on the local network. The phone opens
``http://<address>:<port>/<code>`` in its browser: one plain, accessible page
with a "Take photo or choose files" button and a Send button. No app, no
account, no cloud.

Guarded on every side:

- **the code**: six random digits in the address, checked on every request
  with a constant-time comparison; twenty wrong guesses and the receiver closes;
- **limits**: 20 files a send, 30 MB a file, 120 MB a send, and only pictures
  Scan reads and PDFs, recognised by their first bytes rather than their names;
  decoding limits are the import's own (``inbox.expand``);
- **time**: closed after ten minutes with nothing sent, and slow senders time out;
- **scope**: the local network only (the address is this computer's own LAN
  address, never a public one), plain HTTP because a browser file upload needs
  no secure context, and only files the person chose cross it;
- **Safe Mode**: refused.

Nothing goes out: this only answers. It is the family's one LAN listener, and
``tests/unit/tools/test_listening_sockets.py`` lists it with that reason.
"""

from __future__ import annotations

import hmac
import secrets
import socket
import threading
import time
import uuid
from collections.abc import Callable
from email.parser import BytesParser
from email.policy import HTTP
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MAX_FILES = 20
MAX_FILE = 30 * 1024 * 1024
MAX_SEND = 120 * 1024 * 1024
IDLE_SECONDS = 600
WRONG_CODES = 20
SLOW_SENDER = 30

#: First bytes -> the suffix Scan reads the file as.
_SIGNATURES: tuple[tuple[bytes, int, str], ...] = (
    (b"\xff\xd8\xff", 0, ".jpg"),
    (b"\x89PNG\r\n\x1a\n", 0, ".png"),
    (b"%PDF-", 0, ".pdf"),
    (b"GIF8", 0, ".gif"),
    (b"BM", 0, ".bmp"),
    (b"II*\x00", 0, ".tif"),
    (b"MM\x00*", 0, ".tif"),
)
_HEIF_BRANDS = (b"heic", b"heix", b"mif1", b"msf1", b"heim", b"heis", b"hevc")


def kind_of(data: bytes) -> str:
    """The suffix for a picture or PDF Scan reads, judged by its first bytes, or ""."""
    for signature, offset, suffix in _SIGNATURES:
        if data[offset : offset + len(signature)] == signature:
            return suffix
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data[4:8] == b"ftyp" and data[8:12] in _HEIF_BRANDS:
        return ".heic"
    return ""


def lan_address() -> str:
    """This computer's address on its local network, or "" when it has none.

    A UDP socket "connected" to a documentation address picks the interface a
    packet would leave by; no packet is sent.
    """
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("192.0.2.1", 9))
        address = str(probe.getsockname()[0])
    except OSError:
        return ""
    finally:
        probe.close()
    return address if is_private(address) else ""


def is_private(address: str) -> bool:
    parts = address.split(".")
    if len(parts) != 4 or not all(p.isdigit() for p in parts):
        return False
    a, b = int(parts[0]), int(parts[1])
    return a == 10 or (a == 172 and 16 <= b <= 31) or (a == 192 and b == 168)


def page(code: str, message: str = "", error: bool = False) -> bytes:
    """The phone's page. A result arrives with a fresh page, where a live region
    says nothing, so it leads the <title> (what VoiceOver and TalkBack read on
    load) and is the first thing in <main>; an error says so in words and is
    tied to the file control."""
    said = f"Not sent: {message}" if error and message else message
    title = f"{escape(said)} - Send to QUILL Scan" if said else "Send to QUILL Scan"
    result = f'<p id="result">{escape(said)}</p>\n' if said else ""
    invalid = ' aria-invalid="true" aria-describedby="result"' if error and said else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{title}</title>
<style>
body {{ font: 1.25rem/1.5 system-ui, sans-serif; margin: 1.5rem; max-width: 32rem; }}
label, button {{ display: block; margin: 1rem 0; }}
input, button {{ font-size: 1.25rem; padding: 0.75rem; }}
input {{ max-width: 100%; box-sizing: border-box; }}
</style>
</head>
<body>
<main>
{result}<h1>Send to QUILL Scan</h1>
<p>Pictures and PDFs go only to the computer running QUILL Scan, on this Wi-Fi.</p>
<form method="post" action="/{code}" enctype="multipart/form-data">
<label for="pages">Take photo or choose files</label>
<input id="pages" name="pages" type="file" accept="image/*,application/pdf"
 multiple required{invalid}>
<button type="submit">Send</button>
</form>
</main>
</body>
</html>
""".encode()


def files_in(content_type: str, body: bytes) -> list[tuple[str, bytes]]:
    """The (suffix, bytes) of every file in a multipart form body Scan can read.

    Raises ValueError for a body that breaks a limit or holds no readable file.
    """
    if not content_type.lower().startswith("multipart/form-data"):
        raise ValueError("That was not a file upload.")
    header = f"Content-Type: {content_type}\r\n\r\n".encode("latin-1")
    message = BytesParser(policy=HTTP).parsebytes(header + body)
    found: list[tuple[str, bytes]] = []
    for part in message.iter_parts():
        if part.get_filename() is None:
            continue
        data = part.get_payload(decode=True)
        if not isinstance(data, bytes) or not data:
            continue
        if len(found) >= MAX_FILES:
            raise ValueError(f"Send {MAX_FILES} files or fewer at a time.")
        if len(data) > MAX_FILE:
            raise ValueError("One of those files is over 30 MB.")
        suffix = kind_of(data)
        if suffix:
            found.append((suffix, data))
    if not found:
        raise ValueError("Choose a photo, a picture or a PDF, then Send.")
    return found


class Receiver:
    """One receiving session. ``on_files`` is called on a server thread."""

    def __init__(
        self,
        folder: Path,
        on_files: Callable[[list[Path]], None],
        on_closed: Callable[[str], None],
        host: str = "",
        check: Callable[[Path], None] | None = None,
    ) -> None:
        self.folder = folder
        #: Raises ValueError, in words, for a picture Scan would refuse as a page,
        #: so the phone hears it now instead of being told it was sent.
        self.check = check
        self.refused: list[str] = []
        self.on_files = on_files
        self.on_closed = on_closed
        self.host = host
        self.code = f"{secrets.randbelow(1_000_000):06d}"
        self.wrong = 0
        self.last = time.monotonic()
        self.received = 0
        self.server: ThreadingHTTPServer | None = None
        self.closing = threading.Event()

    @property
    def address(self) -> str:
        if self.server is None:
            return ""
        host, port = self.server.server_address[:2]
        return f"http://{host!s}:{port}/{self.code}"

    def start(self) -> str:
        """Start listening; the address to open on the phone. Raises OSError."""
        host = self.host or lan_address()
        if not host:
            raise OSError("This computer is not on a local network, so a phone cannot reach it.")
        self.folder.mkdir(parents=True, exist_ok=True)
        self.server = ThreadingHTTPServer((host, 0), self.handler())
        self.server.daemon_threads = True
        thread = threading.Thread(target=self.server.serve_forever, name="scan-phone", daemon=True)
        thread.start()
        return self.address

    def stop(self, reason: str = "") -> None:
        if self.closing.is_set():
            return
        self.closing.set()
        server, self.server = self.server, None
        if server is not None:
            threading.Thread(target=server.shutdown, daemon=True).start()
            server.server_close()
        if reason:
            self.on_closed(reason)

    def idle(self, now: float | None = None) -> bool:
        return ((now if now is not None else time.monotonic()) - self.last) >= IDLE_SECONDS

    def code_ok(self, path: str) -> bool:
        given = path.split("?", 1)[0].strip("/")
        if hmac.compare_digest(given.encode(), self.code.encode()):
            return True
        self.wrong += 1
        if self.wrong >= WRONG_CODES:
            self.stop("Receive from Phone closed after too many wrong addresses.")
        return False

    def keep(self, files: list[tuple[str, bytes]]) -> list[Path]:
        """Write the files; any the check refuses are removed, their reasons in ``refused``."""
        paths = []
        self.refused = []
        for suffix, data in files:
            path = self.folder / f"phone-{uuid.uuid4().hex}{suffix}"
            path.write_bytes(data)
            if self.check is not None and suffix != ".pdf":
                try:
                    self.check(path)
                except ValueError as error:
                    path.unlink(missing_ok=True)
                    self.refused.append(str(error))
                    continue
            paths.append(path)
        self.received += len(paths)
        return paths

    def handler(self) -> type[BaseHTTPRequestHandler]:
        receiver = self

        class Handler(BaseHTTPRequestHandler):
            timeout = SLOW_SENDER
            server_version = "QUILLScan"
            sys_version = ""

            def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                pass

            def reply(self, status: int, body: bytes) -> None:
                self.send_response(status)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(body)

            def refuse(self) -> None:
                self.close_connection = True
                self.reply(404, b"Not found")

            def do_GET(self) -> None:  # noqa: N802 - http.server's name
                if not receiver.code_ok(self.path):
                    self.refuse()
                    return
                receiver.last = time.monotonic()
                self.reply(200, page(receiver.code))

            def do_POST(self) -> None:  # noqa: N802 - http.server's name
                if not receiver.code_ok(self.path):
                    self.refuse()
                    return
                receiver.last = time.monotonic()
                try:
                    length = int(self.headers.get("Content-Length", ""))
                except ValueError:
                    length = -1
                if length < 0 or length > MAX_SEND:
                    self.close_connection = True
                    self.reply(413, page(receiver.code, "That is too much to send at once.", True))
                    return
                body = self.rfile.read(length)
                try:
                    files = files_in(self.headers.get("Content-Type", ""), body)
                    paths = receiver.keep(files)
                except (ValueError, OSError) as error:
                    self.reply(400, page(receiver.code, str(error), True))
                    return
                receiver.last = time.monotonic()
                refused = receiver.refused
                if not paths:
                    self.reply(400, page(receiver.code, refused[0] if refused else "", True))
                    return
                receiver.on_files(paths)
                count = len(paths)
                sent = f"{count} page{'s' if count != 1 else ''} sent to QUILL Scan."
                if refused:
                    many = len(refused)
                    sent += (
                        f" {many} picture{'s were' if many != 1 else ' was'} not sent: {refused[0]}"
                    )
                self.reply(200, page(receiver.code, f"{sent} You can send more."))

        return Handler
