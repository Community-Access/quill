"""Scribe reliability: #2415/#3684 (direct-download resume), #2770 (poison job),
#3624 (a stale edit lock that cannot be deleted)."""

from __future__ import annotations

import http.client
import os
import time
from pathlib import Path

import pytest

from quill.core.scribe import errors as e
from quill.core.scribe import queue as q
from quill.core.scribe.client import ScribeClient
from quill.core.scribe.runner import QueueService, default_channel_opener
from tests.unit.core.scribe.fake_scribe import (
    BASE,
    FakeClock,
    FakeResponse,
    FakeScribe,
    StaticTokens,
)

_BYTES = b"%PDF-1.7 " + b"0123456789" * 100


def _direct_transport(server: FakeScribe, *, drops: int = 1):
    """The API answers the download itself (200 / 206), dropping the first try."""
    state = {"drops": drops}

    def transport(request, timeout):  # type: ignore[no-untyped-def]
        url = request.full_url
        headers = {k.lower(): v for k, v in request.header_items()}
        server.requests.append((request.get_method(), url, headers, b""))
        if url.rstrip("/") == BASE:
            return FakeResponse(200, b"<html>Scribe home</html>", {"Content-Type": "text/html"})
        if "/download" in url:
            if headers.get("authorization") != f"Bearer {server.access_token}":
                return FakeResponse(401, b"{}")
            start = 0
            rng = headers.get("range", "")
            if rng.startswith("bytes="):
                start = int(rng[6:].rstrip("-"))
            body = _BYTES[start:]
            drop = None
            if state["drops"]:
                state["drops"] -= 1
                drop = 300
            status = 206 if start else 200
            return FakeResponse(
                status,
                body,
                {
                    "Content-Length": str(len(body)),
                    "Content-Disposition": 'attachment; filename="Notes.pdf"',
                },
                drop_after=drop,
            )
        return server.transport(request, timeout)

    return transport


def test_a_dropped_direct_download_resumes_against_the_api_with_the_token(
    tmp_path: Path,
) -> None:
    server = FakeScribe()
    doc = server.add_document(outputs={"pdf": "complete"})
    client = ScribeClient(
        StaticTokens(server),
        base_url=BASE,
        transport=_direct_transport(server),
        sleep=lambda _s: None,
    )
    saved = client.download(doc.id, "pdf", tmp_path)
    assert saved.read_bytes() == _BYTES
    assert not any(r[1].rstrip("/") == BASE for r in server.requests)  # never the site root
    resumed = [r for r in server.requests if r[2].get("range") == "bytes=300-"]
    assert resumed and "/download" in resumed[0][1]
    assert resumed[0][2].get("authorization") == f"Bearer {server.access_token}"


def test_a_body_cut_short_is_offline_not_unexpected() -> None:
    server = FakeScribe()

    class _Cut(FakeResponse):
        def read(self, size: int = -1) -> bytes:
            raise http.client.IncompleteRead(b"{")

    def transport(request, timeout):  # type: ignore[no-untyped-def]
        return _Cut(200, b"")

    client = ScribeClient(StaticTokens(server), base_url=BASE, transport=transport)
    with pytest.raises(e.ScribeOfflineError):
        client.list_documents()


def test_an_unexpected_error_fails_the_job_instead_of_looping(tmp_path: Path) -> None:
    server = FakeScribe()
    clock = FakeClock()
    server.clock = clock
    events: list = []

    def broken_client() -> ScribeClient:
        raise KeyError("surprise")

    service = QueueService(
        "QUILL",
        queue=q.FamilyQueue(tmp_path / "scribe", now=clock),
        client_factory=broken_client,
        channel_opener=default_channel_opener(server.connector),
        download_root=lambda: str(tmp_path / "out"),
        listener=lambda kind, job: events.append((kind, job)),
        sleep=clock.sleep,
        clock=clock,
    )
    source = tmp_path / "Notes.pdf"
    source.write_bytes(b"%PDF fake")
    service.queue.add([q.Job(file_name="Notes.pdf", source_path=str(source), formats=["docx"])])
    service.tick()
    job = service.queue.jobs()[0]
    assert job.state == q.FAILED
    assert any(kind == "error" for kind, _ in events)


def test_a_stale_edit_lock_that_cannot_be_deleted_times_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    queue = q.FamilyQueue(tmp_path / "scribe")
    queue.folder.mkdir(parents=True, exist_ok=True)
    lock = queue._edit_lock
    lock.write_text("")
    old = time.time() - 3600
    os.utime(lock, (old, old))
    real_unlink = Path.unlink

    def held_open(self: Path, missing_ok: bool = False) -> None:
        if self == lock:
            raise PermissionError("held open by another process")
        real_unlink(self, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", held_open)
    monkeypatch.setattr(q.time, "sleep", lambda _s: None)
    ticks = iter(range(0, 10_000))
    monkeypatch.setattr(q.time, "monotonic", lambda: float(next(ticks)))
    with pytest.raises(TimeoutError):
        with queue._editing():
            pass
