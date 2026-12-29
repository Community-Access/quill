"""What the learner keeps: scrambled counts, and the few phrases worth suggesting.

**Counts are scrambled.** A phrase is counted under a keyed hash of its words
(HMAC-SHA256 with a random key made on this computer, which is itself kept only
inside the encrypted file), so a phrase seen fewer than :data:`SUGGEST_AFTER`
times is a number and a few dates, never words. When a phrase reaches
:data:`SUGGEST_AFTER` sightings within :data:`WITHIN_DAYS` days, the words in
hand at that moment -- the ones just typed -- are kept as a :class:`Candidate`.

**Everything fades.** A count or a candidate not seen again within
:data:`WITHIN_DAYS` days is forgotten (:meth:`SuggestionStore.prune`). At most
:data:`MAX_TRACKED` counts are kept; the one seen longest ago goes first.

**One suggestion, not five.** Typing "thank you for your help" five times
reaches the count for "thank you for", "you for your help" and the rest too.
:meth:`SuggestionStore.settle` keeps the longest: a candidate whose words sit
inside another candidate's is *absorbed* -- its words are dropped and it is
never suggested on its own while its count lasts.

**Answers stick.** Not This One and Make an Abbreviation both leave only the
phrase's scrambled number in the refused list, so it is never suggested again.

**Never written in plain text.** The whole store is serialised and handed to a
:class:`Protector` (DPAPI on Windows, this Windows account only); only the
protected token reaches the disk, through the atomic write. With no protector
the store lives in memory only (:attr:`SuggestionStore.persistent` is false). A
file that cannot be read back is moved aside, never overwritten.

Pure, wx-free and thread-safe: the learner thread counts while the UI reads.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from quill.core.error_codes import CodedError
from quill.core.expansion.suggestions.phrases import MAX_WORDS, MIN_WORDS
from quill.core.storage import quarantine_damaged, read_json_or_default, write_json_atomic

__all__ = [
    "MAX_TRACKED",
    "MAX_WORDS",
    "MIN_WORDS",
    "STORE_FILENAME",
    "SUGGEST_AFTER",
    "WITHIN_DAYS",
    "Candidate",
    "Protector",
    "SuggestionStore",
    "SuggestionStoreError",
]

STORE_FILENAME = "inkwell_suggestions.json"
#: Sightings before a phrase's words are kept and it is suggested.
SUGGEST_AFTER = 5
#: The sightings must fall within this many days; and anything unseen for this
#: long is forgotten.
WITHIN_DAYS = 14
#: The most scrambled counts kept at once.
MAX_TRACKED = 20_000
#: The most phrases kept in words at once.
MAX_CANDIDATES = 500
#: How often counting reaches the disk: not on every word.
SAVE_EVERY_SECONDS = 60.0

_FORMAT = "quill-inkwell-suggestions"
_VERSION = 1
_MINUTES_IN_WINDOW = WITHIN_DAYS * 24 * 60


class SuggestionStoreError(CodedError):
    """The suggestions file exists but cannot be decrypted or understood."""

    code = "QUILL-CORE-SUGGEST-STORE-UNREADABLE"
    user_hint = "Suggestions from your typing started empty; the old file was kept beside it."


class Protector(Protocol):
    """Encrypts text for the disk and back. DPAPI on Windows."""

    def protect(self, text: str) -> str: ...

    def unprotect(self, token: str) -> str: ...


@dataclass(slots=True)
class Candidate:
    """A phrase seen often enough to suggest, kept in words."""

    key: str
    words: tuple[str, ...]
    text: str
    count: int
    last_seen: int  # minutes since 1970
    program: str
    announced: bool = False

    def to_mapping(self) -> dict[str, object]:
        return {
            "key": self.key,
            "words": list(self.words),
            "text": self.text,
            "count": self.count,
            "last_seen": self.last_seen,
            "program": self.program,
            "announced": self.announced,
        }

    @staticmethod
    def from_mapping(raw: Any) -> Candidate | None:
        if not isinstance(raw, dict):
            return None
        words = raw.get("words")
        if not isinstance(words, list) or not MIN_WORDS <= len(words) <= MAX_WORDS:
            return None
        try:
            return Candidate(
                key=str(raw["key"]),
                words=tuple(str(w) for w in words),
                text=str(raw["text"]),
                count=int(raw["count"]),
                last_seen=int(raw["last_seen"]),
                program=str(raw.get("program", "")),
                announced=bool(raw.get("announced", False)),
            )
        except (KeyError, TypeError, ValueError):
            return None


def _contains(outer: tuple[str, ...], inner: tuple[str, ...]) -> bool:
    """Whether *inner*'s words appear, together and in order, inside *outer*."""
    size = len(inner)
    return size < len(outer) and any(
        outer[i : i + size] == inner for i in range(len(outer) - size + 1)
    )


class SuggestionStore:
    """Scrambled counts, the candidates, the refused list, and the pause."""

    def __init__(
        self,
        path: Path,
        protector: Protector | None,
        *,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._path = path
        self._protector = protector
        self._clock = clock
        self._lock = threading.RLock()
        self._secret = os.urandom(32)
        self._seen: dict[str, list[int]] = {}
        self._candidates: dict[str, Candidate] = {}
        self._refused: set[str] = set()
        self._absorbed: set[str] = set()
        self._paused_until = 0.0
        self._dirty = False
        self._saved_at = 0.0
        self.load_problem = ""
        self._load()

    # -- facts --

    @property
    def path(self) -> Path:
        return self._path

    @property
    def persistent(self) -> bool:
        """Whether what is learned survives a restart (an encrypted file is possible)."""
        return self._protector is not None

    @property
    def paused_until(self) -> float:
        with self._lock:
            return self._paused_until

    def pause_until(self, when: float) -> None:
        """Learn nothing until *when* (seconds since 1970); 0 resumes."""
        with self._lock:
            self._paused_until = max(0.0, float(when))
            self._dirty = True
            self.save()

    def paused(self, now: float | None = None) -> bool:
        with self._lock:
            return (self._clock() if now is None else now) < self._paused_until

    def pending(self) -> list[Candidate]:
        """Every phrase kept in words, the most often typed first."""
        with self._lock:
            return sorted(
                self._candidates.values(), key=lambda c: (-c.count, -c.last_seen, c.text.lower())
            )

    def get(self, key: str) -> Candidate | None:
        with self._lock:
            return self._candidates.get(key)

    def scrambled_count(self) -> int:
        """Phrases counted only as scrambled numbers, not yet kept in words."""
        with self._lock:
            return sum(1 for key in self._seen if key not in self._candidates)

    def refused_count(self) -> int:
        with self._lock:
            return len(self._refused)

    def key_of(self, words: tuple[str, ...]) -> str:
        """*words*' scrambled number: an HMAC no one without the key can reverse."""
        message = "\x1f".join(words).encode("utf-8")
        return hmac.new(self._secret, message, hashlib.sha256).hexdigest()[:32]

    # -- counting --

    def see(self, words: tuple[str, ...], text: str, program: str) -> Candidate | None:
        """One sighting of a phrase. The new candidate, when this one made it."""
        if not MIN_WORDS <= len(words) <= MAX_WORDS:
            return None
        now = int(self._clock() // 60)
        with self._lock:
            key = self.key_of(words)
            if key in self._refused:
                return None
            stamps = self._seen.pop(key, [])
            stamps.append(now)
            del stamps[:-SUGGEST_AFTER]
            self._seen[key] = stamps  # last, so the oldest-touched goes first
            self._dirty = True
            while len(self._seen) > MAX_TRACKED:
                oldest = next(iter(self._seen))
                del self._seen[oldest]
                self._absorbed.discard(oldest)
            existing = self._candidates.get(key)
            if existing is not None:
                existing.count += 1
                existing.last_seen = now
                existing.text = text
                existing.program = program or existing.program
                return None
            if key in self._absorbed or len(self._candidates) >= MAX_CANDIDATES:
                return None
            if len(stamps) < SUGGEST_AFTER or stamps[-1] - stamps[0] > _MINUTES_IN_WINDOW:
                return None
            candidate = Candidate(key, words, text, len(stamps), now, program)
            self._candidates[key] = candidate
            return candidate

    def settle(self, fresh: list[Candidate]) -> list[Candidate]:
        """Keep the longest of overlapping phrases; the new ones still standing.

        Each returned candidate is marked announced, so the sound plays once.
        """
        with self._lock:
            kept = sorted(self._candidates.values(), key=lambda c: -len(c.words))
            for short in list(kept):
                if any(_contains(long.words, short.words) for long in kept if long is not short):
                    self._candidates.pop(short.key, None)
                    self._absorbed.add(short.key)
                    kept.remove(short)
                    self._dirty = True
            new = [c for c in fresh if c.key in self._candidates and not c.announced]
            for candidate in new:
                candidate.announced = True
            if new:
                self._dirty = True
                self.save()
            return new

    def prune(self) -> bool:
        """Forget what has not been seen within :data:`WITHIN_DAYS`. Whether any went."""
        cutoff = int(self._clock() // 60) - _MINUTES_IN_WINDOW
        with self._lock:
            old = [key for key, stamps in self._seen.items() if not stamps or stamps[-1] < cutoff]
            for key in old:
                del self._seen[key]
            gone = [k for k, c in self._candidates.items() if c.last_seen < cutoff]
            for key in gone:
                del self._candidates[key]
            # An absorbed phrase with no count left may be suggested again one day.
            self._absorbed &= set(self._seen)
            changed = bool(old or gone)
            self._dirty = self._dirty or changed
            return changed

    # -- answers --

    def refuse(self, key: str) -> bool:
        """Never suggest this phrase again (Not This One, or made an abbreviation).

        Only its scrambled number is kept, in the refused list.
        """
        with self._lock:
            had = self._candidates.pop(key, None) is not None
            self._seen.pop(key, None)
            self._refused.add(key)
            self._dirty = True
            self.save()
            return had

    def drop(self, key: str) -> bool:
        """Forget this phrase and its count, without refusing it for good."""
        with self._lock:
            had = self._candidates.pop(key, None) is not None
            self._seen.pop(key, None)
            self._dirty = True
            self.save()
            return had

    def wipe(self) -> None:
        """Forget everything, in memory and on disk, and start a new key.

        What Forget Everything Learned and turning suggestions off do.
        """
        with self._lock:
            self._seen.clear()
            self._candidates.clear()
            self._refused.clear()
            self._absorbed.clear()
            self._paused_until = 0.0
            self._secret = os.urandom(32)
            self._dirty = False
            self._path.unlink(missing_ok=True)

    # -- the file --

    def save_if_due(self) -> None:
        """Write what changed, at most once every :data:`SAVE_EVERY_SECONDS`."""
        with self._lock:
            if self._dirty and time.monotonic() - self._saved_at >= SAVE_EVERY_SECONDS:
                self.save()

    def save(self) -> None:
        """Write everything now, encrypted. Nothing is written without a protector."""
        with self._lock:
            if self._protector is None:
                self._dirty = False
                return
            self.prune()
            payload = json.dumps(
                {
                    "secret": self._secret.hex(),
                    "seen": self._seen,
                    "candidates": [c.to_mapping() for c in self._candidates.values()],
                    "refused": sorted(self._refused),
                    "absorbed": sorted(self._absorbed),
                    "paused_until": self._paused_until,
                },
                ensure_ascii=False,
                separators=(",", ":"),
            )
            token = self._protector.protect(payload)
            write_json_atomic(
                self._path, {"format": _FORMAT, "version": _VERSION, "protected": token}
            )
            self._dirty = False
            self._saved_at = time.monotonic()

    def _load(self) -> None:
        if self._protector is None or not self._path.exists():
            return
        raw = read_json_or_default(self._path, None)
        try:
            document = self._decrypt(raw)
            self._secret = bytes.fromhex(str(document["secret"]))
            seen = document.get("seen", {})
            if not isinstance(seen, dict) or len(self._secret) != 32:
                raise SuggestionStoreError("The suggestions file has no counts.")
        except (SuggestionStoreError, KeyError, ValueError, TypeError) as problem:
            coded = (
                problem
                if isinstance(problem, SuggestionStoreError)
                else SuggestionStoreError("The suggestions file could not be understood.")
            )
            self.load_problem = coded.user_message()
            self._secret = os.urandom(32)
            quarantine_damaged(self._path)
            return
        for key, stamps in seen.items():
            if isinstance(stamps, list) and all(isinstance(s, int) for s in stamps):
                self._seen[str(key)] = list(stamps)[-SUGGEST_AFTER:]
        for row in document.get("candidates", []) or []:
            candidate = Candidate.from_mapping(row)
            if candidate is not None:
                self._candidates[candidate.key] = candidate
        self._refused = {str(k) for k in document.get("refused", []) or []}
        self._absorbed = {str(k) for k in document.get("absorbed", []) or []}
        try:
            self._paused_until = float(document.get("paused_until", 0.0) or 0.0)
        except (TypeError, ValueError):
            self._paused_until = 0.0
        self.prune()

    def _decrypt(self, raw: Any) -> dict[str, Any]:
        if (
            not isinstance(raw, dict)
            or raw.get("format") != _FORMAT
            or raw.get("version") != _VERSION
            or not isinstance(raw.get("protected"), str)
        ):
            raise SuggestionStoreError("The suggestions file is not in a known format.")
        assert self._protector is not None
        try:
            document = json.loads(self._protector.unprotect(raw["protected"]))
        except (OSError, ValueError, UnicodeError) as exc:
            raise SuggestionStoreError(
                "The suggestions file could not be decrypted for this account."
            ) from exc
        if not isinstance(document, dict):
            raise SuggestionStoreError("The suggestions file is empty.")
        return document
