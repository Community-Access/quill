"""A local, offline multitrack mixdown: the multitrack plan as an ffmpeg graph (#2200).

Pure and wx-free: this module only *builds text*. It takes the very same
:class:`~quill.core.publish.auphonic_tracks.MultitrackPlan` the Auphonic
multitrack editor edits -- per-track role, gain, compression, leveler strength,
pan, start offset, noise and hum settings, and the final mix's loudness target,
peak ceiling, normalization and dual mono -- and turns it into an ffmpeg
``-filter_complex`` graph and argument lists (never a shell string). Running
them is :mod:`quill.core.audio.multitrack_mix_run`.

**This is not Auphonic.** Auphonic's levelers, noise reduction, speech/music
classifier and loudness processing are its own algorithms; ffmpeg has nothing
identical. This mixdown does what ffmpeg honestly can, says plainly what it does
and what it leaves out (:func:`what_it_does`, :func:`graph_notes`), and the
Converter dialog and the user guide both say it is *not Auphonic's result*. Its
reasons to exist are that it needs no account, no upload and no credit, and it
works with no network at all.

How each setting is honoured:

==========================  ====================================================
Setting                     Local filter
==========================  ====================================================
role foreground / auto      the main sound; auto is treated as foreground
role background             ``volume`` by the track gain plus the background gain
role ducking                ``sidechaincompress`` keyed by the foreground tracks
role unchanged              no processing at all except the start offset
gain                        ``volume``
compressor                  ``acompressor`` (the same three levels as Cast)
leveler strength            ``dynaudnorm`` (maximum gain follows the strength)
pan                         ``pan`` (the sound is placed, linearly)
voice filtering             ``highpass`` (the cleverer methods are not local)
denoise                     ``afftdn`` (amount in decibels)
hum frequency               ``bandreject`` at the frequency and two harmonics
start offset                ``adelay``
mix                         ``amix`` (inputs add; nothing is divided by the count)
loudness target             ``loudnorm`` in two passes (measure, then apply)
peak ceiling                ``loudnorm`` true peak, else ``alimiter``
dual mono                   both channels made identical
==========================  ====================================================
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from quill.core.audio.compressor_levels import COMPRESSION_LEVELS
from quill.core.error_codes import CodedError
from quill.core.publish.auphonic_tracks import MultitrackPlan, TrackPlan

#: ffmpeg's command line is limited on Windows; this many tracks is far past any mix.
MAX_TRACKS = 32
SAMPLE_RATE = 48000
#: Used when "normalize" is on and no target was picked: a podcast's usual loudness.
DEFAULT_LOUDNESS = -16
#: ``99`` is Auphonic's "automatic" peak limit.
DEFAULT_TRUE_PEAK = -1.0
_HIGHPASS_HZ = 80
_FOREGROUND_ROLES = frozenset({"auto", "foreground"})
_BACKGROUND_DEFAULT_FADE_MS = 500

NOT_AUPHONIC = (
    "This is a local mix made with ffmpeg on this computer. It is not Auphonic's result: "
    "Auphonic's own levelers, noise reduction and loudness processing are not available "
    "offline, so the same settings sound different here. Nothing is sent anywhere and no "
    "credit is used."
)


class LocalMixError(CodedError):
    """A local mixdown was asked to build or run something it cannot."""

    code = "QUILL-AUDIO-MIX-LOCAL"


@dataclass(frozen=True, slots=True)
class OutputFormat:
    """One choice of result file."""

    key: str
    label: str
    extension: str
    codec: tuple[str, ...]


OUTPUT_FORMATS: tuple[OutputFormat, ...] = (
    OutputFormat("wav", "WAV, 24-bit (largest, nothing lost)", ".wav", ("-c:a", "pcm_s24le")),
    OutputFormat("flac", "FLAC (nothing lost, smaller)", ".flac", ("-c:a", "flac")),
    OutputFormat("mp3", "MP3, 192 kbps (smallest)", ".mp3", ("-c:a", "libmp3lame", "-b:a", "192k")),
)
DEFAULT_FORMAT = "wav"


def output_format(key: str) -> OutputFormat:
    """The format for *key*; an unknown key is a :class:`LocalMixError`, never a guess."""
    for item in OUTPUT_FORMATS:
        if item.key == key:
            return item
    raise LocalMixError(f"Unknown output format {key!r}.")


@dataclass(frozen=True, slots=True)
class MixOptions:
    """Choices that belong to this computer's mix, not to the Auphonic plan."""

    format: str = DEFAULT_FORMAT
    #: Also write every processed track as its own 24-bit WAV (kept aligned).
    export_tracks: bool = False


@dataclass(frozen=True, slots=True)
class Graph:
    """A built filter graph, the label of its last output, and what it left out."""

    text: str
    out_label: str
    notes: tuple[str, ...] = ()
    #: The loudness this graph asks ``loudnorm`` for (target, ceiling), or ``None``.
    loudness: tuple[float, float] | None = None
    #: The graph up to (not including) the loudness step: for the measuring pass.
    pre_loudness_label: str = "mix"


def _num(value: float) -> str:
    return f"{value:.4g}" if not float(value).is_integer() else str(int(value))


def _pan_gains(pan: str) -> tuple[float, float]:
    """Left and right linear gains for ``L50``/``C``/``R25``: the far side is lowered."""
    if pan == "C":
        return 1.0, 1.0
    amount = int(pan[1:]) / 100.0
    return (1.0, round(1.0 - amount, 4)) if pan[0] == "L" else (round(1.0 - amount, 4), 1.0)


def role_of(track: TrackPlan) -> str:
    return track.settings.role or "auto"


def local_problems(plan: MultitrackPlan) -> list[str]:
    """Why this plan cannot be mixed here, one sentence each; ``[]`` when it can.

    The plan's own problems come first (the same ones that stop an upload), then
    the ones only a local mix has.
    """
    found = list(plan.problems())
    if len(plan.tracks) > MAX_TRACKS:
        found.append(f"A local mix takes at most {MAX_TRACKS} tracks.")
    roles = [role_of(t) for t in plan.tracks]
    if "ducking" in roles and not any(r in _FOREGROUND_ROLES for r in roles):
        found.append(
            "A ducking track is lowered while another track speaks, so the mix needs "
            "at least one foreground track."
        )
    return found


def track_filters(track: TrackPlan) -> tuple[list[str], list[str]]:
    """The filters for one track, in order, and the notes for what could not be done.

    The chain always starts by bringing the file to 48 kilohertz and a known
    channel layout, so tracks of different kinds can be added together.
    """
    s = track.settings
    notes: list[str] = []
    out = [f"aresample={SAMPLE_RATE}"]
    if s.pan is not None and s.pan != "C":
        left, right = _pan_gains(s.pan)
        out.append("aformat=channel_layouts=mono")
        out.append(f"pan=stereo|c0={_num(left)}*c0|c1={_num(right)}*c0")
    else:
        out.append("aformat=channel_layouts=stereo")
    role = role_of(track)
    if role != "unchanged":
        if s.filtering:
            out.append(f"highpass=f={_HIGHPASS_HZ}")
            if s.filter_method not in (None, "hipfilter"):
                notes.append(
                    "Voice AutoEQ, bandwidth extension and Studio Voice are Auphonic's own; "
                    f"a plain {_HIGHPASS_HZ} hertz high-pass filter is used instead."
                )
        if s.denoise:
            amount = s.denoise_amount
            reduction = 12 if not amount else min(float(amount), 40.0)
            out.append(f"afftdn=nr={_num(reduction)}:nf=-40")
            if s.denoise_method == "speech_isolation":
                notes.append(
                    "Keeping only the speech is Auphonic's own; ordinary noise reduction "
                    "is used instead."
                )
            if s.breath_amount is not None:
                notes.append("Breath reduction is not done in a local mix.")
            if s.hum_frequency in (50, 60):
                for harmonic in (1, 2, 3):
                    out.append(f"bandreject=f={s.hum_frequency * harmonic}:width_type=q:w=30")
            elif s.hum_frequency == 0:
                notes.append(
                    "Automatic hum detection is not done locally; choose 50 or 60 hertz "
                    "to remove hum."
                )
        if s.compressor and s.compressor != "off":
            level = {"soft": "light", "hard": "strong"}.get(s.compressor, "balanced")
            out.append(COMPRESSION_LEVELS[level])
        if s.leveler_strength:
            maximum = 1 + s.leveler_strength / 10
            out.append(f"dynaudnorm=f=400:g=15:m={_num(maximum)}:p=0.95")
        gain = s.gain or 0
        if role == "background" and s.background_gain is not None:
            gain += s.background_gain
        if gain:
            out.append(f"volume={_num(gain)}dB")
        if s.classifier in ("speech", "music"):
            notes.append("Telling speech from music is Auphonic's own; it is ignored here.")
        if s.loop_trim:
            notes.append("Loop and trim to the mix length is not done in a local mix.")
    elif any(
        v is not None
        for v in (s.gain, s.compressor, s.leveler_strength, s.denoise, s.filtering, s.pan)
    ):
        notes.append("A track set to Unchanged keeps its sound; its other settings are ignored.")
    if s.offset_seconds:
        delay = int(round(s.offset_seconds * 1000))
        out.append(f"adelay={delay}|{delay}")
    if s.keep_offset:
        notes.append("Keeping the start offset only matters when Auphonic lines tracks up.")
    return out, notes


def _loudness(plan: MultitrackPlan) -> tuple[float, float] | None:
    master = plan.master
    if master.normalize is False:
        return None
    if master.loudness_target is None and master.normalize is not True:
        return None
    target = float(
        master.loudness_target if master.loudness_target is not None else DEFAULT_LOUDNESS
    )
    peak = master.max_peak if master.max_peak not in (None, 99.0) else DEFAULT_TRUE_PEAK
    return target, float(peak)


def loudnorm_filter(
    target: float,
    peak: float,
    measured: dict[str, str] | None = None,
    *,
    measure: bool = False,
) -> str:
    """The ``loudnorm`` filter: for measuring (JSON out), or applying with measured values."""
    base = f"loudnorm=I={_num(target)}:TP={_num(peak)}:LRA=11"
    if measure or measured is None:
        return base + (":print_format=json" if measure else "")
    return (
        f"{base}:measured_I={measured['input_i']}:measured_TP={measured['input_tp']}"
        f":measured_LRA={measured['input_lra']}:measured_thresh={measured['input_thresh']}"
        f":offset={measured['target_offset']}:linear=true"
    )


def build_graph(
    plan: MultitrackPlan,
    *,
    loudness_step: str | None = None,
) -> Graph:
    """The ``-filter_complex`` text for the whole mix.

    Input *i* of the command is track *i* of the plan. *loudness_step* replaces
    the loudness stage (the measuring pass and the applying pass differ only in
    it); ``None`` leaves it off. The result's label is ``out``.
    """
    problems = local_problems(plan)
    if problems:
        raise LocalMixError(" ".join(problems))
    notes: list[str] = []
    lines: list[str] = []
    foreground: list[str] = []
    ducking: list[tuple[str, TrackPlan]] = []
    for index, track in enumerate(plan.tracks):
        filters, more = track_filters(track)
        notes += more
        label = f"t{index}"
        lines.append(f"[{index}:a]{','.join(filters)}[{label}]")
        if role_of(track) == "ducking":
            ducking.append((label, track))
        else:
            foreground.append(label)

    def mix(inputs: list[str], out: str) -> str:
        if len(inputs) == 1:
            return f"[{inputs[0]}]anull[{out}]"
        joined = "".join(f"[{name}]" for name in inputs)
        return f"{joined}amix=inputs={len(inputs)}:duration=longest:normalize=0[{out}]"

    if ducking:
        lines.append(mix(foreground, "fg"))
        keys = [f"key{n}" for n in range(len(ducking))]
        splits = "".join(f"[{name}]" for name in ["fgout", *keys])
        lines.append(f"[fg]asplit={len(keys) + 1}{splits}")
        ducked: list[str] = []
        for (label, track), key in zip(ducking, keys, strict=True):
            settings = track.settings
            drop = abs(settings.background_gain) if settings.background_gain is not None else 12
            ratio = min(20, max(2, round(1 + drop / 2)))
            fade = settings.ducking_fade_ms or _BACKGROUND_DEFAULT_FADE_MS
            name = f"d{label}"
            lines.append(
                f"[{label}][{key}]sidechaincompress=threshold=0.03:ratio={ratio}"
                f":attack={fade}:release={fade}:makeup=1[{name}]"
            )
            ducked.append(name)
        lines.append(mix(["fgout", *ducked], "mix"))
        notes.append(
            "Ducking is done by a compressor that listens to the foreground tracks, so the "
            "background drops by roughly the amount you chose, not exactly."
        )
    else:
        lines.append(mix(foreground, "mix"))

    master = plan.master
    stage: list[str] = []
    if master.leveler:
        stage.append("dynaudnorm=f=500:g=15:p=0.95")
    if master.dual_mono:
        stage.append("pan=stereo|c0=0.5*c0+0.5*c1|c1=0.5*c0+0.5*c1")
    loudness = _loudness(plan)
    if loudness is not None:
        if master.loudness_method not in (None, "program"):
            notes.append(
                "Dialogue and RMS loudness are not measured locally; program loudness is used."
            )
        if loudness_step is not None:
            stage.append(loudness_step)
            stage.append(f"aresample={SAMPLE_RATE}")
        if master.normalize is True and master.loudness_target is None:
            notes.append(f"No loudness target was chosen, so {DEFAULT_LOUDNESS} LUFS is used.")
    else:
        ceiling = master.max_peak if master.max_peak not in (None, 99.0) else DEFAULT_TRUE_PEAK
        limit = round(10 ** (float(ceiling) / 20), 4)
        stage.append(f"alimiter=limit={_num(limit)}")
        notes.append(
            "Loudness is not adjusted; a limiter only keeps the peaks under "
            f"{_num(float(ceiling))} dBTP."
        )
    if master.sync_tracks:
        notes.append(
            "Auphonic lines tracks up by listening; a local mix puts them together as they "
            "are, with only the start offsets you set."
        )
    if stage:
        lines.append("[mix]" + ",".join(stage) + "[out]")
    else:
        lines.append("[mix]anull[out]")
    seen: dict[str, None] = {}
    for note in notes:
        seen.setdefault(note, None)
    return Graph(";".join(lines), "out", tuple(seen), loudness=loudness, pre_loudness_label="mix")


def _inputs(ffmpeg: str, paths: Sequence[Path]) -> list[str]:
    command = [ffmpeg, "-hide_banner", "-nostdin", "-loglevel", "error"]
    for path in paths:
        command += ["-i", str(path)]
    return command


def measure_command(ffmpeg: str, paths: Sequence[Path], graph_text: str) -> list[str]:
    """First loudness pass: the graph ending in ``loudnorm`` measuring, output discarded."""
    return [
        *_inputs(ffmpeg, paths),
        "-filter_complex",
        graph_text,
        "-map",
        "[out]",
        "-f",
        "null",
        "-",
    ]


def mix_command(
    ffmpeg: str, paths: Sequence[Path], graph_text: str, out_path: Path, fmt: OutputFormat
) -> list[str]:
    """The command that writes the finished mix to *out_path* (a name that does not exist)."""
    return [
        *_inputs(ffmpeg, paths),
        "-filter_complex",
        graph_text,
        "-map",
        "[out]",
        "-ar",
        str(SAMPLE_RATE),
        *fmt.codec,
        "-n",
        str(out_path),
    ]


def track_export_command(
    ffmpeg: str, path: Path, track: TrackPlan, out_path: Path
) -> tuple[list[str], list[str]]:
    """The command for one processed track on its own, and its notes.

    The track keeps its start offset, so the exported files still line up. A
    ducking track is exported without ducking: what it was lowered by depends
    on the other tracks, and the file is meant to be edited on its own.
    """
    filters, notes = track_filters(track)
    command = [
        *_inputs(ffmpeg, [path]),
        "-filter_complex",
        f"[0:a]{','.join(filters)}[out]",
        "-map",
        "[out]",
        "-ar",
        str(SAMPLE_RATE),
        "-c:a",
        "pcm_s24le",
        "-n",
        str(out_path),
    ]
    return command, notes


def graph_notes(plan: MultitrackPlan) -> list[str]:
    """What the local mix leaves out for this plan, in words (no loudness step needed)."""
    return list(build_graph(plan).notes)


def _words_role(track: TrackPlan) -> str:
    return {
        "background": "background",
        "ducking": "a background lowered while the foreground speaks",
        "unchanged": "unchanged",
    }.get(role_of(track), "foreground")


def what_it_does(plan: MultitrackPlan) -> list[str]:
    """Plain lines for the dialog and the guide: what a local mix does, and what it does not."""
    lines = [NOT_AUPHONIC, ""]
    lines.append(
        f"{len(plan.tracks)} tracks are mixed on this computer with ffmpeg, in this order:"
    )
    for number, track in enumerate(plan.tracks, 1):
        lines.append(
            f"Track {number}: {track.track_id}, {_words_role(track)}: {track.settings.describe()}."
        )
    lines.append(f"Final mix: {plan.master.describe()}.")
    loudness = _loudness(plan)
    if loudness is not None:
        lines.append(
            f"Loudness is measured first and then applied (two passes) to reach "
            f"{_num(loudness[0])} LUFS with peaks no higher than {_num(loudness[1])} dBTP."
        )
    try:
        notes = graph_notes(plan)
    except LocalMixError as error:
        return [*lines, "", f"Not ready to mix yet: {error}"]
    if notes:
        lines.append("")
        lines.append("What this local mix leaves out or does differently:")
        lines += [f"  {note}" for note in notes]
    return lines


_STRIP_TRACK = re.compile(r"\s*-\s*Track\s*\d+.*$", re.IGNORECASE)


def output_stem(paths: Sequence[Path]) -> str:
    """A name for the mix from the sources: the take's name if they share one."""
    stems = [_STRIP_TRACK.sub("", p.stem).strip(" -_") for p in paths]
    shared = stems[0] if stems and all(s == stems[0] for s in stems) else ""
    if not shared:
        common = _common_prefix(stems).strip(" -_")
        shared = common if len(common) >= 3 else (paths[0].parent.name if paths else "")
    return f"{shared or 'Mix'} - Local mix"


def _common_prefix(items: Sequence[str]) -> str:
    if not items:
        return ""
    first, last = min(items), max(items)
    for index, (a, b) in enumerate(zip(first, last, strict=False)):
        if a != b:
            return first[:index]
    return first


@dataclass(frozen=True, slots=True)
class MixJob:
    """Everything one run needs, resolved: the files in plan order and the choices."""

    plan: MultitrackPlan
    paths: tuple[Path, ...]
    options: MixOptions = field(default_factory=MixOptions)

    def problems(self) -> list[str]:
        found = local_problems(self.plan)
        if len(self.paths) != len(self.plan.tracks):
            found.append("The tracks and their files do not match.")
        for path in self.paths:
            if not path.is_file():
                found.append(f"{path.name} cannot be found.")
        return found
