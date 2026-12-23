"""A stateful local stand-in for Auphonic's HTTP API, shared by every Auphonic test.

It replaces ``urllib.request.urlopen`` inside :mod:`quill.core.publish.auphonic`,
so the real client (``_request`` and its HTTPS-only rule, auth header, streaming
upload, error mapping) runs unchanged and no socket is ever opened. Nothing
here needs an account or a token.

State: a balance (``credits`` in hours; ``None`` leaves the field out of
``user.json``, which is how a missing balance is told from zero), presets, the
productions created so far, every request made (``requests``), and error
injection (:meth:`fail`). A production is refused when it is started with
less than three minutes of credit, like the real minimum -- the refusal's
status (402) and wording are UNVERIFIED guesses (Auphonic's public pages do
not document them); the tests assert behaviour, not the exact status.

Field names follow the client's own parsing (``data``, ``uuid``, ``status``,
``status_string``, ``output_files``, ``credits``, ``preset_name``); extend
this module, never a private copy, when a PR needs another endpoint.

Multitrack timing (#2200 PR 4), all UNVERIFIED against a live production: a
finished production's ``statistics`` and ``warnings`` are whatever the test put
in :attr:`FakeAuphonic.statistics` / :attr:`FakeAuphonic.warnings` (see
:func:`sync_statistics`), and a production asked for ``{"format": "tracks"}``
returns a zip, :attr:`FakeAuphonic.tracks_zip` or one made from the track ids
(:func:`make_zip`).

Presets (#2200 PR 5): ``GET /presets.json`` lists them, ``POST /presets.json``
creates one, ``GET /preset/{uuid}.json`` reads its saved settings from
:attr:`FakeAuphonic.preset_details`, ``POST /preset/{uuid}.json`` replaces them
(the update), and ``DELETE /preset/{uuid}.json`` removes one **and records it in
:attr:`FakeAuphonic.deleted`**. Quill never deletes (Jeff, 2026-12-21), so the
tests assert that list stays empty: the route exists so a regression that adds
a delete is visible rather than a 404. ``/production/{uuid}/multi_input_files/{id}.json``
changes or removes one track of an unstarted production. A finished production
returns one file for each audio format its body asked for (a WAV for an
audition), with the ending the body named when it named one (AAC in an MP4
file), or an MP3 when it asked for none. Every route and field is a guess at
Auphonic's, UNVERIFIED against a live account.

Video (#2200, 2026-12-21), all UNVERIFIED: an upload is read from the client a
block at a time and only its first :data:`KEPT_BODY_BYTES` are kept, so a test
can send a very large sparse file; :attr:`Request.size` is the whole body's
length and :attr:`FakeAuphonic.largest_read` the largest block the client's
body handed over in one read. A production asked for ``{"format": "video"}`` returns one
video named after the upload's ending; with :attr:`FakeAuphonic.preset_video`
a production whose upload was a video returns one even when its body asked for
no outputs (a preset that makes video), beside the usual MP3.
"""

from __future__ import annotations

import io
import json
import re
import urllib.error
import zipfile
from dataclasses import dataclass, field
from typing import Any

import pytest

from quill.core.publish import auphonic

DONE = 3
#: How much of a streamed request body is kept for the tests to read.
KEPT_BODY_BYTES = 1024 * 1024
_READ_BLOCK = 64 * 1024
_VIDEO_ENDINGS = ("mp4", "m4v", "mov", "mkv", "webm", "avi")
#: The audio formats a body may ask for, with the ending each returns unless the
#: body names one (UNVERIFIED like the rest: "wav-24bit" and an "ending" of "mp4"
#: for AAC are Quill's reading of Auphonic's format list, #2200).
_AUDIO_FORMATS = {
    "mp3": "mp3",
    "aac": "m4a",
    "opus": "opus",
    "flac": "flac",
    "wav": "wav",
    "wav-24bit": "wav",
}
MINIMUM_HOURS = 180 / 3600


@dataclass(slots=True)
class Request:
    method: str
    url: str
    body: bytes | None
    auth: str
    #: The whole body's length (``body`` holds only its start when it is large).
    size: int = 0

    @property
    def path(self) -> str:
        return self.url.removeprefix(auphonic.API_BASE)

    def json(self) -> Any:
        return json.loads(self.body or b"null")


class _Reply:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload
        self.headers = {"Content-Length": str(len(payload))}

    def read(self, size: int = -1) -> bytes:
        if size is None or size < 0:
            size = len(self._payload)
        chunk, self._payload = self._payload[:size], self._payload[size:]
        return chunk

    def __enter__(self) -> _Reply:
        return self

    def __exit__(self, *_exc: object) -> None:
        return None


def make_zip(entries: dict[str, bytes]) -> bytes:
    """A zip of *entries* (member name -> bytes), as the fake's tracks output."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def sync_statistics(
    tracks: dict[str, tuple[str, float | None]], *, suggestion: bool = False
) -> dict[str, Any]:
    """Statistics with a per-track sync status: ``{id: (status, offset seconds)}``."""
    rows: list[dict[str, Any]] = []
    for track, (status, shift) in tracks.items():
        row: dict[str, Any] = {"id": track, "sync_tracks": status}
        if shift is not None:
            row["offset"] = shift
        rows.append(row)
    stats: dict[str, Any] = {"tracks": rows}
    if suggestion:
        stats["sync_tracks_suggestion"] = True
    return stats


@dataclass(slots=True)
class Production:
    uuid: str
    body: dict[str, Any]
    uploads: list[str] = field(default_factory=list)
    #: The file name of every upload, in order (``uploads`` holds the form fields).
    filenames: list[str] = field(default_factory=list)
    started: bool = False
    polls: int = 0


@dataclass(slots=True)
class FakeAuphonic:
    credits: float | None = 10.0
    username: str = "fake-user"
    presets: list[tuple[str, str]] = field(default_factory=list)
    productions: dict[str, Production] = field(default_factory=dict)
    requests: list[Request] = field(default_factory=list)
    #: Polls a started production stays "Audio Processing" before Done.
    processing_polls: int = 0
    #: ``(method, path regex)`` -> list of (status, message | raw body) used once each.
    failures: list[tuple[str, str, int, str]] = field(default_factory=list)
    #: Paths answered with text that is not JSON.
    malformed: set[str] = field(default_factory=set)
    #: What a finished production reports as ``statistics`` and ``warnings``.
    statistics: Any = None
    warnings: Any = None
    #: Bytes served for a tracks zip; ``None`` builds one from the track ids.
    tracks_zip: bytes | None = None
    #: A preset's saved settings by uuid (what ``GET /preset/{uuid}.json`` answers).
    preset_details: dict[str, dict[str, Any]] = field(default_factory=dict)
    #: Preset uuids ``GET /presets.json`` marks ``is_supplied`` (Auphonic's own).
    #: UNVERIFIED: the real list's marker, if any, is not documented.
    supplied_presets: set[str] = field(default_factory=set)
    #: The account's own productions for ``GET /productions.json?limit=&offset=``
    #: (newest first), as ``(uuid, title, status)``; paged like the real list.
    account_productions: list[tuple[str, str, int]] = field(default_factory=list)
    #: Extra fields merged into a finished production's details (length, used_credits ...).
    detail_extra: dict[str, Any] = field(default_factory=dict)
    #: Preset uuids a DELETE removed. Quill must never put anything here.
    deleted: list[str] = field(default_factory=list)
    #: A production whose upload was a video returns a video although its body
    #: asked for no outputs: a preset that makes one.
    preset_video: bool = False
    #: The largest block a streamed request body handed over in one read.
    largest_read: int = 0
    _count: int = 0

    # -- test controls -------------------------------------------------------------

    def fail(self, method: str, pattern: str, status: int, message: str) -> None:
        """Answer the next matching request with an HTTP error carrying *message*."""
        self.failures.append((method, pattern, status, message))

    def posts(self, suffix: str = "") -> list[Request]:
        return [r for r in self.requests if r.method == "POST" and r.path.endswith(suffix)]

    def install(self, monkeypatch: pytest.MonkeyPatch) -> FakeAuphonic:
        monkeypatch.setattr(auphonic.urllib.request, "urlopen", self._urlopen)
        return self

    # -- the wire ------------------------------------------------------------------

    def _urlopen(self, request: Any, **_kwargs: Any) -> _Reply:
        data = request.data
        size = len(data) if isinstance(data, bytes) else 0
        if data is not None and not isinstance(data, bytes):
            # Streamed like http.client would: block by block, never all at once,
            # and only the start is kept (a video is far larger than memory wants).
            kept = bytearray()
            while True:
                block = data.read(_READ_BLOCK)
                self.largest_read = max(self.largest_read, len(block))
                if not block:
                    break
                size += len(block)
                if len(kept) < KEPT_BODY_BYTES:
                    kept.extend(block[: KEPT_BODY_BYTES - len(kept)])
            data = bytes(kept)
        seen = Request(
            request.get_method(),
            request.full_url,
            data,
            request.get_header("Authorization", ""),
            size,
        )
        self.requests.append(seen)
        path = seen.path
        for index, (method, pattern, status, message) in enumerate(self.failures):
            if method == seen.method and re.search(pattern, path):
                del self.failures[index]
                raise urllib.error.HTTPError(
                    seen.url,
                    status,
                    "error",
                    {},  # type: ignore[arg-type]
                    io.BytesIO(json.dumps({"error_message": message}).encode()),
                )
        if seen.method == "GET" and seen.url.startswith("https://auphonic.com/download/"):
            if seen.url.endswith(".zip"):
                return _Reply(self._zip_for(seen.url.rsplit("/", 1)[-1].split(".")[0]))
            if seen.url.rsplit(".", 1)[-1] in _VIDEO_ENDINGS:
                return _Reply(b"fake-video-bytes")
            return _Reply(b"fake-audio-bytes")
        if any(re.search(pattern, path) for pattern in self.malformed):
            return _Reply(b"<html>not json</html>")
        return _Reply(json.dumps(self._route(seen)).encode())

    def _route(self, req: Request) -> dict[str, Any]:
        path = req.path
        if path == "/user.json":
            user: dict[str, Any] = {"username": self.username}
            if self.credits is not None:
                user["credits"] = self.credits
            return {"data": user}
        if path == "/presets.json" and req.method == "POST":
            body = req.json()
            self._count += 1
            uuid = f"FakePreset{self._count}"
            self.presets.append((uuid, str(body.get("preset_name", ""))))
            self.preset_details[uuid] = dict(body)
            return {"data": {"uuid": uuid, "preset_name": body.get("preset_name", "")}}
        if path == "/presets.json":
            return {
                "data": [
                    {"uuid": u, "preset_name": n}
                    | ({"is_supplied": u in self.supplied_presets} if self.supplied_presets else {})
                    for u, n in self.presets
                ]
            }
        match = re.fullmatch(r"/preset/(\w+)\.json", path)
        if match:
            return self._preset(match.group(1), req)
        match = re.fullmatch(r"/production/(\w+)/multi_input_files/([^/]+)\.json", path)
        if match:
            return self._track(match.group(1), match.group(2), req)
        if path.split("?")[0] == "/productions.json" and req.method == "GET":
            query = dict(re.findall(r"[?&](\w+)=(\d+)", req.url))
            start, count = int(query.get("offset", 0)), int(query.get("limit", 50))
            page = self.account_productions[start : start + count]
            return {
                "data": [
                    {
                        "uuid": u,
                        "metadata": {"title": t},
                        "status": st,
                        "status_string": "Done" if st == DONE else "Error",
                        "creation_time": "2026-01-01T10:00:00",
                    }
                    for u, t, st in page
                ]
            }
        if path == "/simple/productions.json" and req.method == "POST":
            # The simple API (Audio Studio's publish route): one multipart POST that
            # uploads and, with action=start, starts. Form fields are kept as the body.
            fields = dict(re.findall(rb'name="([^"]+)"\r\n\r\n([^\r]*)\r\n', req.body or b""))
            body = {k.decode(): v.decode() for k, v in fields.items()}
            names = re.findall(rb'name="([^"]+)"; filename="([^"]*)"', req.body or b"")
            self._count += 1
            uuid = f"Fake{self._count}"
            production = Production(uuid, body)
            production.uploads = [n.decode() for n, _f in names]
            production.filenames = [f.decode() for _n, f in names]
            production.started = body.get("action") == "start"
            self.productions[uuid] = production
            return {"data": {"uuid": uuid}}
        if path == "/productions.json" and req.method == "POST":
            self._count += 1
            uuid = f"Fake{self._count}"
            self.productions[uuid] = Production(uuid, req.json())
            return {"data": {"uuid": uuid}}
        match = re.fullmatch(r"/production/(\w+)/(upload|start)\.json", path)
        if match:
            production = self.productions[match.group(1)]
            if match.group(2) == "upload":
                names = re.findall(rb'name="([^"]+)"; filename="([^"]*)"', req.body or b"")
                production.uploads += [n.decode() for n, _f in names]
                production.filenames += [f.decode() for _n, f in names]
            else:
                if self.credits is not None and self.credits < MINIMUM_HOURS:
                    raise urllib.error.HTTPError(
                        req.url,
                        402,
                        "Payment Required",
                        {},  # type: ignore[arg-type]
                        io.BytesIO(b'{"error_message": "Not enough credits."}'),
                    )
                production.started = True
            return {"data": {}}
        match = re.fullmatch(r"/production/(\w+)\.json", path)
        if match:
            production = self.productions[match.group(1)]
            production.polls += 1
            done = production.polls > self.processing_polls
            data: dict[str, Any] = {
                "status": DONE if done else 4,
                "status_string": "Done" if done else "Audio Processing",
                "output_files": self._outputs(production) if done else [],
            }
            if done and self.statistics is not None:
                data["statistics"] = self.statistics
            if done and self.warnings is not None:
                data["warnings"] = self.warnings
            if done:
                data.update(self.detail_extra)
            return {"data": data}
        return {}

    def _preset(self, uuid: str, req: Request) -> dict[str, Any]:
        if req.method == "DELETE":
            self.deleted.append(uuid)
            self.presets = [p for p in self.presets if p[0] != uuid]
            self.preset_details.pop(uuid, None)
            return {"data": {}}
        if req.method == "POST":
            body = req.json()
            self.preset_details[uuid] = dict(body)
            self.presets = [
                (u, str(body.get("preset_name", n)) if u == uuid else n) for u, n in self.presets
            ]
            return {"data": {"uuid": uuid}}
        name = next((n for u, n in self.presets if u == uuid), "")
        detail = {"uuid": uuid, "preset_name": name, **self.preset_details.get(uuid, {})}
        return {"data": detail}

    def _track(self, uuid: str, track: str, req: Request) -> dict[str, Any]:
        production = self.productions[uuid]
        entries = [e for e in production.body.get("multi_input_files", []) if e.get("id") != track]
        if req.method != "DELETE":
            entries.append(req.json())
        production.body["multi_input_files"] = entries
        return {"data": {}}

    def _outputs(self, production: Production) -> list[dict[str, Any]]:
        wanted_audio = [
            (str(w["format"]), str(w.get("ending", "")))
            for w in production.body.get("output_files", [])
            if isinstance(w, dict) and w.get("format") in _AUDIO_FORMATS
        ]
        files: list[dict[str, Any]] = []
        asked = [w.get("format") for w in production.body.get("output_files", []) if w]
        sent = [
            n.rsplit(".", 1)[-1].lower() for n in getattr(production, "filenames", []) if "." in n
        ]
        ending = next((e for e in sent if e in _VIDEO_ENDINGS), "")
        if "video" in asked or (self.preset_video and ending and not asked):
            ending = ending or "mp4"
            files.append({
                "format": "video",
                "ending": ending,
                "filename": f"{production.uuid}.{ending}",
                "download_url": f"https://auphonic.com/download/{production.uuid}.{ending}",
            })
        if asked == ["video"]:
            return files
        for fmt, asked_ending in wanted_audio or [("mp3", "")]:
            ending = asked_ending or _AUDIO_FORMATS[fmt]
            files.append({
                "format": fmt,
                "ending": ending,
                "filename": f"{production.uuid}.{ending}",
                "download_url": f"https://auphonic.com/download/{production.uuid}.{ending}",
            })
        for wanted in production.body.get("output_files", []):
            if isinstance(wanted, dict) and wanted.get("format") == "tracks":
                ending = str(wanted.get("ending", "flac.zip"))
                name = f"{production.uuid}.{ending}"
                files.append({
                    "format": "tracks",
                    "ending": ending,
                    "filename": name,
                    "download_url": f"https://auphonic.com/download/{name}",
                })
        return files

    def _zip_for(self, uuid: str) -> bytes:
        if self.tracks_zip is not None:
            return self.tracks_zip
        production = self.productions.get(uuid)
        ids = [
            str(entry["id"])
            for entry in (production.body.get("multi_input_files", []) if production else [])
        ]
        return make_zip({f"{track}.flac": b"fake-track-" + track.encode() for track in ids})


@pytest.fixture()
def auphonic_fake(monkeypatch: pytest.MonkeyPatch) -> FakeAuphonic:
    """A fresh fake wired in place of the network; see the module docstring."""
    return FakeAuphonic().install(monkeypatch)
