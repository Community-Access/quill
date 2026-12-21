"""Live streaming to Icecast and SHOUTcast: settings, checks and commands (roadmap section 6).

Studio becomes a source client. What goes out is the **stream mix**: the
sources the presenter turned on for the stream, each at its own level, and
nothing else. The screen reader starts off and needs confirmation; Studio's
own cues can never be in it. Going live runs a spoken check first (MX-166).

Nothing here ever puts the password on a command line: FFmpeg only encodes, to
its standard output, and Studio's own source client logs in over its own socket
(``icecast_request`` / ``shoutcast_handshake``), so the secret lives in memory
and in that connection's headers (#4715 E1-8).

Settings carry plain names first (``QUALITY_PRESETS``: Speech, Talk and
music, Music) with the technical choices under Custom. The password is never
part of these settings: it lives in Windows Credential Manager, keyed by
:func:`credential_name`, and is never written to logs or saved setups.

wx-free and network-free. Every command, URL and handshake line is built and
tested here; the platform layer opens the sockets.
"""

from __future__ import annotations

import base64
import dataclasses
import math
import re
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Literal
from urllib.parse import urlencode, urlsplit

from quill.core.demo_recording import Finding
from quill.core.error_codes import CodedError

ServerKind = Literal["icecast", "shoutcast"]
StreamFormat = Literal["mp3", "aac", "vorbis", "opus", "flac"]

#: format -> (plain name, FFmpeg encoder, container, content type)
FORMATS: dict[StreamFormat, tuple[str, str, str, str]] = {
    "mp3": ("MP3, plays everywhere", "libmp3lame", "mp3", "audio/mpeg"),
    "aac": ("AAC, better sound at the same size", "aac", "adts", "audio/aac"),
    "vorbis": ("Ogg Vorbis, open format", "libvorbis", "ogg", "application/ogg"),
    "opus": ("Ogg Opus, best for speech at low sizes", "libopus", "ogg", "audio/ogg"),
    "flac": ("FLAC in Ogg, lossless, needs a fast connection", "flac", "ogg", "audio/ogg"),
}
SHOUTCAST_FORMATS: tuple[StreamFormat, ...] = ("mp3", "aac")
BITRATES = (16, 24, 32, 48, 64, 96, 128, 160, 192, 256, 320)
SAMPLE_RATES = (22050, 32000, 44100, 48000)

#: Plain-word quality presets -> (format, kbit/s, channels, sample rate)
QUALITY_PRESETS: dict[str, tuple[str, StreamFormat, int, int, int]] = {
    "speech": ("Speech: smallest, clear voices", "mp3", 64, 1, 44100),
    "talk": ("Talk and music: a good balance", "mp3", 128, 2, 44100),
    "music": ("Music: best sound", "mp3", 192, 2, 44100),
    "custom": ("Custom: choose everything", "mp3", 128, 2, 44100),
}

#: Loudness targets in plain words -> integrated LUFS (None = leave the mix alone).
LOUDNESS: dict[str, tuple[str, float | None]] = {
    "off": ("Off: send the mix exactly as it is", None),
    "talk": ("Even, for talk (-16 LUFS)", -16.0),
    "music": ("Even, for music (-14 LUFS)", -14.0),
    "broadcast": ("Broadcast standard (-23 LUFS)", -23.0),
}


class StreamingError(CodedError):
    """A stream could not be set up, started or kept going."""

    code = "QUILL-STUDIO-STREAM-FAILED"


@dataclass(frozen=True)
class StreamSource:
    """One source's send to the stream: in or out, and its own level."""

    source_id: str
    label: str
    on: bool = False
    level_db: float = 0.0
    is_screen_reader: bool = False


#: Opus encodes only at these rates; anything else is sent at 48 kHz (a 44.1 kHz
#: Opus stream fails with "no packets", found against the test server 2026-12-10).
OPUS_RATES = (8000, 12000, 16000, 24000, 48000)
#: A destination's sound: "same" follows the main server; otherwise a preset key.
SAME_QUALITY = "same"


@dataclass(frozen=True)
class StreamDestination:
    """One more server the same show goes to, at the same time (Capture 0.2, Studio).

    The show's name, description, genre, website and public listing are the
    show's, so they are shared; the server, its login and (optionally) its
    sound are this destination's own. Its password lives in Credential
    Manager under its own :func:`credential_name`, never here.
    """

    label: str = ""
    on: bool = True
    kind: ServerKind = "icecast"
    host: str = ""
    port: int = 8000
    mount: str = "/live"
    stream_id: int = 1
    user: str = "source"
    secure: bool = False
    quality: str = SAME_QUALITY
    format: StreamFormat = "mp3"
    bitrate: int = 128
    channels: int = 2
    sample_rate: int = 44100


@dataclass(frozen=True)
class StreamSettings:
    name: str = "My show"
    kind: ServerKind = "icecast"
    host: str = ""
    port: int = 8000
    mount: str = "/live"
    stream_id: int = 1
    user: str = "source"
    secure: bool = False
    title: str = ""
    description: str = ""
    genre: str = ""
    website: str = ""
    public: bool = False
    quality: str = "talk"
    format: StreamFormat = "mp3"
    bitrate: int = 128
    channels: int = 2
    sample_rate: int = 44100
    loudness: str = "off"
    archive: bool = False
    archive_folder: str = ""
    archive_format: Literal["same", "flac", "wav", "mp3"] = "same"
    reconnect_tries: int = 10
    sources: tuple[StreamSource, ...] = field(default_factory=tuple)
    #: The main server's name when there is more than one, as in "Main server".
    label: str = ""
    #: More servers the same show goes to at once (streaming_targets.targets).
    destinations: tuple[StreamDestination, ...] = field(default_factory=tuple)
    #: Start a new saved-copy file every this many minutes; 0 keeps one file.
    archive_split_minutes: int = 0
    #: A text file whose first line is the now-playing title, sent when it changes.
    title_file: str = ""
    #: Keep a list of every title sent, with its time in the show, beside the copy.
    title_log: bool = True
    #: The microphone the stream uses, by name and Windows endpoint ID, never
    #: the Windows default by surprise: a missing one stops the check (drop.md B3).
    microphone: str = ""
    microphone_id: str = ""
    #: Hear what listeners hear on this output device; "" is off (drop.md G3).
    monitor_device: str = ""

    @property
    def effective(self) -> StreamSettings:
        """Settings with a non-custom preset applied, and Opus at a rate it takes."""
        chosen = self
        if self.quality != "custom" and self.quality in QUALITY_PRESETS:
            _label, fmt, rate, channels, sample_rate = QUALITY_PRESETS[self.quality]
            chosen = replace(
                self, format=fmt, bitrate=rate, channels=channels, sample_rate=sample_rate
            )
        if chosen.format == "opus" and chosen.sample_rate not in OPUS_RATES:
            chosen = replace(chosen, sample_rate=48000)
        return chosen

    def enabled(self) -> tuple[StreamSource, ...]:
        return tuple(source for source in self.sources if source.on)


def credential_name(settings: StreamSettings) -> str:
    """Where the password lives in Windows Credential Manager, per server and mount."""
    where = settings.mount if settings.kind == "icecast" else f"sid{settings.stream_id}"
    return f"QUILL Studio stream {settings.host}:{settings.port} {where}"


def upload_kbps(settings: StreamSettings) -> int:
    effective = settings.effective
    if effective.format == "flac":
        return int(effective.sample_rate * 16 * effective.channels / 1000 * 0.6)
    return effective.bitrate


#: Longest show name, description and genre, and website address, in characters.
NAME_LIMIT = 100
DESCRIPTION_LIMIT = 255
GENRE_LIMIT = 100
WEBSITE_LIMIT = 500


def is_web_address(value: str) -> bool:
    """Whether *value* is one plain http or https address with a host (#4715 E1-8).

    The show's website goes into a header the server and the public directory
    republish, so anything else (``javascript:``, a ``file:`` path, a value with
    a space or a line break in it) is refused rather than passed on.
    """
    if not value or len(value) > WEBSITE_LIMIT or re.search(r"[\s\x00-\x1f\x7f]", value):
        return False
    try:
        parts = urlsplit(value)
        return parts.scheme in ("http", "https") and bool(parts.hostname)
    except ValueError:
        return False


def _check_show_text(settings: StreamSettings) -> None:
    """The show's name, description, genre and website, as plain text (#4715 E1-8).

    Line breaks and other control characters are not an error: they become
    spaces where the text is sent (``_one_line``). Too long, or a website that
    is not an http or https address, is refused with the reason.
    """
    for label, value, limit in (
        ("show name", settings.title or settings.name, NAME_LIMIT),
        ("description", settings.description, DESCRIPTION_LIMIT),
        ("genre", settings.genre, GENRE_LIMIT),
    ):
        if len(_one_line(value)) > limit:
            raise StreamingError(f"The {label} can be up to {limit} characters. Shorten it.")
    site = settings.website.strip()
    if site and not is_web_address(site):
        raise StreamingError(
            "The show's website must be a web address that starts with http:// or "
            "https://, such as https://example.org, with no spaces. Fix it or clear it."
        )


def validate(settings: StreamSettings) -> None:
    if (
        not settings.host.strip()
        or "/" in settings.host
        or re.search(r"[\s\x00-\x1f\x7f]", settings.host)
    ):
        raise StreamingError("Type the server's address, such as stream.example.org.")
    if not settings.user.strip() or ":" in settings.user or _CONTROL.search(settings.user):
        raise StreamingError("The source user name cannot be empty or contain a colon.")
    _check_show_text(settings)
    if not 1 <= settings.port <= 65535:
        raise StreamingError("The port is a number from 1 to 65535.")
    effective = settings.effective
    if settings.kind == "icecast" and not re.fullmatch(r"/[\w.\-/]+", settings.mount):
        raise StreamingError("An Icecast mount starts with a slash, such as /live.")
    if settings.kind == "shoutcast" and effective.format not in SHOUTCAST_FORMATS:
        raise StreamingError("SHOUTcast takes MP3 or AAC. Choose one of those formats.")
    if effective.bitrate not in BITRATES:
        raise StreamingError("Choose a quality from the list.")
    if effective.channels not in (1, 2) or effective.sample_rate not in SAMPLE_RATES:
        raise StreamingError("Choose stereo or mono and a sample rate from the list.")


def preflight(settings: StreamSettings, *, password: str, measured_kbps: int = 0) -> list[Finding]:
    """Stops and Warns before going live (MX-166): where, what, and what is wrong."""
    findings: list[Finding] = []
    try:
        validate(settings)
    except StreamingError as error:
        findings.append(Finding("Stop", str(error)))
    if not password:
        findings.append(Finding("Stop", "No password is stored for this server."))
    on = settings.enabled()
    if not on:
        findings.append(
            Finding(
                "Stop", "No sound is turned on for the stream, so listeners would hear silence."
            )
        )
    if not any("microphone" in s.source_id for s in on):
        findings.append(Finding("Warn", "Your microphone is not in the stream."))
    if any(s.is_screen_reader for s in on):
        findings.append(
            Finding(
                "Warn",
                "Your screen reader's speech is in the stream: listeners hear everything it says.",
            )
        )
    programs = [s.label for s in on if s.source_id.startswith("app-")]
    if programs and any(s.source_id == "system" for s in on):
        findings.append(
            Finding(
                "Warn",
                "All system sound and "
                + ", ".join(programs)
                + " are both in the stream, so listeners would hear those twice. Leave system "
                "sound out, or use Stream a call to set this up.",
            )
        )
    if measured_kbps and upload_kbps(settings) > measured_kbps * 0.7:
        findings.append(
            Finding(
                "Warn",
                f"This quality needs about {upload_kbps(settings)} kilobits a second; the "
                f"connection measured about {measured_kbps}. Choose a lower quality.",
            )
        )
    if settings.archive and not settings.archive_folder:
        findings.append(Finding("Stop", "Choose a folder for the saved copy, or turn it off."))
    if not settings.archive:
        findings.append(Finding("Warn", "No copy of the show is being saved on this computer."))
    return findings


def can_start_stream(findings: Sequence[Finding]) -> bool:
    return not any(finding.severity == "Stop" for finding in findings)


def summary(settings: StreamSettings, findings: Sequence[Finding]) -> str:
    effective = settings.effective
    where = (
        f"{settings.host}:{settings.port}{settings.mount}"
        if settings.kind == "icecast"
        else f"{settings.host}:{settings.port}, stream {settings.stream_id}"
    )
    label = FORMATS[effective.format][0].split(",", 1)[0]
    lines = [
        f"Going live on {'Icecast' if settings.kind == 'icecast' else 'SHOUTcast'} at {where}.",
        f"Show: {settings.title or settings.name}"
        + (", listed publicly." if settings.public else ", not listed publicly."),
        f"Sound: {label} at {effective.bitrate} kilobits a second, "
        f"{'stereo' if effective.channels == 2 else 'mono'}, {effective.sample_rate} hertz.",
        "In the stream: "
        + (
            ", ".join(f"{_named(s, settings)} ({s.level_db:+.0f} dB)" for s in settings.enabled())
            or "nothing"
        )
        + ".",
        "Saved copy: " + (f"on, in {settings.archive_folder}." if settings.archive else "off."),
    ]
    stops = [f for f in findings if f.severity == "Stop"]
    lines += [f"{f.severity}: {f.text}" for f in findings]
    lines.append(
        "Going live is blocked until every Stop is fixed."
        if stops
        else "Press Enter or Go live to start."
    )
    return "\n".join(lines)


def _named(source: StreamSource, settings: StreamSettings) -> str:
    """A source as the check says it: the microphone by its device's name."""
    if source.source_id == "microphone" and settings.microphone:
        return f"{source.label}, {settings.microphone}"
    return source.label


def loudness_filter(settings: StreamSettings) -> list[str]:
    """``-af`` for the chosen loudness, or nothing. The streams and the saved
    copy both use it, so the copy sounds like what listeners heard."""
    target = LOUDNESS.get(settings.loudness, LOUDNESS["off"])[1]
    if target is None:
        return []
    return ["-af", f"loudnorm=I={target}:TP=-1.5:LRA=11,alimiter=limit=0.97"]


def encode_args(settings: StreamSettings) -> list[str]:
    """FFmpeg arguments that encode the stream mix in the chosen format."""
    effective = settings.effective
    _label, encoder, container, _ctype = FORMATS[effective.format]
    args: list[str] = loudness_filter(settings)
    args += ["-c:a", encoder, "-ar", str(effective.sample_rate), "-ac", str(effective.channels)]
    if effective.format != "flac":
        args += ["-b:a", f"{effective.bitrate}k"]
    args += ["-f", container]
    return args


def show_text(settings: StreamSettings) -> dict[str, str]:
    """The show's name, description, genre and website as safe one-line text.

    Control characters and line breaks become spaces, length is bounded, and a
    website that is not an http or https address is left out. ``validate``
    refuses the bad ones first; this is the second line for a caller that
    skipped it, so nothing raw ever reaches a header (#4715 E1-8).
    """
    site = _one_line(settings.website)
    return {
        "name": _one_line(settings.title or settings.name)[:NAME_LIMIT],
        "description": _one_line(settings.description)[:DESCRIPTION_LIMIT],
        "genre": _one_line(settings.genre)[:GENRE_LIMIT],
        "website": site if is_web_address(site) else "",
    }


def icecast_request(settings: StreamSettings, password: str) -> bytes:
    """The Icecast source login: an HTTP ``PUT`` with the credentials in its header.

    Studio's own client sends this over its own socket (TLS when ``secure``) and
    then the encoded stream, so the password is never an FFmpeg argument or
    part of a URL, where another process or a report could read it (#4715 E1-8).
    """
    effective = settings.effective
    token = base64.b64encode(f"{settings.user}:{password}".encode()).decode("ascii")
    text = show_text(settings)
    lines = [
        f"PUT {settings.mount} HTTP/1.1",
        f"Host: {settings.host}:{settings.port}",
        f"Authorization: Basic {token}",
        "User-Agent: QUILL",
        f"Content-Type: {FORMATS[effective.format][3]}",
        f"Ice-Public: {1 if settings.public else 0}",
        f"Ice-Name: {text['name']}",
    ]
    for header, key in (
        ("Ice-Description", "description"),
        ("Ice-Genre", "genre"),
        ("Ice-URL", "website"),
    ):
        if text[key]:
            lines.append(f"{header}: {text[key]}")
    return ("\r\n".join(lines) + "\r\n\r\n").encode("utf-8")


def stream_command(ffmpeg: str, settings: StreamSettings, *, archive_path: str = "") -> list[str]:
    """Raw 48 kHz stereo PCM on standard input becomes the encoded stream.

    The encoded bytes go to standard output for Studio's own source client, for
    Icecast and SHOUTcast alike. No password is in this command: it is visible
    to other processes and to diagnostics, so the login happens on Studio's
    socket instead (#4715 E1-8).
    """
    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "warning",
        "-stats_period",
        "1",
        "-f",
        "s16le",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-i",
        "pipe:0",
    ]
    command += encode_args(settings)
    command += ["pipe:1"]
    if archive_path:
        command += ["-c:a", "flac" if archive_path.endswith(".flac") else "pcm_s16le"]
        command += ["-ar", "48000", "-ac", "2", archive_path]
    return command


def shoutcast_handshake(settings: StreamSettings, password: str) -> tuple[bytes, bytes]:
    """SHOUTcast source login: ``(password line, header block)``.

    DNAS 2 takes a legacy (v1) source when the password carries the stream
    number, ``password:#2``; DNAS 1 ignores the suffix for stream 1.
    """
    effective = settings.effective
    text = show_text(settings)
    login = password if settings.stream_id == 1 else f"{password}:#{settings.stream_id}"
    content_type = "audio/mpeg" if effective.format == "mp3" else "audio/aacp"
    headers = [
        f"icy-name:{text['name']}",
        f"icy-genre:{text['genre']}",
        f"icy-url:{text['website']}",
        f"icy-pub:{1 if settings.public else 0}",
        f"icy-br:{effective.bitrate}",
        f"content-type:{content_type}",
    ]
    return (login + "\r\n").encode("utf-8"), ("\r\n".join(headers) + "\r\n\r\n").encode("utf-8")


def shoutcast_source_port(settings: StreamSettings) -> int:
    """SHOUTcast v1 sources connect to the listener port plus one."""
    return settings.port + 1


def metadata_request(
    settings: StreamSettings, password: str, title: str
) -> tuple[str, dict[str, str]]:
    """``(url, headers)`` that set the now-playing title."""
    scheme = "https" if settings.secure else "http"
    base = f"{scheme}://{settings.host}:{settings.port}"
    if settings.kind == "icecast":
        query = urlencode({"mount": settings.mount, "mode": "updinfo", "song": title})
        token = base64.b64encode(f"{settings.user}:{password}".encode()).decode()
        return f"{base}/admin/metadata?{query}", {"Authorization": f"Basic {token}"}
    query = urlencode({
        "mode": "updinfo",
        "song": title,
        "pass": password,
        "sid": settings.stream_id,
    })
    return f"{base}/admin.cgi?{query}", {}


def settings_to_dict(settings: StreamSettings) -> dict[str, Any]:
    from dataclasses import asdict

    return asdict(settings)


def settings_from_dict(data: dict[str, Any]) -> StreamSettings:
    """Saved settings back, a wrong-typed field read as its default (#4697).

    The file is hand-editable, so ``"port": "8000"``, ``"public": "yes"`` or a
    format nobody offers must cost that one field, never the load or a crash
    later in ``FORMATS[...]``. A source or destination row that cannot be read
    is skipped; the rest are kept.
    """
    # Every StreamSettings field has a default, so this is never None.
    known = _typed_fields(StreamSettings, data) or {}
    known["sources"] = tuple(
        StreamSource(**fields_)
        for row in _rows(data.get("sources"))
        if (fields_ := _typed_fields(StreamSource, row)) is not None
    )
    known["destinations"] = tuple(
        StreamDestination(**fields_)
        for row in _rows(data.get("destinations"))
        if (fields_ := _typed_fields(StreamDestination, row)) is not None
    )
    return StreamSettings(**known)


#: Fields whose value must be one of a fixed set, beyond being a string.
_CHOICES: dict[str, frozenset[str]] = {
    "kind": frozenset(("icecast", "shoutcast")),
    "format": frozenset(FORMATS),
    "archive_format": frozenset(("same", "flac", "wav", "mp3")),
}
_CONTROL = re.compile(r"[\x00-\x1f\x7f]+")


def _one_line(value: str) -> str:
    """*value* with CR, LF and other control characters made spaces (#4697).

    The show's name, genre and website go into SHOUTcast header lines, so a
    line break in one would end the header there and start another the
    presenter never wrote.
    """
    return _CONTROL.sub(" ", value).strip()


def _rows(value: object) -> list[dict[str, Any]]:
    """The dict rows of a saved list (``asdict`` keeps a tuple a tuple)."""
    if not isinstance(value, (list, tuple)):
        return []
    return [row for row in value if isinstance(row, dict)]


def _fits(default: object, value: object) -> bool:
    if isinstance(default, bool) or isinstance(value, bool):
        return isinstance(default, bool) and isinstance(value, bool)
    if isinstance(default, float):
        return isinstance(value, (int, float)) and math.isfinite(value)
    return type(value) is type(default)


def _typed_fields(cls: type, row: dict[str, Any]) -> dict[str, Any] | None:
    """The scalar fields of *row* that fit *cls*; None when a required one is bad."""
    kept: dict[str, Any] = {}
    for spec in dataclasses.fields(cls):
        if spec.default_factory is not dataclasses.MISSING:
            continue  # the nested rows, read by the caller
        required = spec.default is dataclasses.MISSING
        if spec.name not in row:
            if required:
                return None
            continue
        value = row[spec.name]
        fits = isinstance(value, str) if required else _fits(spec.default, value)
        if fits and spec.name in _CHOICES:
            fits = value in _CHOICES[spec.name]
        if fits:
            kept[spec.name] = value
        elif required:
            return None
    return kept
