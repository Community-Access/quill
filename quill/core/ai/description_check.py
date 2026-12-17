"""Check AI Description: one shipped sample picture, described, and the answer checked (#2284).

When descriptions come back empty or wrong, a person cannot tell whether the
picture, the account or the model is at fault. This is the test that separates
them: a small picture that ships with QUILL -- a red circle, a blue square and
a green triangle on white, nothing of the person's -- goes to the AI in use with
one fixed question, and the answer is checked for each thing the picture holds,
by synonym, so "a crimson disc" counts as a red circle. The idea is Kelly Ford's
MyPhotoLibraryDescribed (``AIDescriptionCheck.cs``, Check System and Check AI
Description, MIT); the picture, the lists and the words are QUILL's own.

* :data:`SAMPLE_PATH` is the picture, ``quill/data/ai_check/shapes.png``. It is
  drawn by :func:`render_sample` -- pure Python, no imaging library -- and the
  committed file must equal what it draws (``tests/unit/core/ai/
  test_description_check.py``), so nobody hand-edits it. Regenerate it with
  ``python -m quill.core.ai.description_check --write``.
* :func:`check_answer` scores an answer; :meth:`CheckResult.sentence` is the one
  sentence said when the check ends.
* :func:`save_result` keeps the last check in ``diagnostics/ai-description-
  check.json`` under QUILL's data folder, atomically, and
  :func:`bundle_text` renders it for the diagnostic bundle
  (:mod:`quill.stability.crash_report`), so a bug report says which AI and
  model answered and what came back.

wx-free and strict-typed.
"""

from __future__ import annotations

import hashlib
import re
import struct
import sys
import textwrap
import zlib
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

__all__ = [
    "CHECK_QUESTION",
    "EXPECTED",
    "RESULT_FILE",
    "SAMPLE_PATH",
    "TITLE",
    "CheckResult",
    "Expected",
    "bundle_text",
    "check_answer",
    "consent_question",
    "failed_result",
    "load_result",
    "render_sample",
    "result_path",
    "save_result",
]

TITLE = "Check AI Description"

SAMPLE_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "ai_check" / "shapes.png"

#: The one question sent with the sample. Plain: the check is whether the AI
#: sees the picture, not whether it follows an elaborate prompt.
CHECK_QUESTION = (
    "Describe this picture in two or three plain sentences. Name each shape you see and its colour."
)

RESULT_FILE = "ai-description-check.json"


@dataclass(frozen=True)
class Expected:
    """One thing the sample holds, and the words that count as naming it."""

    name: str
    words: tuple[str, ...]

    def found_in(self, text: str) -> bool:
        return any(
            re.search(rf"\b{re.escape(word)}(e?s)?\b", text, re.IGNORECASE) for word in self.words
        )


#: What the sample holds. A shape and its colour are separate things, so an
#: answer that sees three shapes but no colour is told exactly that.
EXPECTED: tuple[Expected, ...] = (
    Expected("a circle", ("circle", "circular", "round", "disc", "disk", "dot", "ball", "oval")),
    Expected("a square", ("square", "rectangle", "rectangular", "box", "block", "cube")),
    Expected("a triangle", ("triangle", "triangular", "pyramid", "wedge")),
    Expected("red", ("red", "crimson", "scarlet", "maroon", "ruby", "cherry")),
    Expected("blue", ("blue", "navy", "azure", "cobalt", "sapphire", "indigo")),
    Expected("green", ("green", "emerald", "lime", "olive", "jade")),
)


@dataclass(frozen=True)
class CheckResult:
    """One check: who answered, what came back, and what it named."""

    found: tuple[str, ...] = ()
    missed: tuple[str, ...] = ()
    answer: str = ""
    error: str = ""
    connection: str = ""
    model: str = ""
    checked_at: str = field(default_factory=lambda: _now())

    @property
    def verdict(self) -> str:
        """``passed``, ``partly``, ``failed`` or ``error``."""
        if self.error:
            return "error"
        if not self.missed and self.found:
            return "passed"
        if len(self.found) * 2 >= len(self.found) + len(self.missed) and self.found:
            return "partly"
        return "failed"

    def sentence(self) -> str:
        """What is said when the check ends: once, and only what the person needs."""
        who = f" from {self.connection}" if self.connection else ""
        if self.model:
            who += f", {self.model},"
        if self.verdict == "error":
            return f"{TITLE} could not finish. {self.error}"
        if not self.answer.strip():
            return (
                f"{TITLE} failed: no description came back{who.rstrip(',')}. The account "
                "answered but the model may not read pictures. Choose another model or AI."
            )
        total = len(self.found) + len(self.missed)
        if self.verdict == "passed":
            return (
                f"{TITLE} passed. The answer{who} named all {total} things in the sample: "
                f"{_and(self.found)}. Your AI, account and model can describe pictures."
            )
        missed = f" It missed {_and(self.missed)}."
        if self.verdict == "partly":
            return (
                f"{TITLE} partly passed. The answer{who} named {len(self.found)} of the "
                f"{total} things in the sample.{missed} Descriptions work but may leave "
                "things out; another model may do better."
            )
        named = f" named only {_and(self.found)}" if self.found else " named none of them"
        return (
            f"{TITLE} failed. The answer{who}{named}.{missed} The model may not be "
            "reading the picture. Choose another model or AI and check again."
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": "quill-ai-description-check",
            "checked_at": self.checked_at,
            "verdict": self.verdict,
            "connection": self.connection,
            "model": self.model,
            "found": list(self.found),
            "missed": list(self.missed),
            "answer": self.answer,
            "error": self.error,
            "sample_sha256": _sample_digest(),
        }


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: UP017


def _and(items: Sequence[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + f" and {items[-1]}"


def check_answer(answer: str, *, connection: str = "", model: str = "") -> CheckResult:
    """Score *answer* against :data:`EXPECTED`."""
    text = answer or ""
    found = tuple(item.name for item in EXPECTED if item.found_in(text))
    missed = tuple(item.name for item in EXPECTED if item.name not in found)
    return CheckResult(
        found=found, missed=missed, answer=text.strip(), connection=connection, model=model
    )


def failed_result(error: str, *, connection: str = "", model: str = "") -> CheckResult:
    """A check that never got an answer: the request failed with *error*."""
    return CheckResult(
        missed=tuple(item.name for item in EXPECTED),
        error=error.strip() or "The request failed.",
        connection=connection,
        model=model,
    )


def consent_question(receiver: str) -> str:
    """The one question before anything is sent (No is the default)."""
    return (
        f"{TITLE} sends one small sample picture that comes with QUILL -- three coloured "
        f"shapes, nothing of yours -- to {receiver}, and checks the description that comes "
        "back. Send it?"
    )


# -- keeping the last result ------------------------------------------------------ #


def result_path(data_dir: Path | None = None) -> Path:
    """Where the last check is kept: ``diagnostics`` under QUILL's data folder."""
    if data_dir is None:
        from quill.core.paths import app_data_dir

        data_dir = app_data_dir()
    return data_dir / "diagnostics" / RESULT_FILE


def save_result(result: CheckResult, data_dir: Path | None = None) -> Path:
    """Keep *result* as the last check (atomic write); returns the path."""
    from quill.core.storage import write_json_atomic

    path = result_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(path, result.as_dict())
    return path


def load_result(data_dir: Path | None = None) -> dict[str, Any] | None:
    """The last check as saved, or None when there is none or it cannot be read."""
    from quill.core.storage import read_json

    try:
        raw = read_json(result_path(data_dir), default=None)
    except Exception:  # noqa: BLE001 - a bug report never fails on this
        return None
    return raw if isinstance(raw, dict) else None


def bundle_text(data_dir: Path | None = None) -> str:
    """The last check as plain lines for the diagnostic bundle, or ""."""
    saved = load_result(data_dir)
    if not saved:
        return ""
    lines = [
        f"{TITLE}, last run",
        f"Checked at: {saved.get('checked_at', '')}",
        f"Verdict: {saved.get('verdict', '')}",
        f"Connection: {saved.get('connection', '')}",
        f"Model: {saved.get('model', '')}",
        f"Named: {', '.join(str(x) for x in saved.get('found', []) or []) or 'nothing'}",
        f"Missed: {', '.join(str(x) for x in saved.get('missed', []) or []) or 'nothing'}",
        f"Sample SHA-256: {saved.get('sample_sha256', '')}",
    ]
    if saved.get("error"):
        lines.append(f"Error: {saved['error']}")
    lines.append("Answer:")
    answer = str(saved.get("answer", "") or "(none)")
    lines += textwrap.wrap(answer, width=100) or ["(none)"]
    return "\n".join(lines) + "\n"


# -- the sample picture ------------------------------------------------------------ #

_WIDTH, _HEIGHT = 384, 160
_WHITE = (255, 255, 255)
_RED = (214, 32, 32)
_BLUE = (32, 72, 214)
_GREEN = (24, 150, 56)


def _pixel(x: int, y: int) -> tuple[int, int, int]:
    # A red circle on the left, a blue square in the middle, a green triangle
    # on the right, each about 100 pixels across, well apart on white.
    if (x - 64) ** 2 + (y - 80) ** 2 <= 50**2:
        return _RED
    if 142 <= x < 242 and 30 <= y < 130:
        return _BLUE
    top, base = 30, 130
    if top <= y < base:
        half = (y - top) * 55 // (base - top)
        if 320 - half <= x <= 320 + half:
            return _GREEN
    return _WHITE


def _chunk(kind: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    )


def render_sample() -> bytes:
    """The sample picture as PNG bytes: the same bytes every time, everywhere."""
    rows = bytearray()
    for y in range(_HEIGHT):
        rows.append(0)  # filter: none
        for x in range(_WIDTH):
            rows.extend(_pixel(x, y))
    header = struct.pack(">IIBBBBB", _WIDTH, _HEIGHT, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", zlib.compress(bytes(rows), 9))
        + _chunk(b"IEND", b"")
    )


def _sample_digest() -> str:
    try:
        return hashlib.sha256(SAMPLE_PATH.read_bytes()).hexdigest()
    except OSError:
        return ""


def main(argv: Sequence[str] | None = None) -> int:
    """``--write`` regenerates the sample; without it, exit 1 if it has drifted."""
    args = list(sys.argv[1:] if argv is None else argv)
    drawn = render_sample()
    if "--write" in args:
        SAMPLE_PATH.parent.mkdir(parents=True, exist_ok=True)
        SAMPLE_PATH.write_bytes(drawn)
        return 0
    try:
        same = SAMPLE_PATH.read_bytes() == drawn
    except OSError:
        same = False
    return 0 if same else 1


if __name__ == "__main__":  # pragma: no cover - the regeneration entry point
    raise SystemExit(main())
