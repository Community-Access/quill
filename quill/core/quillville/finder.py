"""Find the right app: "What do you want to do?", answered offline.

``quillville-hub.md`` section 7. Typing "record a podcast" or "read a scanned
letter" ranks the apps by their ``tasks`` phrases and summaries -- no AI, no
network -- and the best match says why: "QUILL Studio: record a podcast". The
same field filters the list by name, so it doubles as an ordinary search.

The scoring is deliberately plain, so a person can predict it:

* a task phrase that *is* the query, or contains all of it, wins outright;
* otherwise each query word found counts: in the app's name most, then in a
  task phrase (more for an app with several such phrases), then the summary,
  then the category and description;
* words match on a light stem ("recording" finds "record", "letters" finds
  "letter") and a few everyday synonyms ("dictate" finds "speech");
* small words ("a", "the", "to", "my") count for nothing.

Ties keep the catalogue's order. wx-free and strict-typed.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

from quill.core.quillville.catalog import AppEntry

__all__ = ["FinderMatch", "filter_by_name", "find_apps"]

_STOP_WORDS = frozenset({
    "a",
    "an",
    "and",
    "app",
    "for",
    "from",
    "i",
    "in",
    "into",
    "is",
    "it",
    "me",
    "my",
    "of",
    "on",
    "or",
    "some",
    "the",
    "to",
    "want",
    "with",
    "do",
    "can",
    "how",
    "need",
    "like",
    "would",
})

#: Everyday words for the same thing, each mapped to the word the catalogue uses.
_SYNONYMS: dict[str, str] = {
    "dictate": "dictat",
    "dictation": "dictat",
    "voice": "speech",
    "talk": "speech",
    "speak": "speech",
    "transcribe": "speech",
    "audiobooks": "audiobook",
    "book": "audiobook",
    "forecast": "weather",
    "storm": "weather",
    "alert": "alert",
    "warning": "warn",
    "post": "post",
    "blog": "post",
    "mp3": "audio",
    "sound": "audio",
    "music": "audio",
    "letter": "letter",
    "mail": "mail",
    "ocr": "scan",
    "scanner": "scan",
    "paper": "scan",
    "station": "radio",
    "stations": "radio",
}

_WORD_RE = re.compile(r"[a-z0-9]+")


def _stem(word: str) -> str:
    for suffix in ("ings", "ing", "ers", "ed", "es", "er", "s"):
        if len(word) > len(suffix) + 2 and word.endswith(suffix):
            return word[: -len(suffix)]
    return word


def _terms(text: str) -> list[str]:
    out: list[str] = []
    for word in _WORD_RE.findall(text.lower()):
        if word in _STOP_WORDS:
            continue
        out.append(_SYNONYMS.get(word, _stem(word)))
    return out


def _stems(text: str) -> set[str]:
    words = set()
    for word in _WORD_RE.findall(text.lower()):
        words.add(_stem(word))
        words.add(word)
        mapped = _SYNONYMS.get(word)
        if mapped:
            words.add(mapped)
    return words


def _has(stems: set[str], term: str) -> bool:
    return term in stems or any(stem.startswith(term) for stem in stems if len(term) >= 4)


@dataclass(frozen=True, slots=True)
class FinderMatch:
    """One app that answers the query, and why."""

    app_key: str
    name: str
    score: float
    #: "QUILL Studio: record a podcast" -- the name and the phrase that matched.
    why: str


def _score(app: AppEntry, query: str, terms: list[str]) -> tuple[float, str]:
    wanted = query.strip().lower()
    best_phrase = ""
    best_phrase_hits = 0.0
    phrases_hit = 0
    total = 0.0
    for phrase in app.tasks:
        low = phrase.lower()
        if wanted and (low == wanted or (len(terms) > 1 and wanted in low)):
            return 100.0 + len(terms), phrase
        stems = _stems(phrase)
        hits = sum(1.0 for term in terms if _has(stems, term))
        if hits:
            phrases_hit += 1
        if hits > best_phrase_hits:
            best_phrase_hits, best_phrase = hits, phrase
    name_stems = _stems(app.name)
    summary_stems = _stems(app.summary)
    other_stems = _stems(app.category) | _stems(app.description)
    for term in terms:
        if _has(name_stems, term):
            total += 12.0
        elif _has(summary_stems, term):
            total += 2.0
        elif _has(other_stems, term):
            total += 0.5
    if best_phrase_hits:
        coverage = best_phrase_hits / max(len(terms), 1)
        total += 4.0 * best_phrase_hits + 6.0 * coverage
        # An app with many tasks about it is more about it than one with one.
        total += 1.5 * (phrases_hit - 1)
    reason = best_phrase or app.summary.rstrip(".")
    return total, reason


def find_apps(query: str, apps: Iterable[AppEntry], *, limit: int = 0) -> list[FinderMatch]:
    """The apps that answer *query*, best first; [] for an empty query.

    *limit* keeps the best few (0 keeps every match).
    """
    terms = _terms(query)
    if not terms and not query.strip():
        return []
    ranked: list[tuple[float, int, FinderMatch]] = []
    for index, app in enumerate(apps):
        score, reason = _score(app, query, terms)
        if score < 1.0:
            continue  # a word found only deep in a description is noise
        if reason[:2].isupper():
            why = f"{app.name}: {reason}"
        else:
            why = f"{app.name}: {reason[:1].lower()}{reason[1:]}" if reason else app.name
        ranked.append((score, index, FinderMatch(app.key, app.name, round(score, 2), why)))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    matches = [item[2] for item in ranked]
    return matches[:limit] if limit > 0 else matches


def filter_by_name(query: str, apps: Iterable[AppEntry]) -> list[AppEntry]:
    """Every app whose name contains *query* (case-insensitive); all of them when empty."""
    wanted = query.strip().lower()
    items = list(apps)
    if not wanted:
        return items
    return [app for app in items if wanted in app.name.lower() or wanted == app.key]
