"""One show, several servers: targets, the check across them, titles and the saved copy.

Studio and Capture send the same stream mix to every server the presenter
turned on, at once. Each server is a *target*: a whole :class:`StreamSettings`
for that one server (the show's name and listing are shared, the address,
login and sound are its own), so everything that already works on one server
-- validation, the Icecast output, the SHOUTcast login, the title request and
the password's Credential Manager name -- works on each without a second copy.

The main server is the settings' own fields; :class:`StreamDestination` rows
add more. The check is the one-server check for the main server plus, for
every other, a Stop for an unusable address or a missing password, a Stop for
the same server and mount twice, and a Warn when the total upload is large.

Titles: typed in the live window, or read from a text file another program
keeps up to date (the first line is the title). Every title sent is written,
with its time in the show, to a list beside the saved copy. Icecast takes a
new title for MP3 and AAC streams only; Ogg streams carry it inside the
stream, so those servers are told plainly rather than reported as updated.

wx-free and network-free.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from quill.core.demo_recording import Finding
from quill.core.streaming import (
    QUALITY_PRESETS,
    SAME_QUALITY,
    StreamDestination,
    StreamingError,
    StreamSettings,
    credential_name,
    preflight,
    summary,
    upload_kbps,
    validate,
)

__all__ = [
    "ARCHIVE_FORMATS",
    "MAX_TITLE",
    "SPLIT_CHOICES",
    "archive_codec",
    "archive_extension",
    "archive_name",
    "clean_title",
    "describe_target",
    "preflight_targets",
    "reader_name",
    "reader_state",
    "summary_targets",
    "read_title_file",
    "target_for",
    "targets",
    "title_log_line",
    "title_problem",
]

#: Saved-copy formats: key -> plain name. "same" keeps lossless FLAC, which is
#: what "same as the show" has always meant here (the stream is re-encoded).
ARCHIVE_FORMATS: dict[str, str] = {
    "same": "FLAC, the full sound (recommended)",
    "flac": "FLAC, the full sound",
    "wav": "WAV, the full sound, largest files",
    "mp3": "MP3, 320 kilobits a second, smallest files",
}
#: Minutes between saved-copy files; 0 keeps the whole show in one file.
SPLIT_CHOICES: tuple[int, ...] = (0, 15, 30, 60, 120)
#: Servers cut long titles; this keeps the cut at a word.
MAX_TITLE = 200


def target_for(settings: StreamSettings, destination: StreamDestination) -> StreamSettings:
    """The whole settings for one extra server: the show's, with its server and sound."""
    target = replace(
        settings,
        label=destination.label,
        kind=destination.kind,
        host=destination.host,
        port=destination.port,
        mount=destination.mount,
        stream_id=destination.stream_id,
        user=destination.user,
        secure=destination.secure,
        destinations=(),
    )
    if destination.quality != SAME_QUALITY:
        target = replace(
            target,
            quality=destination.quality if destination.quality in QUALITY_PRESETS else "custom",
            format=destination.format,
            bitrate=destination.bitrate,
            channels=destination.channels,
            sample_rate=destination.sample_rate,
        )
    return target


def targets(settings: StreamSettings) -> list[StreamSettings]:
    """Every server the show goes to: the main one first, then each turned-on extra."""
    main = replace(settings, destinations=())
    found = [main]
    found += [target_for(settings, d) for d in settings.destinations if d.on]
    return found


def describe_target(target: StreamSettings, index: int = 0) -> str:
    """How a server is named aloud: its own name, else its address."""
    if target.label.strip():
        return target.label.strip()
    where = target.mount if target.kind == "icecast" else f"stream {target.stream_id}"
    if not target.host:
        return "the main server" if index == 0 else f"server {index + 1}"
    return f"{target.host} {where}"


def _where(target: StreamSettings) -> tuple[str, int, str]:
    spot = target.mount.casefold() if target.kind == "icecast" else f"sid{target.stream_id}"
    return (target.host.strip().casefold(), target.port, spot)


def preflight_targets(
    settings: StreamSettings,
    passwords: Mapping[str, str],
    *,
    measured_kbps: int = 0,
) -> list[Finding]:
    """The check before going live, across every server (MX-166 for each).

    ``passwords`` maps :func:`credential_name` to the password typed or stored.
    """
    every = targets(settings)
    main = every[0]
    findings = preflight(main, password=passwords.get(credential_name(main), ""), measured_kbps=0)
    if len(every) > 1:
        # With several servers, say which one a server problem belongs to.
        main_name = describe_target(main, 0)
        findings = [
            Finding(f.severity, f"{main_name}: {f.text}")
            if f.text.startswith(("Type the server", "No password", "The port", "An Icecast"))
            else f
            for f in findings
        ]
    seen = {_where(main): describe_target(main, 0)}
    for index, target in enumerate(every[1:], start=1):
        name = describe_target(target, index)
        try:
            validate(target)
        except StreamingError as error:
            findings.append(Finding("Stop", f"{name}: {error.args[0]}"))
        if not passwords.get(credential_name(target), ""):
            findings.append(Finding("Stop", f"{name}: no password is stored for this server."))
        place = _where(target)
        if place in seen:
            findings.append(
                Finding(
                    "Stop",
                    f"{name} is the same server and mount as {seen[place]}. "
                    "Change one, or turn one off.",
                )
            )
        seen.setdefault(place, name)
        problem = title_problem(target)
        if problem and (settings.title_file or settings.title_log):
            findings.append(Finding("Warn", f"{name}: {problem}"))
    total = sum(upload_kbps(target) for target in every)
    if len(every) > 1:
        if measured_kbps and total > measured_kbps * 0.7:
            findings.append(
                Finding(
                    "Warn",
                    f"All {len(every)} servers together need about {total} kilobits a second; "
                    f"the connection measured about {measured_kbps}. Turn one off or choose "
                    "a lower quality.",
                )
            )
        elif total >= 1000:
            findings.append(
                Finding(
                    "Warn",
                    f"All {len(every)} servers together send about {total} kilobits a second. "
                    "A slow upload will make every one of them drop sound.",
                )
            )
    main_problem = title_problem(main)
    if main_problem and settings.title_file:
        findings.append(Finding("Warn", main_problem))
    if settings.title_file and not Path(settings.title_file).is_file():
        findings.append(
            Finding(
                "Warn",
                "The now-playing file does not exist yet. Titles start when it appears.",
            )
        )
    return findings


def title_problem(target: StreamSettings) -> str:
    """``""`` when a new title can be sent to this server, else the plain reason."""
    effective = target.effective
    if target.kind == "icecast" and effective.format not in ("mp3", "aac"):
        return (
            "Icecast takes a new title only for MP3 and AAC streams, so listeners "
            "keep the show's name."
        )
    return ""


def clean_title(text: str) -> str:
    """One line, no control characters, cut at a word under :data:`MAX_TITLE`."""
    line = " ".join("".join(ch if ch.isprintable() else " " for ch in text).split())
    if len(line) <= MAX_TITLE:
        return line
    cut = line[:MAX_TITLE].rsplit(" ", 1)[0]
    return (cut or line[:MAX_TITLE]).rstrip(" ,;:-") + "..."


def read_title_file(path: str | Path) -> str:
    """The now-playing file's first non-empty line, cleaned; ``""`` if none or unreadable."""
    try:
        raw = Path(path).read_bytes()[:16384]
    except OSError:
        return ""
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = raw.decode("utf-8", "replace")
    for line in text.splitlines():
        cleaned = clean_title(line)
        if cleaned:
            return cleaned
    return ""


def title_log_line(elapsed: float, title: str) -> str:
    """``00:12:34  Title`` -- the show's clock, so the list lines up with the saved copy."""
    seconds = max(0, int(elapsed))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}  {title}"


def archive_extension(settings: StreamSettings) -> str:
    return {"wav": ".wav", "mp3": ".mp3"}.get(settings.archive_format, ".flac")


def archive_codec(settings: StreamSettings) -> list[str]:
    """FFmpeg codec arguments for the saved copy."""
    if settings.archive_format == "wav":
        return ["-c:a", "pcm_s16le"]
    if settings.archive_format == "mp3":
        return ["-c:a", "libmp3lame", "-b:a", "320k"]
    return ["-c:a", "flac"]


def archive_name(settings: StreamSettings, when: datetime, *, app: str = "Show") -> str:
    """The saved copy's file name; split copies get a part number from FFmpeg."""
    show = "".join(ch for ch in (settings.title or settings.name) if ch not in '<>:"/\\|?*').strip()
    stem = f"{app} - {show or 'Live'} - {when:%Y-%m-%d %H%M%S}"
    if settings.archive_split_minutes:
        stem += " part %03d"
    return stem + archive_extension(settings)


#: How a screen reader's executable is said.
READER_NAMES = {"nvda.exe": "NVDA", "jfw.exe": "JAWS", "narrator.exe": "Narrator"}


def reader_name(exe: str) -> str:
    return READER_NAMES.get(exe.lower(), exe.removesuffix(".exe"))


def reader_state(settings: StreamSettings, readers: Sequence[str]) -> str:
    """Whether listeners can hear a screen reader, state first (drop.md G8).

    *readers* are the executables running now, the one system sound leaves
    out first. Only one can be left out of system sound, so while another
    runs, system sound stays silent for listeners (the reader guard).
    """
    on = settings.enabled()
    if any(s.is_screen_reader for s in on):
        return "Screen reader: in the stream; listeners hear everything it says."
    if not readers:
        return "Screen reader: none running now; one that starts later is kept out too."
    if not any(s.source_id == "system" for s in on):
        return "Screen reader: kept out."
    first, others = reader_name(readers[0]), [reader_name(r) for r in readers[1:]]
    if not others:
        return f"Screen reader: kept out; system sound leaves out {first}."
    names = " and ".join(others)
    verb = "runs" if len(others) == 1 else "run"
    return (
        f"Screen reader: kept out; system sound leaves out {first}, and stays silent "
        f"for listeners while {names} also {verb}."
    )


def summary_targets(
    settings: StreamSettings, findings: list[Finding], *, readers: Sequence[str] | None = None
) -> str:
    """The check's result: the one-server summary, then every other server and the extras.

    With one server and no new choices it is exactly :func:`summary`, so what a
    listener of the old wording hears is unchanged. With *readers* (the screen
    readers running now), the screen reader's state follows the first line.
    """
    text = summary(targets(settings)[0], findings)
    lines = text.split(chr(10))
    if readers is not None:
        lines.insert(1, reader_state(settings, readers))
        text = chr(10).join(lines)
    extra = []
    every = targets(settings)
    for index, target in enumerate(every[1:], start=1):
        effective = target.effective
        where = (
            f"{target.host}:{target.port}{target.mount}"
            if target.kind == "icecast"
            else f"{target.host}:{target.port}, stream {target.stream_id}"
        )
        kind = "Icecast" if target.kind == "icecast" else "SHOUTcast"
        secure = ", secure" if target.secure else ""
        extra.append(
            f"Also live on {describe_target(target, index)}: {kind} at {where}{secure}, "
            f"{effective.format.upper()} at {effective.bitrate} kilobits a second."
        )
    off = [d for d in settings.destinations if not d.on]
    if off:
        names = ", ".join(d.label or d.host or "an unnamed server" for d in off)
        extra.append(f"Turned off for this show: {names}.")
    if settings.archive and (settings.archive_format != "same" or settings.archive_split_minutes):
        what = ARCHIVE_FORMATS.get(settings.archive_format, ARCHIVE_FORMATS["same"]).split(",")[0]
        split = (
            f", a new file every {settings.archive_split_minutes} minutes"
            if settings.archive_split_minutes
            else ""
        )
        extra.append(f"Saved copy as {what}{split}.")
    if settings.title_file:
        extra.append(f"Titles from the now-playing file {Path(settings.title_file).name}.")
    if settings.archive and settings.title_log:
        extra.append("Every title is listed, with its time, beside the saved copy.")
    if not extra:
        return text
    return chr(10).join([lines[0], *extra, *lines[1:]])
