"""Chapter titles without AI, under measurement (#4465). **Nothing in the app calls this.**

A chapter found from a transcript needs a name, and with AI off the name has
to come from the words. Tier 3 names a section from its literal opening words,
cut at 60 characters, which scores a title word overlap of about 5% against
the titles publishers wrote. This module holds the ideas that might do better,
each one a *titler*: a section's lines in, a title out (or ``None`` when the
idea has nothing to say, and the next idea is asked).

Every title, from every idea, passes :func:`tidy_title`, so an idea is judged
on what it would sound like in the app:

* 2 to 6 words, in sentence case;
* no filler ("so", "um", "you know") and no trailing "and" or "the";
* never cut in the middle of a word.

The ideas, each registered in
:data:`quill.core.podcasts.chapter_finders_experimental.FINDERS` as
``title-<name>`` over the shipped breaks:

* ``opening`` -- the shipped idea, tidied: the first sentence's first words.
* ``tfidf`` -- the section's most distinctive content words against the
  episode's other sections (TF-IDF over the episode's own sections).
* ``phrase`` -- the longest run of content words in the section's first
  sentences: a noun phrase, approximately, without a tagger.
* ``question`` -- a short question asked near the break. The host-only
  variant needs an explicit role in the feed. The first-phrase variant
  considers only the first sentence. Both otherwise use the same tidied
  opening as the other variants.
* ``entity`` -- a capitalised name repeated inside the section.

wx-free, strict-typed, pure.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from quill.core.podcasts.chapter_segment import _STOPWORDS, TimedCue, _content_words

__all__ = [
    "FILLER",
    "MAX_TITLE_WORDS",
    "MIN_TITLE_WORDS",
    "Section",
    "TITLERS",
    "Titler",
    "sections_of",
    "tidy_title",
]

MIN_TITLE_WORDS = 2
MAX_TITLE_WORDS = 6

#: Words that are filler at the start of a title, or anywhere.
FILLER: frozenset[str] = frozenset(
    "so um uh er erm ah oh hmm mm okay ok yeah yep yes well like alright right "
    "anyway anyways now and but also".split()
)

#: Filler that is two words long.
_FILLER_PAIRS: frozenset[tuple[str, str]] = frozenset({
    ("you", "know"),
    ("i", "mean"),
    ("kind", "of"),
    ("sort", "of"),
    ("all", "right"),
})

#: Filler wherever it falls, not only at the start.
_ALWAYS_FILLER: frozenset[str] = frozenset("so um uh er erm ah hmm mm".split())

#: A title may not end on one of these.
_WEAK_ENDINGS: frozenset[str] = frozenset(
    """a an and the of to in on for with or but at by from as is are was were be
    been that this these those it its it's my your our their his her so if then
    than very just really about into over what which who when where how i you we
    they he she do does did have has had not no""".split()
)

#: Lower-cased in a title unless they open it.
_COMMON: frozenset[str] = (
    _WEAK_ENDINGS
    | FILLER
    | frozenset("all some more most any every each other new good great big first last".split())
)

#: Conversational words that say nothing about a section's subject, for the
#: ideas that pick words out (TF-IDF, the phrase, the entity's partner).
_GENERIC: frozenset[str] = frozenset(
    """about actually again ahead almost along already always another anything
    around away back basically because before being believe better between
    bit come comes coming could couldn't course definitely different does
    doesn't doing done down each else enough even ever every everybody everyone
    everything exactly feel find fine folks gets getting give given goes going
    gonna gotta great guess guys happen happened happy hear hello here hey honestly
    idea into isn't keep kind kinda know last least less let's little look
    looking lots made make makes making many maybe means might more most much
    need needs never next nice nothing obviously often only other others over
    people perhaps place point pretty probably problem question quite rather
    real really same saying second seems shall should show since some someone
    something sometimes sort start started still stuff sure take talk talking
    tell than thank thanks that's then there's these thing things think those
    though thought through time times today together totally true trying turn
    until very wait want wanted wants wasn't watch week weeks went what's
    whatever whole wonderful work works world wouldn't wrong year years yesterday
    you're you've""".split()
)

_TOKEN = re.compile(r"[^\W_]+(?:['’.\-][^\W_]+)*")
_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def _tokens(text: str) -> list[str]:
    return _TOKEN.findall(text)


def _strip_filler(words: list[str]) -> list[str]:
    out: list[str] = []
    index = 0
    while index < len(words):
        low = words[index].lower()
        pair = (low, words[index + 1].lower()) if index + 1 < len(words) else None
        if pair in _FILLER_PAIRS:
            index += 2
            continue
        if low in _ALWAYS_FILLER or (not out and low in FILLER):
            index += 1
            continue
        out.append(words[index])
        index += 1
    return out


def _sentence_case(words: list[str]) -> list[str]:
    cased: list[str] = []
    for position, word in enumerate(words):
        # Long words in all-capitals transcripts sound like initials.
        # Keep short acronyms (NASA), proper names and mixed case (iOS).
        if word.isupper() and len(word) > 4:
            word = word.lower()
        if position == 0:
            cased.append(word[:1].upper() + word[1:])
        elif word.lower() == "i" or word.lower().startswith("i'"):
            cased.append("I" + word[1:])
        elif word.lower() in _COMMON:
            cased.append(word.lower())
        else:
            cased.append(word)
    return cased


def tidy_title(text: str, *, keep_question: bool = False) -> str | None:
    """*text* as a title that obeys the listening rules, or ``None``.

    Filler is dropped, the words are cut to :data:`MAX_TITLE_WORDS` at a word
    boundary, weak endings are trimmed, and the result is put in sentence case.
    Fewer than :data:`MIN_TITLE_WORDS` words left is ``None``.
    """
    words = _strip_filler(_tokens(text))[:MAX_TITLE_WORDS]
    while words and words[-1].lower() in _WEAK_ENDINGS:
        words.pop()
    if len(words) < MIN_TITLE_WORDS:
        return None
    title = " ".join(_sentence_case(words))
    return f"{title}?" if keep_question else title


# -- sections ----------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Section:
    """One section of an episode: its lines, and where it sits in the episode."""

    start_ms: int
    rows: tuple[TimedCue, ...]
    #: Every section of the episode, this one included, for ideas that compare.
    episode: tuple[tuple[TimedCue, ...], ...]
    #: The episode's lines, for ideas that look just before the break.
    all_rows: tuple[TimedCue, ...]
    #: Only cues explicitly tagged as the host, never a guessed identity.
    host_rows: tuple[TimedCue, ...] = ()

    @property
    def text(self) -> str:
        return " ".join(c.text for c in self.rows)


def sections_of(
    rows: Sequence[TimedCue], starts: Sequence[int], *, host_rows: Sequence[TimedCue] = ()
) -> list[Section]:
    """Split *rows* at *starts* (the first is 0) into sections."""
    groups: list[tuple[TimedCue, ...]] = []
    for position, start in enumerate(starts):
        end = starts[position + 1] if position + 1 < len(starts) else None
        groups.append(
            tuple(r for r in rows if r.start_ms >= start and (end is None or r.start_ms < end))
        )
    episode = tuple(groups)
    all_rows, hosts = tuple(rows), tuple(host_rows)
    return [
        Section(start, group, episode, all_rows, hosts)
        for start, group in zip(starts, groups, strict=True)
    ]


# -- the ideas ---------------------------------------------------------------------

#: A titler: one section in, a title out, or ``None`` for "nothing to say".
Titler = Callable[[Section], str | None]


def _sentences(text: str) -> list[str]:
    return [s for s in _SENTENCE.split(" ".join(text.split())) if s]


def opening_title(section: Section) -> str | None:
    """The shipped idea, tidied: the first sentence that makes a title."""
    for sentence in _sentences(section.text)[:3]:
        title = tidy_title(sentence)
        if title:
            return title
    return None


def _surface_forms(text: str) -> dict[str, str]:
    """Each content word's most common spelling in *text*, for display."""
    seen: dict[str, Counter[str]] = {}
    for token in _tokens(text):
        seen.setdefault(token.lower(), Counter())[token] += 1
    return {low: forms.most_common(1)[0][0] for low, forms in seen.items()}


def _distinctive(section: Section, count: int) -> list[str]:
    """The section's top *count* words by TF-IDF against the episode's sections."""

    def bag(text: str) -> Counter[str]:
        # The similarity scorer splits at non-ASCII letters. A title must
        # keep whole names and compounds such as Montréal and hands-free.
        return Counter(
            word
            for token in _tokens(text)
            if len(word := token.lower()) > 3 and word not in _STOPWORDS
        )

    bags = [bag(" ".join(c.text for c in group)) for group in section.episode]
    mine = bag(section.text)
    if not mine:
        return []
    total = len(bags)
    df: Counter[str] = Counter()
    for counts in bags:
        df.update(counts.keys())
    scored = sorted(
        (
            (-mine[w] * math.log((1 + total) / (1 + df[w])), w)
            for w in mine
            if mine[w] >= 2 and df[w] < total and w not in _GENERIC
        ),
    )
    return [w for _, w in scored[:count]]


def tfidf_title(section: Section, *, count: int = 3) -> str | None:
    """The *count* most distinctive words, in the order the section first says them."""
    top = _distinctive(section, count)
    if len(top) < MIN_TITLE_WORDS:
        return None
    lowered = section.text.lower()
    top.sort(key=lambda w: lowered.find(w))
    forms = _surface_forms(section.text)
    shown = [forms.get(w, w) for w in top]
    words = f"{', '.join(shown[:-1])} and {shown[-1]}" if len(shown) > 2 else " and ".join(shown)
    return tidy_title(words)


def phrase_title(section: Section, *, sentences: int = 4) -> str | None:
    """The longest run of content words in the first sentences."""
    best: list[str] = []
    for sentence in _sentences(section.text)[:sentences]:
        run: list[str] = []
        for word in [*_strip_filler(_tokens(sentence)), ""]:
            low = word.lower()
            if word and low not in _COMMON | _GENERIC and len(low) > 2:
                run.append(word)
                continue
            if len(run) > len(best):
                best = run
            run = []
    if len(best) < MIN_TITLE_WORDS:
        return None
    return tidy_title(" ".join(best))


#: How far either side of a break a question may be asked, to name the section.
_QUESTION_BEFORE_MS = 20_000
_QUESTION_AFTER_MS = 60_000


def question_title(section: Section) -> str | None:
    """A short question asked just before or soon after the break."""
    return _question(section.start_ms, section.all_rows)


def host_question_title(section: Section) -> str | None:
    """Only accept an explicit host role, wherever the feed supplied one."""
    return _question(section.start_ms, section.host_rows)


def _question(start_ms: int, rows: Sequence[TimedCue]) -> str | None:
    near = [
        r
        for r in rows
        if start_ms - _QUESTION_BEFORE_MS <= r.start_ms
        and r.start_ms <= start_ms + _QUESTION_AFTER_MS
    ]
    for sentence in _sentences(" ".join(r.text for r in near)):
        if not sentence.endswith("?"):
            continue
        words = _strip_filler(_tokens(sentence))
        if not MIN_TITLE_WORDS + 1 <= len(words) <= MAX_TITLE_WORDS:
            continue
        if not _content_words(sentence):
            continue
        title = tidy_title(sentence, keep_question=True)
        if title and len(title.split()) == len(words):
            return title
    return None


def _entities(text: str) -> Counter[str]:
    """Capitalised names, one to three words, not counting a sentence's first word."""
    found: Counter[str] = Counter()
    for sentence in _sentences(text):
        tokens = _tokens(sentence)
        run: list[str] = []
        for position, token in enumerate([*tokens, ""]):
            proper = (
                position > 0
                and token[:1].isupper()
                and token.lower() not in _COMMON | _GENERIC
                and token.lower() != "i"
                and not token.lower().startswith("i'")
            )
            if proper and len(run) < 3:
                run.append(token)
                continue
            if run:
                found[" ".join(run)] += 1
            run = [token] if proper else []
    return found


def entity_title(section: Section) -> str | None:
    """A name said at least twice in the section, more there than elsewhere."""
    mine = _entities(section.text)
    if not mine:
        return None
    # Preserve section boundaries. Joining two capitalised runs can make
    # a repeated name disappear from the episode's count.
    everywhere: Counter[str] = Counter()
    for group in section.episode:
        everywhere.update(_entities(" ".join(c.text for c in group)))
    ranked = sorted(
        (
            (-(count * count / everywhere[name]), -count, name)
            for name, count in mine.items()
            if count >= 2
        ),
    )
    if not ranked:
        return None
    name = ranked[0][2]
    if len(name.split()) >= MIN_TITLE_WORDS:
        return tidy_title(name)
    extra = next(
        (w for w in _distinctive(section, 3) if w not in name.lower()),
        None,
    )
    if extra is None:
        return None
    forms = _surface_forms(section.text)
    return tidy_title(f"{name} and {forms.get(extra, extra)}")


def first_of(*titlers: Titler) -> Titler:
    """Ask each titler in turn; the first title wins."""

    def _title(section: Section) -> str | None:
        for titler in titlers:
            title = titler(section)
            if title:
                return title
        return None

    return _title


#: Every idea, each falling back to the tidied opening when it has nothing.
TITLERS: dict[str, Titler] = {
    "opening": opening_title,
    "tfidf": first_of(tfidf_title, opening_title),
    "tfidf-2": first_of(lambda s: tfidf_title(s, count=2), opening_title),
    "phrase": first_of(phrase_title, opening_title),
    "first-phrase": first_of(lambda s: phrase_title(s, sentences=1), opening_title),
    "host-question": first_of(host_question_title, opening_title),
    "question": first_of(question_title, opening_title),
    "entity": first_of(entity_title, opening_title),
    "entity+tfidf": first_of(entity_title, tfidf_title, opening_title),
}
