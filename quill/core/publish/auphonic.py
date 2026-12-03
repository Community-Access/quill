"""A compact Auphonic post-production client (upload, poll, fetch results).

Auphonic (auphonic.com) is an audio post-production service podcasters and
audiobook narrators use for leveling, noise reduction, and encoding. QUILL's
client covers the practical loop through Auphonic's "simple API": list the
account's presets, upload a finished master and start a production, poll until
it is done, and download the results.

Privacy/consent: everything requires the user's own API token (stored in the
Windows Credential Manager under :data:`CREDENTIAL_TARGET`, never in settings)
and runs only from an explicit dialog that names the service and is absent in
Safe Mode: the Audio Studio's publish dialog, and Quill Converter's Process
with Auphonic (which uses the JSON API section further down). All calls
funnel through the two reviewed egress sites below (HTTPS-only, verified
TLS, bounded timeouts) — see ``quill/tools/network_egress_audit.py``. wx-free, strict-typed.
"""

from __future__ import annotations

import json
import math
import os
import ssl
import urllib.error
import urllib.request
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import BinaryIO, Literal

from quill.core import http_client
from quill.core.error_codes import CodedError
from quill.core.net_read import read_capped
from quill.core.safe_redirect import keep_credentials_here

API_BASE = "https://auphonic.com/api"
#: Windows Credential Manager target for the user's Auphonic API token.
CREDENTIAL_TARGET = "quill:publish:auphonic"
_TIMEOUT_SECONDS = 60.0
#: Production statuses that mean "finished" (3 = Done per Auphonic's API docs).
DONE_STATUS = 3
ERROR_STATUS = 2


class AuphonicError(CodedError):
    """An Auphonic call failed; the message is speakable."""

    code = "QUILL-PUBLISH-AUPHONIC-FAILED"


class AuphonicCancelled(AuphonicError):
    """The user cancelled mid-transfer; nothing more was sent or fetched."""


#: How much body is handed to the socket per read when streaming an upload.
_UPLOAD_BLOCK = 64 * 1024
#: How much response body is read per chunk when streaming a download.
_DOWNLOAD_BLOCK = 64 * 1024


class _ProgressReader:
    """File-like upload body: reports progress, honors cancel, never loads it all.

    ``urllib`` hands file-like ``data`` to ``http.client``, which streams it
    with repeated ``read()`` calls — so every block is a chance to report
    bytes sent and to abort. The body is a sequence of parts, each either
    bytes or an open binary file, read in turn: an hour of WAV goes up a block
    at a time instead of being held in memory twice (2026-10-15). The caller
    sets Content-Length from :attr:`total`.
    """

    def __init__(
        self,
        parts: bytes | list[bytes | BinaryIO],
        on_bytes: Callable[[int, int], None] | None,
        is_cancelled: Callable[[], bool] | None,
        *,
        total: int | None = None,
    ) -> None:
        self._parts: list[bytes | BinaryIO] = [parts] if isinstance(parts, bytes) else parts
        self.total = (
            total if total is not None else sum(len(p) for p in self._parts if isinstance(p, bytes))
        )
        self._index = 0
        self._offset = 0
        self._sent = 0
        self._on_bytes = on_bytes
        self._is_cancelled = is_cancelled

    def read(self, size: int = -1) -> bytes:
        if self._is_cancelled is not None and self._is_cancelled():
            raise AuphonicCancelled("Cancelled — the Auphonic upload was stopped.")
        if size is None or size < 0:
            size = max(self.total - self._sent, 0)
        out = bytearray()
        while len(out) < size and self._index < len(self._parts):
            part = self._parts[self._index]
            want = size - len(out)
            if isinstance(part, bytes):
                chunk = part[self._offset : self._offset + want]
                self._offset += len(chunk)
                exhausted = self._offset >= len(part)
            else:
                chunk = part.read(want)
                exhausted = not chunk
            out.extend(chunk)
            if exhausted:
                self._index += 1
                self._offset = 0
        self._sent += len(out)
        if out and self._on_bytes is not None:
            self._on_bytes(self._sent, self.total)
        return bytes(out)


@dataclass(slots=True)
class Preset:
    """One saved Auphonic preset."""

    uuid: str
    name: str


@dataclass(slots=True)
class PresetSettings:
    """Editable JSON settings supported by Auphonic presets."""

    algorithms: dict[str, object] | None = None
    metadata: dict[str, object] | None = None
    output_files: list[dict[str, object]] | None = None
    outgoing_services: list[dict[str, object]] | None = None
    speech_recognition: dict[str, object] | None = None
    is_multitrack: bool | None = None

    def as_payload(self) -> dict[str, object]:
        """Return only fields explicitly supplied by the caller."""
        return {
            key: value
            for key, value in (
                ("algorithms", self.algorithms),
                ("metadata", self.metadata),
                ("output_files", self.output_files),
                ("outgoing_services", self.outgoing_services),
                ("speech_recognition", self.speech_recognition),
                ("is_multitrack", self.is_multitrack),
            )
            if value is not None
        }


@dataclass(slots=True)
class PresetDetails:
    """A saved preset and the settings Auphonic returns for it."""

    uuid: str
    name: str
    settings: PresetSettings = field(default_factory=PresetSettings)


@dataclass(slots=True)
class AccountInfo:
    """The account behind the token: who, and how many credits remain."""

    username: str
    credits: float


@dataclass(slots=True)
class ProductionStatus:
    """A production's progress snapshot."""

    uuid: str
    status: int
    status_string: str
    output_files: list[dict[str, object]] = field(default_factory=list)
    #: Generated show notes and chapters, when asked for (speech recognition).
    shownotes: dict[str, object] = field(default_factory=dict)
    chapters: list[dict[str, object]] = field(default_factory=list)
    report: str = ""

    @property
    def done(self) -> bool:
        return self.status == DONE_STATUS

    @property
    def failed(self) -> bool:
        return self.status == ERROR_STATUS


def _request(
    url: str,
    token: str,
    *,
    method: Literal["GET", "POST", "DELETE"] | None = None,
    data: bytes | _ProgressReader | None = None,
    content_type: str = "",
    on_bytes: Callable[[int, int], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
    sink: BinaryIO | None = None,
) -> bytes:
    """One authenticated HTTPS exchange — the reviewed JSON egress site.

    ``on_bytes(done, total)`` reports upload progress when *data* is given and
    download progress otherwise; ``is_cancelled`` aborts between blocks with
    :class:`AuphonicCancelled`. With *sink*, a download is written to it block
    by block and ``b""`` is returned, so a large file is never held in memory.
    """
    if not url.startswith("https://"):
        raise AuphonicError("Refusing a non-HTTPS Auphonic request.")
    headers = {"User-Agent": http_client.user_agent(), "Authorization": f"Bearer {token}"}
    if content_type:
        headers["Content-Type"] = content_type
    body: bytes | _ProgressReader | None = data
    if isinstance(data, _ProgressReader):
        headers["Content-Length"] = str(data.total)
    elif data is not None and (on_bytes is not None or is_cancelled is not None):
        # Streamed upload: http.client reads the file-like body in blocks, so
        # progress and cancel get a look-in on every block. Content-Length is
        # required when the body has no len().
        headers["Content-Length"] = str(len(data))
        body = _ProgressReader(data, on_bytes, is_cancelled)
    request = keep_credentials_here(
        urllib.request.Request(url, data=body, headers=headers, method=method)
    )
    from quill.core.net import verified_ssl_context

    context = verified_ssl_context()
    try:
        with urllib.request.urlopen(request, timeout=_TIMEOUT_SECONDS, context=context) as resp:
            if data is None and (
                sink is not None or on_bytes is not None or is_cancelled is not None
            ):
                total = int(resp.headers.get("Content-Length") or 0)
                received = bytearray()
                count = 0
                while True:
                    if is_cancelled is not None and is_cancelled():
                        raise AuphonicCancelled("Cancelled — the Auphonic download was stopped.")
                    chunk = resp.read(_DOWNLOAD_BLOCK)
                    if not chunk:
                        break
                    count += len(chunk)
                    if sink is not None:
                        sink.write(chunk)
                    else:
                        received.extend(chunk)
                    if on_bytes is not None:
                        on_bytes(count, total)
                return bytes(received)
            return read_capped(resp)
    except urllib.error.HTTPError as error:
        detail = ""
        try:
            body = json.loads(error.read().decode("utf-8"))
            detail = str(body.get("error_message", "")) if isinstance(body, dict) else ""
        except Exception:  # noqa: BLE001
            pass
        raise AuphonicError(detail or f"Auphonic said {error.code}: {error.reason}") from error
    except (urllib.error.URLError, TimeoutError, ssl.SSLError) as error:
        raise AuphonicError(f"Could not reach Auphonic: {error}") from error


def _json(
    url: str,
    token: str,
    *,
    method: Literal["GET", "POST", "DELETE"] | None = None,
    data: bytes | _ProgressReader | None = None,
    content_type: str = "",
    on_bytes: Callable[[int, int], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
) -> dict[str, object]:
    payload = _request(
        url,
        token,
        method=method,
        data=data,
        content_type=content_type,
        on_bytes=on_bytes,
        is_cancelled=is_cancelled,
    )
    try:
        parsed = json.loads(payload.decode("utf-8"))
    except ValueError as error:
        raise AuphonicError("Auphonic returned an unexpected response.") from error
    return parsed if isinstance(parsed, dict) else {}


def list_presets(token: str) -> list[Preset]:
    """Fetch all personal presets using the API's minimal-data pagination."""
    limit = 100
    offset = 0
    presets: list[Preset] = []
    seen: set[str] = set()
    while True:
        data = _json(
            f"{API_BASE}/presets.json?minimal_data=1&limit={limit}&offset={offset}",
            token,
        )
        entries = data.get("data")
        if not isinstance(entries, list) or len(entries) > limit:
            raise AuphonicError("Auphonic returned an unexpected preset list.")
        for entry in entries:
            if not isinstance(entry, dict):
                raise AuphonicError("Auphonic returned malformed preset data.")
            preset_uuid = entry.get("uuid")
            name = entry.get("preset_name")
            if not isinstance(preset_uuid, str) or not isinstance(name, str):
                raise AuphonicError("Auphonic returned malformed preset data.")
            try:
                _preset_uuid(preset_uuid)
            except AuphonicError as error:
                raise AuphonicError(
                    "Auphonic returned a preset with an invalid identifier."
                ) from error
            if preset_uuid in seen:
                raise AuphonicError("Auphonic returned a duplicate preset while paginating.")
            seen.add(preset_uuid)
            presets.append(Preset(uuid=preset_uuid, name=name))
        if len(entries) < limit:
            return presets
        offset += limit


def _preset_uuid(preset_uuid: str) -> str:
    if len(preset_uuid) != 22 or not preset_uuid.isascii() or not preset_uuid.isalnum():
        raise AuphonicError("The Auphonic preset identifier is invalid.")
    return preset_uuid


def _preset_name(name: str) -> str:
    if not name.strip():
        raise AuphonicError("A preset name cannot be empty.")
    return name


def _preset_settings(data: dict[str, object]) -> PresetSettings:
    algorithms = data.get("algorithms")
    metadata = data.get("metadata")
    output_files = data.get("output_files")
    outgoing_services = data.get("outgoing_services")
    speech_recognition = data.get("speech_recognition")
    is_multitrack = data.get("is_multitrack")
    return PresetSettings(
        algorithms={key: value for key, value in algorithms.items() if isinstance(key, str)}
        if isinstance(algorithms, dict)
        else None,
        metadata={key: value for key, value in metadata.items() if isinstance(key, str)}
        if isinstance(metadata, dict)
        else None,
        output_files=[
            {key: value for key, value in entry.items() if isinstance(key, str)}
            for entry in output_files
            if isinstance(entry, dict)
        ]
        if isinstance(output_files, list)
        else None,
        outgoing_services=[
            {key: value for key, value in entry.items() if isinstance(key, str)}
            for entry in outgoing_services
            if isinstance(entry, dict)
        ]
        if isinstance(outgoing_services, list)
        else None,
        speech_recognition={
            key: value for key, value in speech_recognition.items() if isinstance(key, str)
        }
        if isinstance(speech_recognition, dict)
        else None,
        is_multitrack=is_multitrack if isinstance(is_multitrack, bool) else None,
    )


def get_preset(token: str, preset_uuid: str) -> PresetDetails:
    """Fetch one preset's full settings without downloading or uploading files."""
    preset_uuid = _preset_uuid(preset_uuid)
    response = _json(f"{API_BASE}/preset/{preset_uuid}.json", token)
    data = response.get("data")
    if not isinstance(data, dict):
        raise AuphonicError("Auphonic returned unexpected preset details.")
    returned_uuid = data.get("uuid", preset_uuid)
    if not isinstance(returned_uuid, str) or _preset_uuid(returned_uuid) != preset_uuid:
        raise AuphonicError("Auphonic returned unexpected preset details.")
    name = data.get("preset_name", "")
    return PresetDetails(
        uuid=preset_uuid,
        name=name if isinstance(name, str) else "",
        settings=_preset_settings(data),
    )


def ensure_production_outputs(token: str, production_uuid: str) -> None:
    """Keep the draft's outputs, or request MP3 320 when the list is empty."""
    url = f"{API_BASE}/production/{_check_uuid(production_uuid)}.json"
    data = _json(url, token).get("data")
    if not isinstance(data, dict):
        raise AuphonicError("Auphonic did not return the production's output settings.")
    outputs = data.get("output_files")
    if not isinstance(outputs, list) or any(
        not isinstance(item, dict) or not isinstance(item.get("format"), str) for item in outputs
    ):
        raise AuphonicError("Auphonic did not return the production's output settings.")
    if not outputs:
        _json(
            url,
            token,
            data=json.dumps({"output_files": [{"format": "mp3", "bitrate": "320"}]}).encode(),
            content_type="application/json",
        )
        updated = _json(url, token).get("data")
        confirmed = updated.get("output_files") if isinstance(updated, dict) else None
        if not isinstance(confirmed, list) or not any(
            isinstance(item, dict)
            and item.get("format") == "mp3"
            and str(item.get("bitrate")) == "320"
            for item in confirmed
        ):
            raise AuphonicError("Auphonic did not confirm the MP3 320 fallback.")


def create_preset(
    token: str,
    name: str,
    *,
    settings: PresetSettings | None = None,
) -> Preset:
    """Create a named preset using JSON settings only; no files are uploaded."""
    name = _preset_name(name)
    body: dict[str, object] = {"preset_name": name}
    if settings is not None:
        body.update(settings.as_payload())
    response = _json(
        f"{API_BASE}/presets.json",
        token,
        data=json.dumps(body).encode("utf-8"),
        content_type="application/json",
    )
    data = response.get("data")
    if not isinstance(data, dict) or not isinstance(data.get("uuid"), str):
        raise AuphonicError("Auphonic did not create the preset.")
    preset_uuid = _preset_uuid(data["uuid"])
    returned_name = data.get("preset_name", name)
    return Preset(preset_uuid, returned_name if isinstance(returned_name, str) else name)


def update_preset(
    token: str,
    preset_uuid: str,
    *,
    name: str | None = None,
    settings: PresetSettings | None = None,
) -> Preset:
    """Rename and/or update supported settings on one preset."""
    preset_uuid = _preset_uuid(preset_uuid)
    body: dict[str, object] = {}
    if name is not None:
        body["preset_name"] = _preset_name(name)
    if settings is not None:
        body.update(settings.as_payload())
    if not body:
        raise AuphonicError("Choose a preset name or settings to update.")
    response = _json(
        f"{API_BASE}/preset/{preset_uuid}.json",
        token,
        data=json.dumps(body).encode("utf-8"),
        content_type="application/json",
    )
    data = response.get("data")
    returned_uuid = data.get("uuid", preset_uuid) if isinstance(data, dict) else preset_uuid
    if not isinstance(returned_uuid, str) or _preset_uuid(returned_uuid) != preset_uuid:
        raise AuphonicError("Auphonic returned unexpected preset details.")
    returned_name = data.get("preset_name") if isinstance(data, dict) else None
    if not isinstance(returned_name, str):
        returned_name = name or ""
    return Preset(preset_uuid, returned_name)


def delete_preset(token: str, preset_uuid: str) -> None:
    """Delete one preset by UUID."""
    preset_uuid = _preset_uuid(preset_uuid)
    _request(f"{API_BASE}/preset/{preset_uuid}.json", token, method="DELETE")


def account_info(token: str) -> AccountInfo:
    """The account's username and remaining credits (shown before submitting)."""
    data = _json(f"{API_BASE}/user.json", token)
    user = data.get("data")
    if not isinstance(user, dict):
        raise AuphonicError("Auphonic returned an unexpected response.")
    if "credits" not in user:
        raise AuphonicError("Auphonic did not report a credit balance.")
    raw_credits = user["credits"]
    if raw_credits is None or isinstance(raw_credits, bool):
        raise AuphonicError("Auphonic returned a malformed credit balance.")
    try:
        credits = float(raw_credits)
    except (TypeError, ValueError, OverflowError) as error:
        raise AuphonicError("Auphonic returned a malformed credit balance.") from error
    if not math.isfinite(credits):
        raise AuphonicError("Auphonic returned a non-finite credit balance.")
    if credits < 0:
        raise AuphonicError("Auphonic returned a negative credit balance.")
    return AccountInfo(username=str(user.get("username", "")), credits=credits)


def _multipart(fields: dict[str, str], file_field: str, path: Path) -> tuple[bytes, str]:
    """Encode *fields* + one file as multipart/form-data (pure; unit-tested)."""
    boundary = f"----quill-{uuid.uuid4().hex}"
    lines: list[bytes] = []
    for key, value in fields.items():
        lines.append(f"--{boundary}\r\n".encode())
        lines.append(f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode())
        lines.append(f"{value}\r\n".encode())
    lines.append(f"--{boundary}\r\n".encode())
    lines.append(
        f'Content-Disposition: form-data; name="{file_field}"; '
        f'filename="{path.name}"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n".encode()
    )
    lines.append(path.read_bytes())
    lines.append(f"\r\n--{boundary}--\r\n".encode())
    return b"".join(lines), f"multipart/form-data; boundary={boundary}"


def _multipart_parts(
    fields: dict[str, str], file_field: str, path: Path, handle: BinaryIO
) -> tuple[list[bytes | BinaryIO], int, str]:
    """The same multipart body as :func:`_multipart`, as parts to stream.

    Returns ``(parts, total_length, content_type)``; the file is read from
    *handle* as it is sent, and its size comes from the file system.
    """
    boundary = f"----quill-{uuid.uuid4().hex}"
    head: list[bytes] = []
    for key, value in fields.items():
        head.append(f"--{boundary}\r\n".encode())
        head.append(f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode())
        head.append(f"{value}\r\n".encode())
    head.append(f"--{boundary}\r\n".encode())
    head.append(
        f'Content-Disposition: form-data; name="{file_field}"; '
        f'filename="{path.name}"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n".encode()
    )
    opening = b"".join(head)
    closing = f"\r\n--{boundary}--\r\n".encode()
    total = len(opening) + path.stat().st_size + len(closing)
    return [opening, handle, closing], total, f"multipart/form-data; boundary={boundary}"


def start_production(
    token: str,
    path: Path,
    *,
    title: str = "",
    preset_uuid: str = "",
    on_progress: Callable[[str], None] | None = None,
    on_bytes: Callable[[int, int], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
) -> str:
    """Upload *path* and start a production via the simple API; returns its uuid.

    ``on_bytes(sent, total)`` reports upload bytes; ``is_cancelled`` aborts the
    upload between blocks with :class:`AuphonicCancelled`.
    """
    fields: dict[str, str] = {"action": "start", "title": title or path.stem}
    if preset_uuid:
        fields["preset"] = preset_uuid
    if on_progress is not None:
        on_progress(f"Uploading {path.name} to Auphonic...")
    with path.open("rb") as handle:
        parts, total, content_type = _multipart_parts(fields, "input_file", path, handle)
        data = _json(
            f"{API_BASE}/simple/productions.json",
            token,
            data=_ProgressReader(parts, on_bytes, is_cancelled, total=total),
            content_type=content_type,
        )
    production = data.get("data")
    if not isinstance(production, dict) or not production.get("uuid"):
        raise AuphonicError("Auphonic did not accept the upload.")
    return str(production["uuid"])


def production_status(token: str, production_uuid: str) -> ProductionStatus:
    """The current status of a production."""
    from quill.core.publish.auphonic_report import production_report

    data = _json(f"{API_BASE}/production/{production_uuid}.json", token)
    production = data.get("data")
    if not isinstance(production, dict):
        raise AuphonicError("Auphonic returned an unexpected response.")
    outputs = production.get("output_files")
    notes = production.get("shownotes")
    marks = production.get("chapters")
    return ProductionStatus(
        uuid=production_uuid,
        status=int(production.get("status", -1) or -1),
        status_string=str(production.get("status_string", "")),
        output_files=[o for o in outputs if isinstance(o, dict)]
        if isinstance(outputs, list)
        else [],
        shownotes=notes if isinstance(notes, dict) else {},
        chapters=[c for c in marks if isinstance(c, dict)] if isinstance(marks, list) else [],
        report=production_report(production),
    )


def download_results(
    token: str,
    status: ProductionStatus,
    out_dir: Path,
    *,
    on_progress: Callable[[str], None] | None = None,
    on_bytes: Callable[[str, int, int], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
) -> list[Path]:
    """Download a finished production's output files into *out_dir*.

    ``on_bytes(filename, done, total)`` reports download bytes per file;
    ``is_cancelled`` aborts between blocks with :class:`AuphonicCancelled`.

    Each file streams to ``<name>.part`` and only then takes its name, and a
    name already in the folder is never overwritten: the new file becomes
    "name (2).ext" (2026-10-15). A cancelled or failed download leaves no
    partial file. The server's name is used only as a bare file name, so it
    cannot place a file outside *out_dir*.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for output in status.output_files:
        if not isinstance(output, dict):
            raise AuphonicError("Auphonic returned a malformed result file.")
        if is_cancelled is not None and is_cancelled():
            raise AuphonicCancelled("Cancelled — the Auphonic download was stopped.")
        url = str(output.get("download_url", ""))
        if not is_result_url(url):
            raise AuphonicError("Auphonic returned an unsafe result download address.")
        from urllib.parse import urlsplit

        filename = _safe_name(
            str(output.get("filename") or "") or urlsplit(url).path.rsplit("/", 1)[-1]
        )
        if not filename:
            raise AuphonicError("Auphonic returned a result without a usable file name.")
        if on_progress is not None:
            on_progress(f"Downloading {filename}...")
        per_file = (
            None
            if on_bytes is None
            else (lambda done, total, _name=filename: on_bytes(_name, done, total))
        )
        target = _unused_path(out_dir / filename)
        partial = target.with_name(f".{uuid.uuid4().hex}.part")
        partial_created = False
        try:
            with partial.open("xb") as sink:
                partial_created = True
                _request(url, token, on_bytes=per_file, is_cancelled=is_cancelled, sink=sink)
            if is_cancelled is not None and is_cancelled():
                raise AuphonicCancelled("Cancelled — the Auphonic download was stopped.")
            while True:
                final = _unused_path(target)
                try:
                    os.link(partial, final)  # atomic publish; never replace a racing writer
                    break
                except FileExistsError:
                    continue
            partial.unlink()
        except BaseException:
            if partial_created:
                partial.unlink(missing_ok=True)
            raise
        written.append(final)
    return written


# --------------------------------------------------------------------------- #
# The JSON API: create, upload, start (Quill Converter, 2026-10-15)
# --------------------------------------------------------------------------- #
#
# The simple API above uploads and starts in one request but cannot choose an
# output format or hold more than one track. Quill Converter's Auphonic
# workflow (docs/planning/QUILL-Converter-Auphonic-Integration-PRD.md) uses
# Auphonic's JSON API instead -- the same three steps for one file or a
# multitrack production: POST /productions.json with the settings, POST each
# file to /production/{uuid}/upload.json (the form field is "input_file" for
# one file and the track's id for a multitrack track), then
# /production/{uuid}/start.json. Every call goes through _request, the one
# reviewed egress site.

#: The output formats Quill Converter offers, by Auphonic's format name. Each
#: is in the JSON API's output-file list (help/api/details.html).
OUTPUT_FORMATS: dict[str, str] = {
    "mp3": "MP3",
    "aac": "AAC (M4A)",
    "opus": "Opus",
    "flac": "FLAC",
    "wav": "WAV",
}
#: Every sound format a production can return. Anything else -- a video, a
#: waveform image, statistics, a chapter file, a zip of the tracks -- is not
#: downloaded by Quill Converter, and the person is told how many were left.
_AUDIO_RESULT_FORMATS = frozenset({
    "mp3",
    "mp3-vbr",
    "vorbis",
    "opus",
    "aac",
    "flac",
    "alac",
    "wav",
    "wav-24bit",
})
_AUDIO_RESULT_ENDINGS = frozenset({"mp3", "ogg", "oga", "opus", "m4a", "aac", "flac", "wav"})
#: Captions and a transcript (post-MVP): plain-text results kept beside the
#: sound, by format and ending; speech data, statistics and images are not.
_TEXT_RESULT_FORMATS = frozenset({"subtitle", "transcript", "chaps"})
_TEXT_RESULT_ENDINGS = frozenset({"srt", "vtt", "webvtt", "txt", "html", "chapters.txt"})
#: The host every result is downloaded from.
_RESULT_HOST = "auphonic.com"


def _check_uuid(production_uuid: str) -> str:
    if not production_uuid or not production_uuid.replace("-", "").isalnum():
        raise AuphonicError("Auphonic returned a production that QUILL could not read.")
    return production_uuid


def create_production(token: str, body: dict[str, object]) -> str:
    """Create (but do not start) a production from *body*; returns its uuid.

    Nothing is uploaded and nothing is charged: a production costs credits
    only once it is started.
    """
    data = _json(
        f"{API_BASE}/productions.json",
        token,
        data=json.dumps(body).encode("utf-8"),
        content_type="application/json",
    )
    production = data.get("data")
    if not isinstance(production, dict) or not production.get("uuid"):
        raise AuphonicError("Auphonic did not create the production.")
    return _check_uuid(str(production["uuid"]))


def check_audition_draft(token: str, production_uuid: str) -> None:
    """Refuse an audition unless its draft can be played and cannot auto-publish.

    Auphonic only exposes review-before-publishing as an effective state when
    the production has outgoing publishing services. An audition using a
    preset without those services cannot publish anywhere, so the review flag
    is absent or false even though the production is safe to start.
    """
    data = _json(f"{API_BASE}/production/{_check_uuid(production_uuid)}.json", token)
    production = data.get("data")
    if not isinstance(production, dict):
        raise AuphonicError("Auphonic did not return the audition's draft settings.")
    outgoing_services = production.get("outgoing_services", [])
    if not isinstance(outgoing_services, list):
        raise AuphonicError("Auphonic returned invalid audition publishing settings.")
    if outgoing_services and production.get("review_before_publishing") is not True:
        raise AuphonicError(
            "Auphonic did not confirm that this audition's publishing requires review. "
            "The audition was not uploaded."
        )
    outputs = production.get("output_files")
    if not isinstance(outputs, list) or not any(
        isinstance(output, dict) and output.get("format") == "wav" for output in outputs
    ):
        raise AuphonicError(
            "Auphonic did not confirm a WAV result for the audition. The audition was not uploaded."
        )


def upload_input(
    token: str,
    production_uuid: str,
    path: Path,
    *,
    field_name: str = "input_file",
    on_bytes: Callable[[int, int], None] | None = None,
    is_cancelled: Callable[[], bool] | None = None,
) -> None:
    """Stream *path* into an existing production under *field_name*."""
    with path.open("rb") as handle:
        parts, total, content_type = _multipart_parts({}, field_name, path, handle)
        _json(
            f"{API_BASE}/production/{_check_uuid(production_uuid)}/upload.json",
            token,
            data=_ProgressReader(parts, on_bytes, is_cancelled, total=total),
            content_type=content_type,
        )


def start_created(token: str, production_uuid: str) -> None:
    """Start a production made by :func:`create_production` (credits are used now)."""
    _json(f"{API_BASE}/production/{_check_uuid(production_uuid)}/start.json", token, data=b"")


def is_result_url(url: str) -> bool:
    """True for an HTTPS address on Auphonic's own host -- the only place
    Quill Converter downloads a result from."""
    from urllib.parse import urlsplit

    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
        return (
            parts.scheme == "https"
            and (host == _RESULT_HOST or host.endswith("." + _RESULT_HOST))
            and bool(parts.path and parts.path != "/")
            and not parts.fragment
            and parts.username is None
            and parts.password is None
            and parts.port in (None, 443)
            and not any(ord(char) <= 32 or ord(char) == 127 for char in url)
            and "\\" not in url
        )
    except ValueError:
        return False


def audio_results(status: ProductionStatus) -> tuple[ProductionStatus, int]:
    """*status* keeping only sound files on Auphonic's host, and how many were left out.

    Captions and a plain-text transcript are kept too (``subtitle`` and
    ``transcript`` results ending in .srt, .vtt, .txt or .html).
    """
    kept: list[dict[str, object]] = []
    for output in status.output_files:
        fmt = str(output.get("format", "")).lower()
        ending = str(output.get("ending", "")).lower().lstrip(".")
        if not ending:
            name = str(output.get("filename", ""))
            ending = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        audio = fmt in _AUDIO_RESULT_FORMATS if fmt else ending in _AUDIO_RESULT_ENDINGS
        text = fmt in _TEXT_RESULT_FORMATS and ending in _TEXT_RESULT_ENDINGS
        if (audio or text) and is_result_url(str(output.get("download_url", ""))):
            kept.append(output)
    left_out = len(status.output_files) - len(kept)
    return (
        ProductionStatus(
            status.uuid,
            status.status,
            status.status_string,
            kept,
            shownotes=status.shownotes,
            chapters=status.chapters,
        ),
        left_out,
    )


def _safe_name(name: str) -> str:
    """The last part of *name* only: never a path the server chose."""
    import re

    name = PurePosixPath(name.replace("\\", "/")).name
    name = re.sub(r'[<>:"|?*\x00-\x1f]', "_", name).strip().lstrip(".").rstrip(". ")
    if name.split(".")[0].upper() in {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10)),
    }:
        name = "_" + name
    return name


def _unused_path(path: Path) -> Path:
    """*path*, or "name (2).ext", "name (3).ext"... when it already exists."""
    if not os.path.lexists(path):
        return path
    for number in range(2, 10_000):
        candidate = path.with_name(f"{path.stem} ({number}){path.suffix}")
        if not os.path.lexists(candidate):
            return candidate
    raise AuphonicError(f"Too many files called {path.name} in {path.parent}.")
