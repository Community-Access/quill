"""Scribe uploads are streamed, never held whole, and a failed one says why (#4714 row 37).

The multipart body used to be built with ``path.read_bytes()`` and joined into
one ``bytes`` -- the file twice over in memory, up to 500 MB each. It is now
read a block at a time with an exact Content-Length. Fake HTTP only.
"""

from __future__ import annotations

import re
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from quill.core.scribe import errors as e
from quill.core.scribe import forms
from quill.core.scribe.client import ScribeClient
from quill.core.scribe.forms import UPLOAD_BLOCK_BYTES, MultipartBody, multipart
from tests.unit.core.scribe.fake_scribe import BASE, FakeScribe, StaticTokens

SIZE = 3 * UPLOAD_BLOCK_BYTES + 12345  # several blocks and a ragged end


def _big(tmp_path: Path, name: str = "Big.pdf") -> Path:
    path = tmp_path / name
    with path.open("wb") as out:
        for n in range(SIZE // 65536 + 1):
            out.write(bytes([n % 251]) * 65536)
        out.truncate(SIZE)
    return path


def _drain(body: Any, block: int = 8192) -> bytes:
    out = bytearray()
    while piece := body.read(block):
        out += piece
    return bytes(out)


def test_the_body_is_read_a_block_at_a_time_and_never_whole(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _big(tmp_path)
    monkeypatch.setattr(Path, "read_bytes", lambda _self: pytest.fail("read whole"))
    body, content_type = multipart([("document[title]", "Big")], ("document[file]", path))
    assert isinstance(body, MultipartBody)
    boundary = content_type.split("boundary=", 1)[1]
    sent = _drain(body)
    assert len(sent) == body.length == len(body)
    head, _sep, rest = sent.partition(b"\r\n\r\nBig\r\n")
    assert head.startswith(f"--{boundary}".encode())
    assert b'filename="Big.pdf"' in rest
    content = rest.split(b"application/octet-stream\r\n\r\n", 1)[1]
    file_part = content[: -len(f"\r\n--{boundary}--\r\n")]
    monkeypatch.undo()
    assert file_part == path.read_bytes()
    assert sent.endswith(f"\r\n--{boundary}--\r\n".encode())
    # One read of the file is never more than a block, whatever is asked for.
    seen: list[int] = []
    real_open = Path.open

    class Spy:
        def __init__(self, handle: Any) -> None:
            self.handle = handle

        def read(self, n: int = -1) -> bytes:
            seen.append(n)
            return bytes(self.handle.read(n))

        def close(self) -> None:
            self.handle.close()

    def spying_open(self: Path, *a: Any, **k: Any) -> Any:
        return Spy(real_open(self, *a, **k))

    monkeypatch.setattr(Path, "open", spying_open)
    body.rewind()
    assert body.read(SIZE * 2) == sent  # rewound: the same bytes again
    assert seen and max(seen) <= UPLOAD_BLOCK_BYTES and -1 not in seen


def test_a_file_that_shrinks_while_it_is_sent_is_reported_not_retried(tmp_path: Path) -> None:
    path = _big(tmp_path)
    body, _type = multipart([], ("document[file]", path))
    body.read(UPLOAD_BLOCK_BYTES)
    with path.open("r+b") as out:  # cut short by something else mid-upload
        out.truncate(10)
    with pytest.raises(e.ScribeError) as raised:
        _drain(body)
    assert not isinstance(raised.value, e.ScribeOfflineError)
    assert raised.value.reason in {"upload_file_changed", "upload_read_failed"}
    assert "Big.pdf" in raised.value.message


def test_an_upload_streams_with_its_length_and_resends_whole_after_a_refreshed_token(
    tmp_path: Path,
) -> None:
    server = FakeScribe()
    server.reject_token_once = True  # the first try is a 401; the body is sent again
    seen: list[tuple[str, int]] = []

    def transport(request: urllib.request.Request, timeout: float) -> Any:
        if request.get_method() == "POST":
            assert hasattr(request.data, "read")  # a stream, not one big bytes
            length = int(dict(request.header_items())["Content-length"])
            seen.append(("post", length))
        return server.transport(request, timeout)

    client = ScribeClient(StaticTokens(server), base_url=BASE, transport=transport)
    path = _big(tmp_path)
    document_id = client.create_document(path=path)
    assert document_id and len(seen) == 2 and seen[0] == seen[1]
    method, _url, _headers, body = server.requests[-1]
    assert method == "POST" and len(body) == seen[0][1]
    assert re.search(rb'filename="Big\.pdf"', body)


def test_a_dropped_connection_mid_upload_is_offline_and_an_unreadable_file_says_so(
    tmp_path: Path,
) -> None:
    server = FakeScribe()

    def dropping(request: urllib.request.Request, timeout: float) -> Any:
        request.data.read(UPLOAD_BLOCK_BYTES)
        raise ConnectionResetError("reset")

    client = ScribeClient(StaticTokens(server), base_url=BASE, transport=dropping)
    with pytest.raises(e.ScribeOfflineError):
        client.create_document(path=_big(tmp_path))
    missing = tmp_path / "Gone.pdf"
    with pytest.raises(e.ScribeError) as raised:
        ScribeClient(
            StaticTokens(server), base_url=BASE, transport=server.transport
        ).create_document(path=missing)
    assert raised.value.message.startswith("The file could not be read")
    assert forms.MultipartBody  # exported


def test_a_job_whose_file_is_cut_short_mid_upload_fails_and_says_why(tmp_path: Path) -> None:
    """The runner's entry point: a failed transfer ends the job as failed, with
    the reason in Details and spoken as an error -- not retried as a drop."""
    from quill.core.scribe import queue as q
    from quill.core.scribe.runner import QueueService, default_channel_opener
    from tests.unit.core.scribe.fake_scribe import FakeClock

    server = FakeScribe()
    clock = FakeClock()
    server.clock = clock
    path = _big(tmp_path)

    def cutting_short(request: urllib.request.Request, timeout: float) -> Any:
        if request.get_method() == "POST" and hasattr(request.data, "read"):
            request.data.read(UPLOAD_BLOCK_BYTES)
            with path.open("r+b") as out:
                out.truncate(10)
        return server.transport(request, timeout)

    events: list[tuple[str, Any]] = []
    service = QueueService(
        "QUILL",
        queue=q.FamilyQueue(tmp_path / "scribe", now=clock),
        client_factory=lambda: ScribeClient(
            StaticTokens(server), base_url=BASE, transport=cutting_short, sleep=lambda _s: None
        ),
        channel_opener=default_channel_opener(server.connector),
        download_root=lambda: str(tmp_path / "out"),
        listener=lambda kind, job: events.append((kind, job)),
        sleep=clock.sleep,
        clock=clock,
    )
    service.queue.add([q.Job(file_name=path.name, source_path=str(path), formats=["docx"])])
    service.tick()
    (job,) = service.queue.jobs()
    assert job.state == q.FAILED and not job.document_id
    assert "changed while it was being sent" in job.message
    assert "error" in [kind for kind, _job in events]
    assert server.documents == {}
