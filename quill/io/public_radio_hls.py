"""Guarded HLS packed audio and audio-only TS, never a remote decoder URL.

A narrow, unencrypted MPEG layer III/ADTS AAC subset of RFC 8216, either
packed directly or extracted from complete validated audio-only TS segments. The network
worker owns and validates each bounded object; neither playlist text, remote
URIs, timing metadata, keys, nor container data cross the local audio relay.
"""

from __future__ import annotations

import re
import threading
import time
from collections.abc import Callable, Generator, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, Protocol
from urllib.parse import urljoin

from quill.io import public_radio_audio as audio
from quill.io import public_radio_ts

MANIFEST_MIME = frozenset({
    "application/vnd.apple.mpegurl",
    "application/x-mpegurl",
    "audio/mpegurl",
    "audio/x-mpegurl",
})
_MAX_MANIFEST = 256 * 1024
_MAX_SEGMENT = 2 * 1024 * 1024
_MAX_ID3 = 64 * 1024
_MAX_SEGMENTS = 128
_MAX_VARIANTS = 16
_MAX_REQUESTS = 12000
_MAX_IDLE_REFRESHES = 4
_MAX_FRAMES = 4096
_MAX_TARGET = 30
_MAX_BANDWIDTH = 512000
_MAX_SEQUENCE = 2**53 - 1
_ATTR = re.compile(r'([A-Z0-9-]+)=("[^"\r\n]*"|[^,\s"]+)(?:,|$)')
_AUDIO_CODECS = frozenset({"mp4a.40.2", "mp4a.40.5", "mp4a.40.29", "mp3", "mp4a.69", "mp4a.6b"})


class Response(Protocol):
    status: int
    headers: Mapping[str, str]

    def read1(self, size: int) -> bytes: ...

    def close(self) -> None: ...


@dataclass(frozen=True, slots=True)
class Segment:
    sequence: int
    url: str


@dataclass(frozen=True, slots=True)
class Media:
    target: int
    sequence: int
    segments: tuple[Segment, ...]
    ended: bool


@dataclass(frozen=True, slots=True)
class Master:
    variant: str


def _refuse() -> audio.PublicAudioError:
    return audio.PublicAudioError(
        "This HLS playlist is not the supported unencrypted MP3/AAC or audio-only TS format."
    )


def _address(base: str, value: str, *, manifest: bool) -> str:
    if not value or value.startswith("#") or any(char.isspace() for char in value):
        raise _refuse()
    url = urljoin(base, value)
    audio.check_public_audio_url(url, allow_manifest=manifest)
    return url


def _attributes(text: str) -> dict[str, str]:
    values = {}
    end = 0
    for match in _ATTR.finditer(text):
        if match.start() != end or match[1] in values:
            raise _refuse()
        values[match[1]] = match[2].strip('"')
        end = match.end()
    if end != len(text) or not values or text.endswith(","):
        raise _refuse()
    return values


def _integer(value: str, low: int, high: int) -> int:
    if not value.isascii() or not value.isdigit() or len(value) > 16:
        raise _refuse()
    number = int(value)
    if not low <= number <= high:
        raise _refuse()
    return number


def _lines(body: bytes) -> tuple[str, ...]:
    try:
        text = body.decode("utf-8")
    except UnicodeError as error:
        raise _refuse() from error
    lines = tuple(line.strip() for line in text.splitlines() if line.strip())
    if not lines or lines[0] != "#EXTM3U" or len(lines) > 512:
        raise _refuse()
    return lines[1:]


def _master(lines: tuple[str, ...], base: str) -> Master:
    candidates: list[tuple[int, str]] = []
    pending: dict[str, str] | None = None
    entries = 0
    for line in lines:
        if pending is not None:
            if line.startswith("#"):
                raise _refuse()
            entries += 1
            if entries > _MAX_VARIANTS:
                raise _refuse()
            # All listed variant addresses must pass the same syntactic policy,
            # even though only the selected audio-only variant is contacted.
            uri = _address(base, line, manifest=True)
            codecs = set(pending.get("CODECS", "").casefold().split(","))
            rate = _integer(pending.get("BANDWIDTH", ""), 1, 100_000_000)
            if (
                codecs
                and codecs <= _AUDIO_CODECS
                and rate <= _MAX_BANDWIDTH
                and not (
                    set(pending)
                    & {"RESOLUTION", "FRAME-RATE", "VIDEO", "AUDIO", "SUBTITLES", "CLOSED-CAPTIONS"}
                )
            ):
                candidates.append((rate, uri))
            pending = None
        elif line.startswith("#EXT-X-STREAM-INF:"):
            pending = _attributes(line.partition(":")[2])
            if set(pending) - {
                "BANDWIDTH",
                "AVERAGE-BANDWIDTH",
                "CODECS",
                "RESOLUTION",
                "FRAME-RATE",
                "VIDEO",
                "AUDIO",
                "SUBTITLES",
                "CLOSED-CAPTIONS",
            }:
                raise _refuse()
        elif line.startswith("#EXT-X-VERSION:"):
            _integer(line.partition(":")[2], 1, 9)
        elif line == "#EXT-X-INDEPENDENT-SEGMENTS" or (
            line.startswith("#") and not line.startswith("#EXT")
        ):
            continue
        else:
            # No alternate rendition, session key, URI-bearing extension or
            # second playlist grammar may silently schedule extra requests.
            raise _refuse()
    if pending is not None or not candidates:
        raise _refuse()
    return Master(min(candidates)[1])


def _media(lines: tuple[str, ...], base: str) -> Media:
    target = 0
    sequence = 0
    sequence_seen = False
    ended = False
    pending = False
    entries: list[Segment] = []
    for line in lines:
        if ended:
            raise _refuse()
        if line.startswith("#EXT-X-TARGETDURATION:"):
            if target or entries or pending:
                raise _refuse()
            target = _integer(line.partition(":")[2], 1, _MAX_TARGET)
        elif line.startswith("#EXT-X-MEDIA-SEQUENCE:"):
            if sequence_seen or entries or pending:
                raise _refuse()
            sequence = _integer(line.partition(":")[2], 0, _MAX_SEQUENCE - _MAX_SEGMENTS)
            sequence_seen = True
        elif line.startswith("#EXTINF:"):
            if pending or not target:
                raise _refuse()
            duration = line.partition(":")[2].partition(",")[0]
            try:
                seconds = Decimal(duration)
                if len(duration) > 12 or not seconds.is_finite() or not 0 < seconds <= target + 1:
                    raise _refuse()
            except InvalidOperation as error:
                raise _refuse() from error
            pending = True
        elif line == "#EXT-X-ENDLIST":
            if pending:
                raise _refuse()
            ended = True
        elif line.startswith("#EXT-X-KEY:"):
            if _attributes(line.partition(":")[2]) != {"METHOD": "NONE"}:
                raise _refuse()
        elif line.startswith("#EXT-X-VERSION:"):
            _integer(line.partition(":")[2], 1, 9)
        elif line.startswith("#EXT-X-PLAYLIST-TYPE:"):
            if line.partition(":")[2] not in ("VOD", "EVENT"):
                raise _refuse()
        elif line.startswith("#EXT-X-DISCONTINUITY-SEQUENCE:"):
            _integer(line.partition(":")[2], 0, _MAX_SEQUENCE)
        elif (
            line.startswith("#EXT-X-PROGRAM-DATE-TIME:")
            or line in ("#EXT-X-DISCONTINUITY", "#EXT-X-INDEPENDENT-SEGMENTS")
            or (line.startswith("#") and not line.startswith("#EXT"))
        ):
            continue
        elif line.startswith("#") or not pending or len(entries) >= _MAX_SEGMENTS:
            # Reject byte ranges, initialization maps, parts, keys, ads with
            # URI attributes, unknown extensions and unpaired segment names.
            raise _refuse()
        else:
            entries.append(Segment(sequence + len(entries), _address(base, line, manifest=False)))
            pending = False
    if pending or not target or not entries:
        raise _refuse()
    return Media(target, sequence, tuple(entries), ended)


def parse_manifest(body: bytes, base: str) -> Media | Master:
    if len(body) > _MAX_MANIFEST:
        raise _refuse()
    lines = _lines(body)
    return (
        _master(lines, base)
        if any(line.startswith("#EXT-X-STREAM-INF:") for line in lines)
        else _media(lines, base)
    )


def read_bounded(response: Response, stop: threading.Event, *, max_bytes: int) -> bytes:
    """Read one resource in bounded chunks, never accepting truncated input."""
    declared = response.headers.get("Content-Length", "")
    expected = _integer(declared, 0, max_bytes) if declared else None
    deadline = time.monotonic() + audio._OPEN_SECONDS
    result = bytearray()
    while len(result) <= max_bytes:
        if stop.is_set() or time.monotonic() >= deadline:
            raise audio.PublicAudioError("The HLS resource was cancelled or took too long.")
        chunk = response.read1(min(65536, max_bytes + 1 - len(result)))
        if stop.is_set() or time.monotonic() >= deadline:
            raise audio.PublicAudioError("The HLS resource was cancelled or took too long.")
        if not chunk:
            if expected is not None and len(result) != expected:
                raise _refuse()
            return bytes(result)
        result.extend(chunk)
    raise audio.PublicAudioError("The HLS resource exceeded its size limit.")


def _mime(response: Response) -> str:
    headers = response.headers
    if (
        response.status != 200
        or str(headers.get("Content-Encoding", "identity")).casefold() not in ("", "identity")
        or headers.get("icy-metaint")
    ):
        raise _refuse()
    return str(headers.get("Content-Type", "")).partition(";")[0].strip().casefold()


def _packed(body: bytes, mime: str) -> tuple[str, bytes]:
    # MPEG-TS audio-only segments are demultiplexed here, never handed to an
    # untrusted general-purpose player as a container.
    if mime in public_radio_ts.TS_MIME or (
        mime == "application/octet-stream" and body.startswith(b"\x47")
    ):
        kind, body = public_radio_ts.demux(body)
        mime = "audio/aac" if kind == "aac" else "audio/mpeg"
    # RFC 8216 packed audio uses an ID3 timestamp at segment start. Discard
    # one bounded v2.3/v2.4 tag in its entirety: never pass metadata to mpv.
    if body.startswith(b"ID3"):
        if (
            len(body) < 10
            or body[3] not in (3, 4)
            or body[5] & 0x1F
            or any(v >= 128 for v in body[6:10])
        ):
            raise _refuse()
        size = 0
        for value in body[6:10]:
            size = size * 128 + value
        if size > _MAX_ID3 or 10 + size >= len(body):
            raise _refuse()
        body = body[10 + size :]
    kind = audio._MIME.get(mime, "")
    if not kind and mime == "application/octet-stream":
        kind = (
            "mp3" if audio._mp3_length(body[:4]) else "aac" if audio._aac_length(body[:7]) else ""
        )
    if not kind:
        raise _refuse()
    size = 4 if kind == "mp3" else 7
    frame_length = audio._mp3_length if kind == "mp3" else audio._aac_length
    cursor = frames = 0
    while cursor < len(body):
        size_here = frame_length(body[cursor : cursor + size])
        if size_here < size or cursor + size_here > len(body) or frames >= _MAX_FRAMES:
            raise _refuse()
        cursor += size_here
        frames += 1
    if frames < 2:
        raise _refuse()
    return kind, body


class Session:
    def __init__(
        self,
        stop: threading.Event,
        opener: Callable[..., Any],
        *,
        wait: Callable[[float], bool] | None = None,
    ) -> None:
        self._stop = stop
        self._opener = opener
        self._wait = wait or stop.wait
        self._remaining = _MAX_REQUESTS
        self._deadline = time.monotonic() + audio._SESSION_SECONDS

    def _fetch(self, url: str, *, manifest: bool) -> tuple[str, str, bytes]:
        if self._stop.is_set() or time.monotonic() >= self._deadline or self._remaining <= 0:
            raise audio.PublicAudioError("The guarded HLS session has ended.")
        self._remaining -= 1
        response, resolved = audio._open(url, self._stop, self._opener, allow_manifest=manifest)
        try:
            mime = _mime(response)
            if manifest and mime not in MANIFEST_MIME:
                raise _refuse()
            if not manifest and mime not in (
                *audio._MIME,
                *public_radio_ts.TS_MIME,
                "application/octet-stream",
            ):
                raise _refuse()
            return (
                resolved,
                mime,
                read_bounded(
                    response, self._stop, max_bytes=_MAX_MANIFEST if manifest else _MAX_SEGMENT
                ),
            )
        finally:
            response.close()

    def chunks(self, initial: Media | Master, url: str) -> Generator[tuple[str, bytes]]:
        if isinstance(initial, Master):
            url, _mime, data = self._fetch(initial.variant, manifest=True)
            manifest = parse_manifest(data, url)
            if not isinstance(manifest, Media):
                raise _refuse()
        else:
            manifest = initial
        # Choose the latest three listed segments for live playback, rather
        # than silently starting many minutes behind a long sliding window.
        next_sequence = manifest.sequence + (
            0 if manifest.ended else max(0, len(manifest.segments) - 3)
        )
        current_kind = ""
        idle = 0
        while not self._stop.is_set():
            if manifest.sequence > next_sequence:
                raise audio.PublicAudioError(
                    "The HLS stream moved past the next available segment."
                )
            progressed = False
            for segment in manifest.segments:
                if segment.sequence < next_sequence:
                    continue
                if self._stop.is_set():
                    return
                _resolved, mime, data = self._fetch(segment.url, manifest=False)
                kind, frames = _packed(data, mime)
                if current_kind and kind != current_kind:
                    raise _refuse()
                current_kind = kind
                next_sequence = segment.sequence + 1
                progressed = True
                yield kind, frames
            if manifest.ended or self._stop.is_set():
                return
            idle = 0 if progressed else idle + 1
            if idle >= _MAX_IDLE_REFRESHES:
                raise audio.PublicAudioError("No new HLS segments became available.")
            if self._wait(max(1.0, manifest.target / 2.0)) or self._stop.is_set():
                return
            url, _mime, data = self._fetch(url, manifest=True)
            updated = parse_manifest(data, url)
            if not isinstance(updated, Media) or updated.sequence < manifest.sequence:
                raise _refuse()
            previous = {item.sequence: item.url for item in manifest.segments}
            if any(
                item.sequence in previous and previous[item.sequence] != item.url
                for item in updated.segments
            ):
                raise audio.PublicAudioError(
                    "The HLS playlist changed an already identified segment."
                )
            manifest = updated


@contextmanager
def open_hls(
    response: Response, url: str, stop: threading.Event, opener: Callable[..., Any]
) -> Iterator[tuple[str, Iterator[bytes]]]:
    initial = parse_manifest(read_bounded(response, stop, max_bytes=_MAX_MANIFEST), url)
    response.close()
    stream = Session(stop, opener).chunks(initial, url)
    try:
        first = next(stream, None)
        if first is None:
            raise _refuse()
        kind, payload = first

        def chunks() -> Iterator[bytes]:
            if not stop.is_set():
                yield payload
            for _kind, frames in stream:
                yield frames

        yield kind, chunks()
    finally:
        stream.close()
