"""Did QUILL Capture record what it was set up to record? (wx-free, strict-typed)

Saving a recording already runs the family's independent check
(:mod:`quill.core.demo_recording_verify`, REC-014) and keeps its report beside
the file as ``<name>.verification.json``. Check Last Recording reads that
report back and adds what only the picture can say, all on this computer:

* **Moments.** A few frames, evenly spaced, taken from the saved file with
  FFmpeg into Capture's private review folder and deleted when the check closes.
* **Blank picture.** A frame that is one flat colour is reported as blank:
  expected while Hide screen was on, worth a look otherwise.
* **Words you expect to see.** Each frame is read with Windows OCR (the same
  local engine QUILL Scan and QuillBeacon use) and the words you typed are
  looked for, case and spacing ignored. A word that is never found is the
  plainest sign the picture is not what you meant to record.

Nothing here sends anything. What the AI may be told is
:func:`quill.core.ai.app_ask_context.capture_context`: the check's results and
which looked-for words were found, never the recording, a file path, a window
title or the text read from the screen.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.storage import read_json

__all__ = [
    "BLANK_SPREAD",
    "MAX_TERMS",
    "MOMENTS",
    "Moment",
    "find_terms",
    "frame_command",
    "is_blank",
    "load_verification",
    "moment_label",
    "moment_times",
    "report_lines",
    "spoken_time",
    "terms_from",
    "verification_path",
]

#: How many frames a check reads. Enough to cover a two-minute tutorial every
#: fifteen seconds; few enough that OCR finishes in seconds.
MOMENTS = 8
#: How many looked-for words or phrases one check takes.
MAX_TERMS = 12
#: A frame whose brightest and darkest grey differ by no more than this is one
#: flat colour: black from Hide screen, or a window that gave no picture.
BLANK_SPREAD = 8


@dataclass(frozen=True)
class Moment:
    """One frame taken from the recording, and what was read from it locally."""

    seconds: float
    picture: Path
    text: str = ""
    blank: bool = False
    #: Why the frame could not be taken or read, or "".
    problem: str = ""
    #: The picture was taken but no text reader could look at it, so "no words"
    #: means nothing either way. Never the same as a picture with no words.
    unread: bool = False


#: Said once when Windows' text recognition could not run at all.
NO_READER = (
    "Words: Windows text recognition is not available on this computer, so no "
    "words were read. A word not found here may still be on screen."
)


def verification_path(video: Path) -> Path:
    """Where saving a recording keeps its check (``sidecar(video, ".verification.json")``)."""
    return video.with_name(video.name + ".verification.json")


def load_verification(video: Path) -> dict[str, Any] | None:
    """The saved check for *video*, or None when there is none or it cannot be read."""
    data = read_json(verification_path(video), None)
    return data if isinstance(data, dict) else None


def moment_times(duration: float, count: int = MOMENTS) -> list[float]:
    """*count* evenly spaced times inside the recording, never its first or last instant.

    The first and last frames are often the moment Record was pressed and the
    moment Stop was, so each time is the middle of one of *count* equal parts.
    """
    if duration <= 0 or count <= 0:
        return []
    step = duration / count
    return [round(step * (index + 0.5), 3) for index in range(count)]


def frame_command(ffmpeg: str, video: Path, seconds: float, output: Path) -> list[str]:
    """Take one frame at *seconds* as a PNG. Seeks before opening, so it is quick."""
    return [
        ffmpeg,
        "-hide_banner",
        "-v",
        "error",
        "-ss",
        f"{max(0.0, seconds):.3f}",
        "-i",
        str(video),
        "-frames:v",
        "1",
        "-an",
        "-y",
        str(output),
    ]


def is_blank(picture: Path, spread: int = BLANK_SPREAD) -> bool:
    """Whether *picture* is one flat colour (its grey levels span *spread* or less)."""
    from PIL import Image

    with Image.open(picture) as image:
        low, high = image.convert("L").getextrema()
    if not isinstance(low, (int, float)) or not isinstance(high, (int, float)):
        return False  # a single-band grey image always gives two numbers
    return float(high) - float(low) <= spread


_SPLIT = re.compile(r"[,;\n]+")
_SPACE = re.compile(r"\s+")


def _plain(text: str) -> str:
    return _SPACE.sub(" ", text).strip().casefold()


def terms_from(typed: str) -> list[str]:
    """The words or phrases typed, one per comma, semicolon or line; at most :data:`MAX_TERMS`."""
    seen: list[str] = []
    for part in _SPLIT.split(typed or ""):
        term = _SPACE.sub(" ", part).strip()
        if term and _plain(term) not in (_plain(t) for t in seen):
            seen.append(term)
    return seen[:MAX_TERMS]


def find_terms(terms: Sequence[str], moments: Sequence[Moment]) -> dict[str, list[float]]:
    """For each term, the times of the moments whose read text contains it."""
    found: dict[str, list[float]] = {}
    for term in terms:
        wanted = _plain(term)
        found[term] = [m.seconds for m in moments if wanted and wanted in _plain(m.text)]
    return found


def spoken_time(seconds: float) -> str:
    """``1:05`` for 65 seconds; ``1:02:03`` past an hour."""
    whole = max(0, int(round(seconds)))
    hours, rest = divmod(whole, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def moment_label(moment: Moment) -> str:
    """One line for the Moments list: the time, then what the frame showed."""
    at = spoken_time(moment.seconds)
    if moment.problem:
        return f"{at}, {moment.problem}"
    if moment.blank:
        return f"{at}, blank picture"
    if moment.unread:
        return f"{at}, picture, words not read"
    words = len(moment.text.split())
    if not words:
        return f"{at}, picture, no words read"
    return f"{at}, {words} word{'s' if words != 1 else ''} read"


def _check_lines(verification: Mapping[str, Any]) -> list[str]:
    lines = []
    for check in verification.get("checks", []) or []:
        if isinstance(check, Mapping):
            passed = "Passed" if check.get("passed") else "Problem"
            lines.append(f"{passed}: {check.get('name', '')}. {check.get('detail', '')}".strip())
    return lines


def report_lines(
    verification: Mapping[str, Any] | None,
    moments: Sequence[Moment],
    found: Mapping[str, Iterable[float]],
) -> list[str]:
    """The whole check as plain lines, for the read-only Result box and Copy Report."""
    lines: list[str] = []
    if verification is None:
        lines.append(
            "No saved check was found beside this recording. It may have been saved by an "
            "older version or moved without its .verification.json file."
        )
    else:
        lines.append(f"Result: {verification.get('state', 'unknown')}.")
        sentence = str(verification.get("sentence", "") or "").strip()
        if sentence:
            lines.append(sentence)
        lines += _check_lines(verification)
    if moments:
        blank = sum(1 for m in moments if m.blank)
        read = sum(1 for m in moments if m.text.strip())
        lines.append(
            f"Picture: {len(moments)} moments checked; {blank} blank, words read in {read}."
        )
    unread = any(m.unread for m in moments)
    if unread:
        lines.append(NO_READER)
    for term, times in found.items():
        at = [spoken_time(t) for t in times]
        if at:
            lines.append(f'Found "{term}" at {", ".join(at)}.')
        else:
            lines.append(f'Not checked: "{term}".' if unread else f'Not found: "{term}".')
    return lines
