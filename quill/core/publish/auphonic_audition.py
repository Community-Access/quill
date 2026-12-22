"""Audition: hear the first three minutes with the settings, before the whole thing (#2200 PR 5).

An audition is a **separate, billable Auphonic production**, not a free
preview: the first three minutes of every track are cut on this computer,
sent as their own production, processed with the settings about to be used,
and the result downloaded as a WAV to play. Nothing here is local DSP, and the
words never pretend it is (a local preview is a different, later feature).

The rules, each from the Accessible Auphonic comparison (#2200):

* **All or nothing before any upload.** Every track's three-minute sample is
  prepared first with ffmpeg (:func:`prepare_samples`: an argv list through
  ``safe_subprocess``, never a shell, in a temporary folder that is removed
  whatever happens). If any one fails, every sample is deleted and **nothing is
  uploaded** -- an audition that is missing a track would mislead.
* **Its own consent.** The consent text (:func:`consent_text`) is separate from
  the full production's confirmation, names the credit it uses, says it is a
  separate job, and is shown by the caller with **No** as the default.
* **The credit check and the sync words are the production run's own.** The
  audition is sent by the same :class:`~quill.core.publish.auphonic_run.Runner`
  as any production, so it gets the same balance check (against the *sample's*
  length, via :mod:`quill.core.publish.auphonic_credit`), the same uncertain-
  start handling, history record and, for a multitrack audition, the same timing
  sentences (:meth:`~quill.core.publish.auphonic_sync.SyncReport.words`).
* **Smaller than the real thing.** No transcript, show notes, track zip, cover
  or second format: those would add cost and time without helping the ear.

The tracks keep their starts: each sample is cut from the beginning of its own
file, so leading silence and the shared start are preserved. Pure apart from
running ffmpeg and writing the samples; wx-free.
"""

from __future__ import annotations

import subprocess
import tempfile
from collections.abc import Callable, Iterable, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.publish.auphonic_credit import (
    MINIMUM_SECONDS,
    billed_seconds,
    estimate_seconds,
)
from quill.core.publish.auphonic_plan import (
    MULTITRACK,
    AuphonicChoices,
    SourceDetails,
    track_ids,
)
from quill.core.publish.auphonic_run import NOT_SENT, STOPPED, Outcome, Runner, said
from quill.core.publish.auphonic_tracks import MultitrackPlan, TrackPlan

#: How much of each track is auditioned.
AUDITION_SECONDS = 180.0
#: The one output an audition asks for: a WAV the system can play.
AUDITION_FORMAT = "wav"
_TRIM_TIMEOUT_SECONDS = 600.0

#: Algorithm-free fields that are cleared for an audition (they add cost, not hearing).
_CLEARED: dict[str, object] = {
    "second_format": "",
    "bitrate": "",  # the audition's WAV has none
    "transcript": False,
    "shownotes": False,
    "tracks_zip": "",
    "cover": "",
    "chapters": None,
    "artist": "",
    "album": "",
}


class AuphonicAuditionError(CodedError):
    """A three-minute sample could not be prepared, so nothing was uploaded."""

    code = "QUILL-PUBLISH-AUPHONIC-AUDITION"


def trim_command(
    ffmpeg: str, source: Path, out_wav: Path, seconds: float = AUDITION_SECONDS
) -> list[str]:
    """The ffmpeg argv that cuts the first *seconds* of *source* into a WAV (pure).

    An argument list, never a shell string: the file names are passed as they
    are, so a name with spaces or quotes cannot change the command.
    """
    return [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-t",
        f"{seconds:g}",
        "-i",
        str(source),
        "-map",
        "0:a:0",
        "-c:a",
        "pcm_s16le",
        "-f",
        "wav",
        "-y",
        str(out_wav),
    ]


def _run(command: list[str]) -> Any:
    from quill.stability.safe_subprocess import run_subprocess_safely

    return run_subprocess_safely(command, timeout_seconds=_TRIM_TIMEOUT_SECONDS)


def prepare_samples(
    ffmpeg: str,
    sources: Sequence[Path],
    folder: Path,
    *,
    run: Callable[[list[str]], Any] = _run,
    is_cancelled: Callable[[], bool] = lambda: False,
) -> list[Path]:
    """Cut every source's first three minutes into *folder*; all or nothing.

    Returns the samples in the sources' order, named ``01.wav``, ``02.wav``....
    On any failure -- ffmpeg failing, a file unreadable, a timeout, or a stop --
    every sample made so far is deleted and :class:`AuphonicAuditionError` is
    raised (a stop raises it too; the caller checks ``is_cancelled`` to tell the
    two apart), so a caller can never upload a part.
    """
    made: list[Path] = []
    try:
        for number, source in enumerate(sources, 1):
            if is_cancelled():
                raise AuphonicAuditionError("Stopped before the samples were ready.")
            target = folder / f"{number:02d}.wav"
            try:
                completed = run(trim_command(ffmpeg, source, target))
            except (OSError, subprocess.SubprocessError) as error:
                raise AuphonicAuditionError(
                    f"Could not prepare a sample of {source.name}: {said(error)}"
                ) from error
            if int(getattr(completed, "returncode", 1)) != 0:
                from quill.core.audio.ffmpeg_errors import explain_failure

                reason = explain_failure(str(getattr(completed, "stderr", "") or ""))
                raise AuphonicAuditionError(
                    f"Could not prepare a sample of {source.name}: {said(Exception(reason))}"
                )
            made.append(target)
            try:
                empty = target.stat().st_size == 0
            except OSError:
                empty = True
            if empty:
                raise AuphonicAuditionError(
                    f"Could not prepare a sample of {source.name}: it has no sound to cut."
                )
    except BaseException:
        for sample in made:
            sample.unlink(missing_ok=True)
        raise
    return made


# -- what is sent ------------------------------------------------------------------------------


def audition_choices(
    choices: AuphonicChoices, samples: Sequence[Path], originals: Sequence[Path]
) -> AuphonicChoices:
    """*choices* made small: the samples as the tracks, a WAV out, nothing extra.

    Track names, order and settings are the real production's (a multitrack
    audition is the same mix, shorter); the samples take the place of the files.
    """
    kept = replace(choices, output_format=AUDITION_FORMAT, **_CLEARED)  # type: ignore[arg-type]
    if choices.mode != MULTITRACK:
        return kept
    ids = choices.tracks.ids if choices.tracks is not None else track_ids(list(originals))
    plan = choices.tracks or MultitrackPlan(tuple(TrackPlan(name) for name in ids))
    title = f"{choices.title.strip()} (audition)"
    return replace(kept, title=title, tracks=plan, track_files=tuple(samples))


def sample_seconds(lengths: Iterable[float | None]) -> list[float | None]:
    """Each track's audition length: its own, but never more than three minutes."""
    return [None if x is None or x <= 0 else min(float(x), AUDITION_SECONDS) for x in lengths]


def cost_words(lengths: Sequence[float | None], *, multitrack: bool) -> str:
    """What the audition will use, in words, from the real files' lengths."""
    estimate = estimate_seconds(sample_seconds(lengths), multitrack=multitrack)
    billed = billed_seconds(estimate)
    minutes = max(1, round(billed / 60))
    unit = "minute" if minutes == 1 else "minutes"
    floor = ""
    if estimate is not None and estimate < MINIMUM_SECONDS:
        floor = " (Auphonic bills at least three minutes for any production)"
    return f"about {minutes} {unit} of your Auphonic credit{floor}"


def consent_text(
    choices: AuphonicChoices,
    files: Sequence[Path],
    lengths: Sequence[float | None],
    *,
    account: str = "",
    names: Sequence[str] = (),
) -> str:
    """The audition's own consent screen text; show it with No as the default."""
    multitrack = choices.mode == MULTITRACK
    shown = names if multitrack and names else [path.name for path in files]
    what = (
        f"the first three minutes of each of the {len(files)} tracks, in this order:"
        if multitrack
        else "the first three minutes of this file:"
    )
    lines = [
        "This is an audition: a separate Auphonic production that is billed on its own. "
        "It is not free, and it is not the full production.",
        "",
        f"Quill will cut {what}",
        *[f"  {number}. {name}" for number, name in enumerate(shown, 1)],
        "",
        "Every sample is prepared on this computer first. If any one cannot be prepared, "
        "nothing is uploaded and nothing is used.",
        "The samples are then uploaded to Auphonic, an online service, and processed with "
        "your own Auphonic account"
        + (f" ({account})" if account else "")
        + f". It will use {cost_words(lengths, multitrack=multitrack)}. Auphonic's own "
        "terms decide how long it keeps them.",
        "",
        "Processed with the settings you have chosen here. No transcript, show notes, "
        "cover or extra formats are made for an audition.",
        "The result comes back as a WAV file in a temporary folder, and is deleted when "
        "you close the player. Your original files are not changed.",
        "Hearing it does not send the full production. That is a separate step with its "
        "own confirmation, and it uses credit again.",
    ]
    return "\n".join(lines)


# -- running it --------------------------------------------------------------------------------


def run_audition(
    runner: Runner,
    choices: AuphonicChoices,
    files: Sequence[Path],
    out_dir: Path,
    *,
    ffmpeg: str,
    work_dir: Path | None = None,
    run: Callable[[list[str]], Any] = _run,
) -> Outcome:
    """Prepare the samples, then send them as their own production; the outcome.

    *files* are the real tracks in order (one file for a single-file audition).
    The temporary sample folder is removed before this returns, whatever
    happened. The processed WAV is saved in *out_dir*, which the caller owns and
    removes when the player closes.
    """
    multitrack = choices.mode == MULTITRACK
    name = (choices.title.strip() if multitrack else files[0].name) + " (audition)"
    with tempfile.TemporaryDirectory(prefix="quill-auphonic-audition-", dir=work_dir) as temp:
        try:
            samples = prepare_samples(
                ffmpeg, files, Path(temp), run=run, is_cancelled=runner.is_cancelled
            )
        except AuphonicAuditionError as error:
            if runner.is_cancelled():
                return Outcome(
                    name, STOPPED, f"Stopped while preparing {name}. Nothing was uploaded."
                )
            return Outcome(
                name,
                NOT_SENT,
                f"{said(error)} Nothing was uploaded, so nothing was used.",
            )
        aud = audition_choices(choices, samples, files)
        if multitrack:
            return runner.send(aud, samples, out_dir).outcomes[0]
        title = f"{files[0].stem} (audition)"
        result = runner.send(
            aud, samples[:1], out_dir, details=lambda _p: SourceDetails(title=title)
        )
        return result.outcomes[0]


#: How far Back and Forward move the playhead in the audition player.
SEEK_STEP_MS = 10_000


def seek_target(position_ms: int, length_ms: int, delta_ms: int) -> int:
    """Where the playhead goes after moving *delta_ms*, never before 0 or past the end.

    An unknown length (``0``) does not clamp the end: a player that has not
    reported one yet must not be pinned to the start.
    """
    target = max(0, position_ms + delta_ms)
    return min(target, length_ms) if length_ms > 0 else target


def clock_words(ms: int) -> str:
    """A playhead position as ``m:ss`` (``1:05``), or ``h:mm:ss`` past an hour."""
    seconds = max(0, int(ms) // 1000)
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"
