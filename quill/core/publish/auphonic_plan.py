"""Quill Converter's Auphonic work: what may be sent, how, and what is remembered.

The planning half of Process with Auphonic
(``docs/planning/QUILL-Converter-Auphonic-Integration-PRD.md``): which queued
files are eligible and why the others are not, the choices a person makes
(separate productions or one multitrack production, a preset, Quick cleanup,
an output format), the JSON body those choices become, the one confirmation
text that names everything before anything is uploaded, and the minimal record
of a production Auphonic has accepted, so it can be resumed after the app
closes. The lifecycle that acts on a plan is :mod:`quill.core.publish.auphonic_run`.

Nothing here touches the network or wx. Pure apart from reading file sizes and
the small pending-work file.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field
from pathlib import Path

from quill.core.publish import auphonic_options as options
from quill.core.publish import auphonic_video as video
from quill.core.publish.auphonic import OUTPUT_FORMATS
from quill.core.publish.auphonic_fields import FieldPlan
from quill.core.publish.auphonic_options import CustomProcessing
from quill.core.publish.auphonic_programme import ProgrammeInfo
from quill.core.publish.auphonic_sync import speaker_line
from quill.core.publish.auphonic_tracks import (
    AuphonicTrackSettingsError,
    MultitrackPlan,
    TrackSettings,
)

#: The sound files Auphonic takes as input and QUILL can name with confidence.
#: Everything else in the Converter's queue is skipped and named before the
#: confirmation, with a suggestion to convert it to WAV or FLAC first.
ACCEPTED_EXTENSIONS: frozenset[str] = frozenset({
    ".mp3",
    ".wav",
    ".flac",
    ".ogg",
    ".oga",
    ".opus",
    ".m4a",
    ".m4b",
    ".aac",
    ".aif",
    ".aiff",
})
#: Auphonic mixes a multitrack production from at least two tracks.
MIN_TRACKS = 2

#: Every output format's words, the video output's among them.
_OUTPUT_LABELS: dict[str, str] = {**OUTPUT_FORMATS, video.VIDEO_FORMAT: video.VIDEO_FORMAT_LABEL}

SEPARATE = "separate"
MULTITRACK = "multitrack"
#: Processing modes: the preset as it is, Quick cleanup's three switches, or
#: Custom processing's own values (post-MVP, auphonic_options).
USE_PRESET = "preset"
QUICK_CLEANUP = "cleanup"
CUSTOM = "custom"
#: The preset with some fields taken over one by one (#2200 PR 5, auphonic_fields).
FIELDS = "fields"
#: Upload field names a multitrack track id may never take.
_RESERVED_FIELDS = frozenset({"input_file", options.COVER_FIELD})

#: The pending-work file in the Converter's data folder.
PENDING_FILE = "auphonic_pending.json"
PENDING_SCHEMA = 1


@dataclass(frozen=True, slots=True)
class AuphonicChoices:
    """What the Process with Auphonic window says."""

    mode: str = SEPARATE
    preset_uuid: str = ""  # "" is the account's default preset
    preset_label: str = ""
    processing: str = USE_PRESET
    denoise: bool = False
    output_format: str = ""  # "" keeps the preset's outputs
    title: str = ""  # the multitrack production's title
    # Post-MVP (PRD section 14): custom processing, metadata and more results.
    custom: CustomProcessing = CustomProcessing()
    artist: str = ""  # "" keeps each source's own
    album: str = ""
    cover: str = ""  # a JPEG or PNG path, uploaded with each production
    chapters: tuple[tuple[float, str], ...] | None = None  # None keeps the source's
    second_format: str = ""
    transcript: bool = False
    language: str = "en"
    #: Generated chapters and show notes (paying Auphonic accounts only).
    shownotes: bool = False
    #: The multitrack editor's work (#2200): the tracks' files in order, and each
    #: one's name and settings. ``None`` is the default, one track per queued file.
    tracks: MultitrackPlan | None = None
    track_files: tuple[Path, ...] = ()
    #: A multitrack production's processed tracks as one zip ("flac.zip" or
    #: "wav.zip"), unpacked beside the final mix; "" asks for none (#2200 PR 4).
    tracks_zip: str = ""
    #: The fields set one by one over the preset; used when ``processing`` is ``FIELDS``.
    fields: FieldPlan = FieldPlan()
    #: Short and long description, episode number and website (#2182). With ``artist``
    #: (the author) and ``album`` (the series) these are the programme information:
    #: session-only, never stored in settings or a preset.
    programme: ProgrammeInfo = ProgrammeInfo()
    #: List only the presets the person saved (Accessible Auphonic's "show only my
    #: presets"); remembered between runs in the Converter's settings.
    only_mine: bool = False
    #: The queued files that are videos, with their sizes and lengths. A video is
    #: uploaded whole, picture and sound (auphonic_video); not a choice, a fact
    #: about the queue that the confirmation and the run both need.
    videos: tuple[video.VideoInput, ...] = ()


@dataclass(frozen=True, slots=True)
class Skipped:
    """A queued item that will not be sent, and the reason in words."""

    path: Path
    reason: str


@dataclass(frozen=True, slots=True)
class SourceDetails:
    """What a separate production passes through from its source file."""

    title: str = ""
    artist: str = ""
    album: str = ""
    chapters: tuple[tuple[float, str], ...] = ()
    #: Set when the file is a video (it has a picture): its size and length.
    video_input: video.VideoInput | None = None


@dataclass(slots=True)
class PendingProduction:
    """The minimum kept about a production Auphonic has accepted.

    Never the token, never the media: the production's id, how it was sent,
    the names to report, the preset's label, and where its results go.
    """

    uuid: str
    mode: str
    title: str
    inputs: list[str]
    preset_label: str
    out_dir: str
    started: str = field(default_factory=lambda: time.strftime("%Y-%m-%d %H:%M"))
    #: The programme information it was sent with, in plain lines (#2182); the
    #: history keeps it so a past production shows what it carried.
    programme: list[str] = field(default_factory=list)
    #: ``audio`` or ``video``: what was uploaded, so a resumed video production
    #: still saves its video result.
    kind: str = video.AUDIO

    def describe(self) -> str:
        count = len(self.inputs)
        what = "multitrack production" if self.mode == MULTITRACK else "production"
        if self.kind == video.VIDEO:
            what = f"video {what}"
        files = f"{count} file" if count == 1 else f"{count} files"
        return f"{self.title}: {what} of {files}, sent {self.started}, saves to {self.out_dir}"


# -- eligibility ----------------------------------------------------------------


def check_inputs(
    paths: Iterable[Path],
    *,
    has_video: Callable[[Path], bool] | None = None,
    videos: bool = False,
) -> tuple[list[Path], list[Skipped]]:
    """Split *paths* into the files that may be sent and the ones that may not.

    Order is kept (it is the multitrack track order) and a repeated file is
    sent once. With *videos*, a video file Auphonic takes is eligible too (it is
    uploaded whole, auphonic_video); without it -- a multitrack track -- every
    video is refused, and *has_video* answers whether a sound file carries a
    moving picture (a cover image is not one; skipped when it cannot be asked).
    A file over the upload limit is refused either way.
    """
    from quill.core.audio.formats import VIDEO_EXTENSIONS

    eligible: list[Path] = []
    skipped: list[Skipped] = []
    seen: set[Path] = set()
    for path in paths:
        if path in seen:
            continue
        seen.add(path)
        suffix = path.suffix.lower()
        if path.is_dir():
            reason = "it is a folder; add the sound files themselves"
        elif not path.is_file():
            reason = "the file is no longer there"
        elif suffix in VIDEO_EXTENSIONS and not videos:
            reason = "it is a video file, and only sound files can be tracks"
        elif suffix in VIDEO_EXTENSIONS and suffix not in video.VIDEO_INPUT_EXTENSIONS:
            reason = f"this does not send {suffix} video; convert it to MP4 first"
        elif suffix not in ACCEPTED_EXTENSIONS and suffix not in VIDEO_EXTENSIONS:
            kind = f"{suffix} files" if suffix else "files without an extension"
            reason = f"this does not send {kind}; convert it to WAV or FLAC first"
        elif _size(path) == 0:
            reason = "the file is empty"
        elif video.too_large(_size(path)):
            reason = video.too_large(_size(path))
        elif not _readable(path):
            reason = "the file could not be read"
        elif not videos and has_video is not None and has_video(path):
            reason = "it holds a video picture, and only sound files can be tracks"
        else:
            eligible.append(path)
            continue
        skipped.append(Skipped(path, reason))
    return eligible, skipped


def _size(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0


def _readable(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            handle.read(1)
    except OSError:
        return False
    return True


def problem(choices: AuphonicChoices, eligible: list[Path]) -> str:
    """Why these choices cannot be sent, in words; ``""`` when they can."""
    if not eligible:
        return "None of the queued files can be sent to Auphonic."
    multitrack = choices.mode == MULTITRACK
    files = list(choices.track_files) or eligible if multitrack else eligible
    if clash := video.problem(multitrack, choices.output_format, choices.videos, files):
        return clash
    if choices.mode == MULTITRACK:
        sendable = list(choices.track_files) or eligible
        if len(sendable) < MIN_TRACKS:
            return (
                f"A multitrack production needs at least {MIN_TRACKS} sound files, one per "
                f"track, and only {len(sendable)} can be sent."
            )
        if not choices.title.strip():
            return "Give the multitrack production a title."
        if choices.tracks is not None:
            if choices.tracks.problems():
                return choices.tracks.problems()[0]
            if tracks_choose_settings(choices.tracks) and choices.processing != USE_PRESET:
                return (
                    "Per-track settings cannot be combined with Quick cleanup or Custom "
                    "processing. Set Processing to use the preset's settings, or clear the "
                    "track settings in Multitrack Tracks."
                )
    if choices.output_format and choices.output_format not in _OUTPUT_LABELS:
        return "Choose an output format from the list."
    if choices.processing == CUSTOM and choices.custom.problem():
        return choices.custom.problem()
    if choices.processing == FIELDS and choices.fields.problems():
        return choices.fields.problems()[0]
    if choices.programme.problem():
        return choices.programme.problem()
    return options.extras_problem(
        output_format=choices.output_format,
        second_format=choices.second_format,
        transcript=choices.transcript,
        language=choices.language,
        cover=choices.cover,
        chapters_edited=choices.chapters is not None,
        productions=1 if choices.mode == MULTITRACK else len(eligible),
        shownotes=choices.shownotes,
        tracks=choices.tracks_zip if choices.mode == MULTITRACK else "",
    )


# -- what is sent -----------------------------------------------------------------


def track_ids(paths: list[Path]) -> list[str]:
    """One track name per file: its name without the extension, made unique.

    The name is also the upload's form-field name, so quotes and line breaks
    are taken out.
    """
    ids: list[str] = []
    for path in paths:
        base = re.sub(r'[\r\n"\\]', " ", path.stem).strip() or "Track"
        if base.lower() in _RESERVED_FIELDS:
            base = f"{base} track"  # never the cover's or a single file's field
        name, number = base, 2
        while name in ids:
            name, number = f"{base} ({number})", number + 1
        ids.append(name)
    return ids


def tracks_choose_settings(plan: MultitrackPlan | None) -> bool:
    """Whether *plan* chooses anything beyond the tracks' names and order."""
    if plan is None:
        return False
    empty = TrackSettings()
    return bool(plan.master.algorithms()) or any(t.settings != empty for t in plan.tracks)


def _clock(seconds: float) -> str:
    whole = max(0.0, seconds)
    hours, rest = divmod(whole, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{int(hours):02d}:{int(minutes):02d}:{secs:06.3f}"


def production_body(
    choices: AuphonicChoices,
    *,
    title: str,
    details: SourceDetails | None = None,
    tracks: list[str] | None = None,
    track_plan: MultitrackPlan | None = None,
) -> dict[str, object]:
    """The JSON API body for one production.

    With a *track_plan* (a multitrack production's per-track and final-mix
    settings, :mod:`quill.core.publish.auphonic_tracks`) the plan supplies every
    track's algorithms and the final mix's; it may not be combined with Quick
    cleanup or Custom processing, since one of the two would be dropped.

    A separate production carries its source's title, artist, album and
    chapter marks (*details*); a multitrack production carries only its title,
    because tags from separate tracks are never merged. An artist, album or
    chapter list the person typed (post-MVP) replaces the source's, in either
    mode, since that merges nobody's tracks.
    """
    metadata: dict[str, str] = {"title": title}
    body: dict[str, object] = {"metadata": metadata}
    if choices.preset_uuid:
        body["preset"] = choices.preset_uuid
    source = details if details is not None and tracks is None else SourceDetails()
    for key, typed, found in (
        ("artist", choices.artist.strip(), source.artist),
        ("album", choices.album.strip(), source.album),
    ):
        if typed or found:
            metadata[key] = typed or found
    metadata.update(choices.programme.metadata())
    chapters = choices.chapters if choices.chapters is not None else source.chapters
    if chapters:
        body["chapters"] = [{"start": _clock(start), "title": name} for start, name in chapters]
    if track_plan is not None:
        if tracks is None or track_plan.ids != tracks:
            raise AuphonicTrackSettingsError(
                "The per-track settings are for different tracks than the ones being sent."
            )
        if choices.processing != USE_PRESET:
            raise AuphonicTrackSettingsError(
                "Per-track settings cannot be combined with Quick cleanup or Custom processing."
            )
    master: dict[str, object] = {}
    per_track: dict[str, object] = {}
    if choices.processing == CUSTOM:
        master, per_track = choices.custom.algorithms(multitrack=tracks is not None)
    elif choices.processing == FIELDS:
        master, per_track = choices.fields.algorithms(multitrack=tracks is not None)
    cleanup = choices.processing == QUICK_CLEANUP
    if tracks is None:
        if cleanup:
            body["algorithms"] = {
                "filtering": True,
                "leveler": True,
                "normloudness": True,
                "denoise": bool(choices.denoise),
            }
    else:
        body["is_multitrack"] = True
        if track_plan is not None:
            body["multi_input_files"] = track_plan.entries()
            master = track_plan.master_algorithms()
        else:
            entries: list[dict[str, object]] = []
            for track in tracks:
                entry: dict[str, object] = {"type": "multitrack", "id": track}
                if cleanup:
                    entry["algorithms"] = {"filtering": True, "denoise": bool(choices.denoise)}
                elif per_track:
                    entry["algorithms"] = dict(per_track)
                entries.append(entry)
            body["multi_input_files"] = entries
            if cleanup:
                body["algorithms"] = {"leveler": True, "normloudness": True}
    if master:
        body["algorithms"] = master
    files = options.outputs(
        choices.output_format,
        choices.second_format,
        choices.transcript,
        chapters=choices.shownotes and choices.transcript,
        tracks=choices.tracks_zip if tracks is not None else "",
    )
    if files:
        body["output_files"] = files
    if choices.transcript:
        body["speech_recognition"] = options.speech_recognition(
            choices.language, shownotes=choices.shownotes
        )
    return body


def uploads_for(choices: AuphonicChoices, audio: list[tuple[str, Path]]) -> list[tuple[str, Path]]:
    """The files one production uploads: its sound, then the cover when there is one."""
    return [*audio, (options.COVER_FIELD, Path(choices.cover))] if choices.cover else audio


def folder_name(name: str) -> str:
    """*name* as one safe folder name (never a path, never empty)."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", name)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(". ")
    return cleaned[:120] or "Auphonic"


def result_folder(dest: Path, name: str) -> Path:
    """Where one production's results go: a folder named *name* inside *dest*."""
    return dest / folder_name(name)


# -- the confirmation -----------------------------------------------------------------


def describe_processing(choices: AuphonicChoices) -> str:
    """The processing, noise and format choices in one plain sentence."""
    if choices.processing == QUICK_CLEANUP:
        noise = "background noise reduced" if choices.denoise else "background noise left as it is"
        processing = (
            "Quick cleanup, which replaces the preset's own processing: filtering, "
            f"even levels and standard loudness, {noise}"
        )
    elif choices.processing == CUSTOM:
        processing = choices.custom.describe()
    elif choices.processing == FIELDS:
        processing = choices.fields.summary()
    else:
        processing = "the preset's own processing, unchanged"
    if choices.output_format:
        label = _OUTPUT_LABELS.get(choices.output_format, choices.output_format)
        if choices.second_format:
            label += " and " + _OUTPUT_LABELS.get(choices.second_format, choices.second_format)
        output = f"saved as {label} instead of the preset's outputs"
        if choices.tracks_zip and choices.mode == MULTITRACK:
            kind = options.TRACK_FILES_LABELS.get(choices.tracks_zip, choices.tracks_zip)
            output += f", and every processed track as a separate {kind} file"
        if choices.transcript:
            language = options.language_label(choices.language)
            output += f", with captions and a transcript in {language}"
            if choices.shownotes:
                output += (
                    ", and generated chapters and show notes (a paying Auphonic "
                    "account only; a free one may refuse the production)"
                )
    else:
        output = "saved in the formats the preset chooses"
    return f"Processing: {processing}. Results: {output}."


def confirmation_text(
    choices: AuphonicChoices,
    eligible: list[Path],
    skipped: list[Skipped],
    dest: Path,
    *,
    account: str = "",
    track_plan: MultitrackPlan | None = None,
    warnings: Iterable[str] = (),
) -> str:
    """Everything that will happen, before anything is uploaded.

    *warnings* are sentences about things that may not work as hoped (a track
    too short for Sync Tracks); they come first, so they are the first thing read.
    """
    preset = choices.preset_label or "your account's default preset"
    count = len(eligible)
    lines = [
        "These files will be uploaded to Auphonic, an online service, and processed "
        "using your own Auphonic account and its credits"
        + (f" ({account})." if account else ".")
        + " Auphonic's own terms decide how long it keeps them.",
        "",
    ]
    lines += video.consent_lines(choices.videos, eligible, choices.output_format)
    heads_up = [text for text in warnings if text]
    if heads_up:
        lines += ["Before you send:", *[f"  {text}" for text in heads_up], ""]
    if choices.mode == MULTITRACK:
        lines.append(
            f"One multitrack production called {choices.title.strip()}, "
            f"with {count} tracks in this order:"
        )
        if track_plan is not None:
            lines += track_plan.describe()
        else:
            names = choices.tracks.ids if choices.tracks is not None else track_ids(eligible)
            lines += [f"  Track {n}: {name}" for n, name in enumerate(names, 1)]
        folder = result_folder(dest, choices.title.strip())
        where = f"The final mix is saved in {folder}."
        if choices.tracks_zip:
            where += " The processed tracks are unpacked into a new folder beside it."
        speakers = speaker_line(choices.tracks.ids if choices.tracks else track_ids(eligible))
        if choices.transcript and speakers:
            lines.append(speakers)
    else:
        noun = "production" if count == 1 else "productions"
        lines.append(f"{count} separate {noun}, one for each file, sent one at a time:")
        lines += [f"  {path.name}" for path in eligible]
        where = f"Each file's results are saved in a folder named after it, inside {dest}."
    lines += ["", f"Preset: {preset}.", describe_processing(choices), *describe_details(choices)]
    lines.append(where)
    lines.append("Your original files are not changed, and no existing file is replaced.")
    if skipped:
        lines += ["", f"Not sent ({len(skipped)}):"]
        lines += [f"  {item.path.name}: {item.reason}." for item in skipped]
    return "\n".join(lines)


def describe_details(choices: AuphonicChoices) -> list[str]:
    """The typed tags, cover and chapter marks, one plain line each."""
    lines: list[str] = []
    typed = [
        f"{key} {value.strip()}"
        for key, value in (("artist", choices.artist), ("album", choices.album))
        if value.strip()
    ]
    if typed:
        lines.append("Tags you typed, replacing the files' own: " + ", ".join(typed) + ".")
    extra = choices.programme.describe()
    if extra:
        lines.append("Programme information: " + "; ".join(extra) + ".")
    if choices.cover:
        lines.append(f"Cover image uploaded with each production: {Path(choices.cover).name}.")
    if choices.chapters is not None:
        count = len(choices.chapters)
        lines.append(
            f"Chapter marks: the {count} you edited."
            if count
            else "Chapter marks: none; the file's own are left out."
        )
    return lines


# -- pending work ------------------------------------------------------------------------


def pending_path(data_dir: Path | None = None) -> Path:
    if data_dir is None:
        from quill.core.paths import app_data_dir

        data_dir = app_data_dir()
    return data_dir / "converter" / PENDING_FILE


def load_pending(path: Path) -> list[PendingProduction]:
    """The productions waiting to be fetched (read forgivingly; never the network)."""
    from quill.core.storage import read_json

    data = read_json(path, {})
    rows = data.get("pending") if isinstance(data, dict) else None
    records: list[PendingProduction] = []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict) or not isinstance(row.get("uuid"), str):
            continue
        inputs = row.get("inputs")
        prog = row.get("programme")
        records.append(
            PendingProduction(
                uuid=str(row["uuid"]),
                mode=str(row.get("mode", SEPARATE)),
                title=str(row.get("title", "")),
                inputs=[str(x) for x in inputs] if isinstance(inputs, list) else [],
                preset_label=str(row.get("preset_label", "")),
                out_dir=str(row.get("out_dir", "")),
                started=str(row.get("started", "")),
                programme=[str(x) for x in prog] if isinstance(prog, list) else [],
                kind=video.VIDEO if row.get("kind") == video.VIDEO else video.AUDIO,
            )
        )
    return records


def save_pending(path: Path, records: list[PendingProduction]) -> None:
    """Write the pending list atomically; with nothing pending, remove the file."""
    from quill.core.storage import write_json_atomic

    if not records:
        path.unlink(missing_ok=True)
        return
    write_json_atomic(
        path, {"schema": PENDING_SCHEMA, "pending": [asdict(record) for record in records]}
    )


def add_pending(path: Path, record: PendingProduction) -> None:
    records = [r for r in load_pending(path) if r.uuid != record.uuid]
    save_pending(path, [*records, record])


def remove_pending(path: Path, production_uuid: str) -> None:
    records = load_pending(path)
    kept = [r for r in records if r.uuid != production_uuid]
    if len(kept) != len(records):
        save_pending(path, kept)


def programme_lines(choices: AuphonicChoices) -> list[str]:
    """Every programme fact typed for a production, one plain line each (for the history)."""
    lines = [
        f"{label}: {value.strip()}"
        for label, value in (("Author", choices.artist), ("Series or album", choices.album))
        if value.strip()
    ]
    return [*lines, *choices.programme.describe()]
