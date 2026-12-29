"""Ask Inkwell how to: answers from Inkwell's own user guide (IW-CMD-4).

The family's docs-grounded help, first at home in Inkwell. A question such as
"how do I turn off a group" is answered on this computer, from the user guide
that ships with Inkwell: the guide is split at its headings, each section is
scored for the question's words (a heading counts more than its text), and the
best section's most relevant paragraphs are the answer, under the section's
name -- so the answer names the command, because the guide does. The same
sections can be handed to the AI as the only thing it may answer from
(:func:`grounded_prompt`), when somebody asks for that.

wx-free and strict-typed.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

__all__ = [
    "GuideAnswer",
    "GuideSection",
    "answer",
    "best_sections",
    "find_user_guide",
    "grounded_prompt",
    "sections",
]

_HEADING = re.compile(r"^(#{2,4})\s+(.*\S)\s*$")
_WORD = re.compile(r"[a-z0-9]+")
_STOP = frozenset(
    "a an and are as at be by can do does for from how i in is it its me my of on or so "
    "that the this to turn want what when where which who why will with you your".split()
)
#: Words that matter even though they are short or common in questions.
_KEEP = frozenset({"off", "on", "up", "key"})
_MAX_PARAGRAPHS = 4


@dataclass(frozen=True, slots=True)
class GuideSection:
    title: str
    paragraphs: tuple[str, ...]

    @property
    def text(self) -> str:
        return "\n\n".join(self.paragraphs)


@dataclass(frozen=True, slots=True)
class GuideAnswer:
    section: str
    text: str
    found: bool = True

    def spoken(self) -> str:
        return f"From the user guide, {self.section}: {self.text}" if self.found else self.text


def _stem(word: str) -> str:
    for ending in ("ing", "ed", "es", "s"):
        if len(word) > len(ending) + 2 and word.endswith(ending):
            return word[: -len(ending)]
    return word


def _terms(text: str) -> list[str]:
    words = _WORD.findall(text.lower())
    return [_stem(w) for w in words if w in _KEEP or w not in _STOP]


def _plain(markdown: str) -> str:
    text = re.sub(r"`([^`]*)`", r"\1", markdown)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"^\s*[-*]\s+", "", text, flags=re.MULTILINE)
    return " ".join(text.split())


def sections(markdown: str) -> list[GuideSection]:
    """The guide's sections, each with its plain-text paragraphs."""
    found: list[GuideSection] = []
    title = ""
    block: list[str] = []
    paragraphs: list[str] = []

    def end_paragraph() -> None:
        if block:
            text = _plain("\n".join(block))
            if text:
                paragraphs.append(text)
            block.clear()

    def end_section() -> None:
        end_paragraph()
        if title and paragraphs:
            found.append(GuideSection(title, tuple(paragraphs)))
        paragraphs.clear()

    for line in markdown.splitlines():
        heading = _HEADING.match(line)
        if heading:
            end_section()
            title = re.sub(r"^\d+[a-z]?\.\s*", "", heading.group(2)).strip()
            continue
        if not line.strip() or line.lstrip().startswith(("- ", "* ")):
            end_paragraph()
        if line.strip():
            block.append(line)
    end_section()
    return [s for s in found if s.title.casefold() != "table of contents"]


def _score(terms: Iterable[str], section: GuideSection) -> float:
    heading = set(_terms(section.title))
    body = _terms(section.text)
    counts: dict[str, int] = {}
    for word in body:
        counts[word] = counts.get(word, 0) + 1
    score = 0.0
    for term in set(terms):
        if term in heading:
            score += 3.0
        if term in counts:
            score += 1.0 + min(counts[term], 5) * 0.2
    return score


def best_sections(question: str, guide: list[GuideSection], limit: int = 3) -> list[GuideSection]:
    """The sections that best answer *question*, best first; none when no word matches."""
    terms = _terms(question)
    if not terms:
        return []
    scored = [(s, _score(terms, s)) for s in guide]
    scored = [(s, v) for s, v in scored if v > 0]
    scored.sort(key=lambda row: row[1], reverse=True)
    return [s for s, _v in scored[:limit]]


def answer(question: str, guide: list[GuideSection]) -> GuideAnswer:
    """The best section's most relevant paragraphs, in the guide's order."""
    best = best_sections(question, guide, limit=1)
    if not best:
        return GuideAnswer(
            "",
            "The user guide does not say. Try other words, or press F1 for help on "
            "the window you are in.",
            found=False,
        )
    section = best[0]
    terms = set(_terms(question))
    scored = [(index, len(terms & set(_terms(p)))) for index, p in enumerate(section.paragraphs)]
    ranked = sorted(scored, key=lambda r: r[1], reverse=True)[:_MAX_PARAGRAPHS]
    keep = sorted(i for i, v in ranked if v)
    chosen = [section.paragraphs[i] for i in keep] or list(section.paragraphs[:2])
    return GuideAnswer(section.title, "\n\n".join(chosen))


def grounded_prompt(question: str, chosen: list[GuideSection]) -> str:
    """The AI request: answer *question* from *chosen* sections only."""
    extracts = "\n\n".join(f"Section: {s.title}\n{s.text}" for s in chosen)
    return (
        "Answer the question about Quill Inkwell using only the user guide sections "
        "below. Name the menu command and its key when the guide gives them. If the "
        "sections do not answer it, say the guide does not say. Write plain sentences, "
        "no Markdown.\n\n"
        f"Question: {question.strip()}\n\n{extracts}"
    )


def find_user_guide(folders: list[Path] | None = None) -> Path | None:
    """Inkwell's user guide in Markdown, beside the program or in this checkout."""
    if folders is None:
        from quill.core.app_folders import app_folders

        folders = app_folders()
    repo = Path(__file__).resolve().parents[3] / "standalone" / "inkwell" / "docs"
    candidates = [folder / "docs" / "userguide.md" for folder in folders]
    candidates.append(repo / "userguide.md")
    for candidate in candidates:
        try:
            if candidate.is_file():
                return candidate
        except OSError:
            continue
    return None
