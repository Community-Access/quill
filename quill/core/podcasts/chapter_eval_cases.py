"""The chapter-finding corpus: one published episode per case, kept on disk.

A case is everything a finder may see (the transcript as timed cues, the
duration, an audio file when one was downloaded) plus the one thing it may not
(the chapters the publisher wrote, which are the answer). The harness hands a
finder the case with the answer still inside it; the finders in
:mod:`quill.core.podcasts.chapter_finders_experimental` read only
:attr:`EvalCase.cues`, :attr:`EvalCase.duration_ms` and
:attr:`EvalCase.audio_path`, and a test asserts that.

**On-disk shape.** One JSON file per case, any depth below the corpus folder
(the builder writes ``<show>/<episode>.json``)::

    {
      "format": "quill-chapter-eval/1",
      "episode_id": "...", "show_title": "...", "episode_title": "...",
      "duration_ms": 3600000,
      "chapters": [{"start_ms": 0, "title": "Intro"}, ...],
      "cues": [{"start_ms": 0, "end_ms": 4100, "text": "...", "speaker": ""}, ...],
      "audio_path": "optional, relative to the case file"
    }

Downloaded transcripts are other people's copyrighted work, so a real corpus
lives outside the repository (:func:`default_corpus_dir`); only a small
synthetic one is committed, under ``tests/``. Everything read here is treated
as data: parsed with :mod:`json`, never evaluated, and a malformed file is
skipped with a reason rather than stopping the run.

wx-free, strict-typed.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from quill.core.podcasts.chapter_eval import Mark
from quill.core.podcasts.transcripts import TranscriptCue

__all__ = [
    "CASE_FORMAT",
    "EvalCase",
    "LoadedCorpus",
    "case_from_dict",
    "case_to_dict",
    "default_corpus_dir",
    "load_case",
    "load_corpus",
    "save_case",
]

CASE_FORMAT = "quill-chapter-eval/1"

#: A case file larger than this is not a podcast transcript; skip it unread.
_MAX_CASE_BYTES = 50_000_000


def default_corpus_dir() -> Path:
    """Where a developer's real corpus lives: outside the repository."""
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(base) / "QuillVille" / "dev" / "chapter-eval"


@dataclass(frozen=True, slots=True)
class EvalCase:
    """One episode with published chapters and a timed transcript."""

    episode_id: str
    show_title: str
    duration_ms: int
    chapters: tuple[Mark, ...]
    cues: tuple[TranscriptCue, ...]
    episode_title: str = ""
    feed_url: str = ""
    audio_path: Path | None = None
    #: Where the case was read from, for messages; not written back.
    source_file: Path | None = field(default=None, compare=False)

    @property
    def case_id(self) -> str:
        return f"{self.show_title} / {self.episode_title or self.episode_id}"


def _int(value: object, default: int = 0) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value == value:  # not NaN
        return int(value)
    return default


def case_from_dict(data: object, *, base_dir: Path | None = None) -> EvalCase:
    """A case from parsed JSON. Raises :class:`ValueError` when it is unusable."""
    if not isinstance(data, dict):
        raise ValueError("a case must be a JSON object")
    if data.get("format") not in (CASE_FORMAT, None):
        raise ValueError(f"unknown case format {data.get('format')!r}")
    raw_chapters = data.get("chapters")
    raw_cues = data.get("cues")
    if not isinstance(raw_chapters, list) or not isinstance(raw_cues, list):
        raise ValueError("a case needs a chapters list and a cues list")
    chapters = sorted(
        (
            Mark(max(0, _int(c.get("start_ms"))), str(c.get("title", "")).strip())
            for c in raw_chapters
            if isinstance(c, dict) and _int(c.get("start_ms"), -1) >= 0
        ),
        key=lambda m: m.start_ms,
    )
    cues: list[TranscriptCue] = []
    for raw in raw_cues:
        if not isinstance(raw, dict):
            continue
        text = str(raw.get("text", "")).strip()
        start = _int(raw.get("start_ms"), -1)
        if not text or start < 0:
            continue
        end = max(start, _int(raw.get("end_ms"), start))
        cues.append(TranscriptCue(start, end, text, str(raw.get("speaker", "") or "").strip()))
    cues.sort(key=lambda c: c.start_ms)
    duration = _int(data.get("duration_ms"))
    if duration <= 0:
        duration = max([c.end_ms for c in cues] + [m.start_ms for m in chapters] + [0])
    audio: Path | None = None
    raw_audio = data.get("audio_path")
    if isinstance(raw_audio, str) and raw_audio:
        audio = Path(raw_audio)
        if not audio.is_absolute() and base_dir is not None:
            audio = base_dir / audio
    return EvalCase(
        episode_id=str(data.get("episode_id", "")),
        show_title=str(data.get("show_title", "")),
        duration_ms=duration,
        chapters=tuple(chapters),
        cues=tuple(cues),
        episode_title=str(data.get("episode_title", "")),
        feed_url=str(data.get("feed_url", "")),
        audio_path=audio,
    )


def case_to_dict(case: EvalCase, *, base_dir: Path | None = None) -> dict[str, object]:
    """A case as JSON-ready data (the inverse of :func:`case_from_dict`)."""
    audio = ""
    if case.audio_path is not None:
        audio = str(case.audio_path)
        if base_dir is not None:
            try:
                audio = case.audio_path.relative_to(base_dir).as_posix()
            except ValueError:
                pass
    data: dict[str, object] = {
        "format": CASE_FORMAT,
        "episode_id": case.episode_id,
        "show_title": case.show_title,
        "episode_title": case.episode_title,
        "feed_url": case.feed_url,
        "duration_ms": case.duration_ms,
        "chapters": [{"start_ms": m.start_ms, "title": m.title} for m in case.chapters],
        "cues": [
            {"start_ms": c.start_ms, "end_ms": c.end_ms, "text": c.text, "speaker": c.speaker}
            for c in case.cues
        ],
    }
    if audio:
        data["audio_path"] = audio
    return data


def save_case(case: EvalCase, path: Path) -> None:
    """Write one case file atomically."""
    from quill.core.storage import write_json_atomic

    path.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(path, case_to_dict(case, base_dir=path.parent))


def load_case(path: Path) -> EvalCase:
    """Read one case file. Raises :class:`ValueError` or :class:`OSError`."""
    if path.stat().st_size > _MAX_CASE_BYTES:
        raise ValueError("file is too large to be a case")
    data = json.loads(path.read_text(encoding="utf-8"))
    case = case_from_dict(data, base_dir=path.parent)
    return EvalCase(
        episode_id=case.episode_id,
        show_title=case.show_title,
        duration_ms=case.duration_ms,
        chapters=case.chapters,
        cues=case.cues,
        episode_title=case.episode_title,
        feed_url=case.feed_url,
        audio_path=case.audio_path,
        source_file=path,
    )


@dataclass(frozen=True, slots=True)
class LoadedCorpus:
    """The cases that loaded, and a reason for every file that did not."""

    cases: tuple[EvalCase, ...]
    skipped: tuple[tuple[Path, str], ...] = ()


def _case_files(root: Path) -> Iterator[Path]:
    for path in sorted(root.rglob("*.json")):
        # The builder's feed list and manifest sit beside the cases.
        if path.name.startswith("_"):
            continue
        yield path


def load_corpus(root: Path, *, min_chapters: int = 0) -> LoadedCorpus:
    """Every case under *root*, in a stable order (show, then episode)."""
    cases: list[EvalCase] = []
    skipped: list[tuple[Path, str]] = []
    if not root.is_dir():
        return LoadedCorpus(())
    for path in _case_files(root):
        try:
            case = load_case(path)
        except (OSError, ValueError) as error:
            skipped.append((path, str(error)))
            continue
        if not case.cues:
            skipped.append((path, "no transcript cues"))
            continue
        if len(case.chapters) < min_chapters:
            skipped.append((path, f"fewer than {min_chapters} chapters"))
            continue
        cases.append(case)
    cases.sort(key=lambda c: (c.show_title.casefold(), c.episode_title.casefold(), c.episode_id))
    return LoadedCorpus(tuple(cases), tuple(skipped))
