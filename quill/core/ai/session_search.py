"""Find in all saved conversations (#2535).

A person who remembers "the answer about the regex" cannot scan a list of
conversation titles by eye. This searches the text of every saved conversation
(:mod:`quill.core.ai.sessions`, the ``ai-sessions`` folder both editors' AI
Conversation windows and Ask Quill write) and gives each match back as a
sentence: the conversation's title, when the message was said, and the words
around the match -- "Build, yesterday 10:42: ...the database migration ran...".

* **Every branch.** A saved session is a tree of turns; the search reads every
  turn in the tree, not only the branch the conversation was last on. A match
  on another branch opens *on that branch* (:func:`open_on_branch`).
* **All the words, in any order.** The query is split into words and a message
  matches when it contains every one, whatever the case. Words inside double
  quotes are searched for as one phrase.
* **In the background, and stoppable.** :func:`search_sessions` reads one file
  at a time and asks *should_stop* between files, so it is cancelled within one
  file's read. It reports how far it has got through *on_progress*; the window
  turns that into a sentence every ten seconds (:func:`progress_sentence`).
* **Kept for ten minutes.** :class:`ResultCache` holds the last finished search
  so that somebody who moved away -- to read a result, or because a search of a
  thousand conversations was slow -- finds it still there, and stale results
  are not shown as if they were fresh.

Nothing is sent anywhere: the files are on this computer.

The idea of searching every saved chat and opening at the matching message
comes from Kelly Ford's The Chat Place (MIT, TheIdeaPlace); it is written here
in QUILL's own code, none of it copied.

wx-free and strict-typed.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from quill.core.ai import sessions as store

__all__ = [
    "KEEP_SECONDS",
    "MAX_HITS",
    "PROGRESS_SECONDS",
    "ResultCache",
    "SearchHit",
    "SearchResult",
    "hit_sentence",
    "open_on_branch",
    "progress_sentence",
    "query_terms",
    "result_sentence",
    "search_sessions",
    "said_when",
]

#: How long a finished search is kept for somebody who moved away.
KEEP_SECONDS = 600
#: How often a running search says how far it has got.
PROGRESS_SECONDS = 10
#: The most matches one search returns; the sentence says when there were more.
MAX_HITS = 200

_SNIPPET_BEFORE = 40
_SNIPPET_AFTER = 80
_QUOTED = re.compile(r'"([^"]+)"')
_SPEAKERS = {store.ROLE_USER: "You", store.ROLE_ASSISTANT: "AI"}


@dataclass(frozen=True, slots=True)
class SearchHit:
    """One message that matched."""

    session_id: str
    title: str
    turn_id: str
    role: str
    created_at: str
    snippet: str


@dataclass(frozen=True, slots=True)
class SearchResult:
    """What a search found, and how far it got."""

    query: str
    hits: tuple[SearchHit, ...] = ()
    searched: int = 0  # conversations read
    total: int = 0  # conversations there were to read
    stopped: bool = False
    more: bool = False  # there were more than MAX_HITS matches


def query_terms(query: str) -> tuple[str, ...]:
    """The words and quoted phrases of *query*, case-folded, each once."""
    text = " ".join(str(query or "").split())
    phrases = [match.group(1).strip() for match in _QUOTED.finditer(text)]
    rest = _QUOTED.sub(" ", text).replace('"', " ")
    terms: list[str] = []
    for term in [*phrases, *rest.split()]:
        folded = term.casefold()
        if folded and folded not in terms:
            terms.append(folded)
    return tuple(terms)


def _snippet(text: str, terms: tuple[str, ...]) -> str:
    """The words around the first term that appears, on one line, with dots
    where the message goes on before or after."""
    flat = " ".join(text.split())
    folded = flat.casefold()
    found = [folded.find(term) for term in terms if term in folded]
    at = min(found) if found else 0
    start = max(0, at - _SNIPPET_BEFORE)
    end = min(len(flat), at + _SNIPPET_AFTER)
    if start > 0:
        space = flat.find(" ", start)
        start = space + 1 if 0 <= space < at else start
    if end < len(flat):
        space = flat.rfind(" ", at, end)
        end = space if space > at else end
    return ("..." if start > 0 else "") + flat[start:end] + ("..." if end < len(flat) else "")


def search_sessions(
    directory: Path,
    query: str,
    *,
    should_stop: Callable[[], bool] | None = None,
    on_progress: Callable[[int, int], None] | None = None,
) -> SearchResult:
    """Search every saved conversation in *directory* for *query*.

    Newest conversation first; inside one, messages in the order they were
    said, every branch included. A file that is damaged or is not a session is
    skipped. Returns what was found so far when *should_stop* says to stop.
    """
    terms = query_terms(query)
    try:
        paths = sorted(
            Path(directory).glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True
        )
    except OSError:
        paths = []
    total = len(paths)
    if not terms:
        return SearchResult(query=query, total=total)
    hits: list[SearchHit] = []
    searched = 0
    more = False
    for path in paths:
        if should_stop is not None and should_stop():
            return SearchResult(query, tuple(hits), searched, total, stopped=True, more=more)
        try:
            session = store.load_session(path.stem, directory=Path(directory))
        except (ValueError, OSError):
            session = None
        searched += 1
        if on_progress is not None:
            on_progress(searched, total)
        if session is None:
            continue
        for turn in session.turns:
            if turn.role not in _SPEAKERS:
                continue
            folded = turn.text.casefold()
            if not all(term in folded for term in terms):
                continue
            if len(hits) >= MAX_HITS:
                more = True
                break
            hits.append(
                SearchHit(
                    session.session_id,
                    session.title,
                    turn.turn_id,
                    turn.role,
                    turn.created_at,
                    _snippet(turn.text, terms),
                )
            )
        if more:
            break
    return SearchResult(query, tuple(hits), searched, total, more=more)


# --------------------------------------------------------------------------- #
# Sentences
# --------------------------------------------------------------------------- #


def said_when(created_at: str, now: datetime | None = None) -> str:
    """ "today 10:42", "yesterday 10:42", "12 March 10:42", "12 March 2025 10:42".

    *created_at* is the stored ISO time (UTC); it is said in local time. A
    time that cannot be read is said as nothing.
    """
    try:
        then = datetime.fromisoformat(created_at)
    except (TypeError, ValueError):
        return ""
    current = now or datetime.now().astimezone()
    if then.tzinfo is not None:
        then = then.astimezone(current.tzinfo) if current.tzinfo else then.astimezone()
    clock = f"{then.hour}:{then.minute:02d}"
    day = then.date()
    today = current.date()
    if day == today:
        return f"today {clock}"
    if day == today - timedelta(days=1):
        return f"yesterday {clock}"
    date = f"{then.day} {then.strftime('%B')}"
    if then.year != current.year:
        date += f" {then.year}"
    return f"{date} {clock}"


def hit_sentence(hit: SearchHit, now: datetime | None = None) -> str:
    """One result row: "Build, yesterday 10:42, AI: ...the migration ran..."."""
    when = said_when(hit.created_at, now)
    lead = ", ".join(part for part in (hit.title, when, _SPEAKERS.get(hit.role, "")) if part)
    return f"{lead}: {hit.snippet}"


def _conversations(count: int) -> str:
    return f"{count} conversation{'' if count == 1 else 's'}"


def progress_sentence(searched: int, total: int) -> str:
    """What a running search says every ten seconds."""
    if searched <= 0:
        return f"Searching {_conversations(total)}."
    return f"Searching {_conversations(total)}. {searched} done."


def result_sentence(result: SearchResult) -> str:
    """What a finished (or stopped) search says, once."""
    count = len(result.hits)
    matches = f"{count} match{'' if count == 1 else 'es'}"
    if result.stopped:
        return (
            f"Stopped after {result.searched} of {_conversations(result.total)}. {matches} so far."
        )
    if result.total == 0:
        return "There are no saved conversations to search."
    if count == 0:
        return f"No matches in {_conversations(result.total)}."
    if result.more:
        return f"More than {count} matches. The first {count} are listed; add a word to narrow it."
    return f"{matches} in {_conversations(result.total)}."


# --------------------------------------------------------------------------- #
# Opening a match
# --------------------------------------------------------------------------- #


def open_on_branch(
    session: store.WritingSession, turn_id: str
) -> tuple[store.WritingSession, int] | None:
    """*session* on the branch that holds *turn_id*, and where the turn sits.

    Returns ``(session, index)``: the session with its tip moved (if it had to
    be) to the end of the branch the turn is on, and the turn's index among
    the messages of that branch, counting from 0. ``None`` when the turn is no
    longer in the session (it was deleted since the search).

    The branch the conversation was last on is kept when the turn is on it.
    Otherwise the tip goes to the newest end below the turn, so the whole of
    that branch is shown and a new message carries *it* on.
    """
    if session.turn(turn_id) is None:
        return None
    path = store.current_path(session)
    if not any(turn.turn_id == turn_id for turn in path):
        tip = turn_id
        while True:
            children = session.children(tip)
            if not children:
                break
            tip = max(children, key=lambda turn: turn.created_at).turn_id
        session = store.resume(session, tip)
        path = store.current_path(session)
    shown = [turn for turn in path if turn.role in _SPEAKERS and turn.text.strip()]
    for index, turn in enumerate(shown):
        if turn.turn_id == turn_id:
            return session, index
    return None


# --------------------------------------------------------------------------- #
# Keeping the last search
# --------------------------------------------------------------------------- #


@dataclass(slots=True)
class ResultCache:
    """The last finished search, for :data:`KEEP_SECONDS` after it finished."""

    result: SearchResult | None = None
    finished_at: float = 0.0
    keep_seconds: float = field(default=KEEP_SECONDS)

    def keep(self, result: SearchResult, now: float) -> None:
        self.result = result
        self.finished_at = now

    def recall(self, now: float) -> SearchResult | None:
        """The kept search, or ``None`` once it is older than the keep time."""
        if self.result is None:
            return None
        if now - self.finished_at > self.keep_seconds:
            self.result = None
            return None
        return self.result

    def clear(self) -> None:
        self.result = None
