"""Nesting: ``${abbr:sig}`` puts another entry inside this one (parity 4.5).

The nested entry comes in with its own fields, and a field used in both is
asked once -- inlining happens *before* the form is built, so the shared form
sees one template and collapses the repeat the way it always has.

``${abbr:name}`` names an abbreviation by its trigger; ``${snippet:name}`` a
snippet by its trigger or its name, where the snippet library is at hand.

Three guards:

* nesting stops after :data:`MAX_DEPTH` levels;
* a loop (A includes B includes A) is refused with a sentence that says which
  entries form it (:class:`NestingError`);
* deleting an entry that others use warns first (:func:`delete_warning`).

Pure and wx-free. Lookups are passed in, so this module never imports a
library.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable

from quill.core.error_codes import CodedError

#: How deep one entry may nest others.
MAX_DEPTH = 5

NEST_TOKEN = re.compile(r"\$\{(abbr|snippet):([^{}]*)\}")

#: ``(kind, name) -> text`` or None when there is no such entry.
Lookup = Callable[[str, str], str | None]


class NestingError(CodedError):
    """A nested entry that cannot be expanded; the message is spoken."""

    code = "QUILL-CORE-EXPANSION-NESTING-REFUSED"
    user_hint = "Edit the entry so it does not include itself, or nests fewer levels."


def has_nesting(text: str) -> bool:
    return NEST_TOKEN.search(text) is not None


def inline_nested(
    text: str, lookup: Lookup, *, max_depth: int = MAX_DEPTH, inside: str = ""
) -> str:
    """*text* with every ``${abbr:...}`` / ``${snippet:...}`` replaced by that entry.

    An entry that does not exist stays exactly as written, so the gap is
    visible. Raises :class:`NestingError` for a loop or for nesting deeper than
    *max_depth*. *inside* names the abbreviation *text* belongs to, so an entry
    that includes itself, however indirectly, is caught at once.
    """
    if not has_nesting(text):
        return text
    start = (f"abbr:{inside.strip().casefold()}",) if inside.strip() else ()
    names = (inside.strip(),) if inside.strip() else ()
    return _inline(text, lookup, max_depth, start, names)


def _inline(
    text: str, lookup: Lookup, budget: int, path: tuple[str, ...], names: tuple[str, ...]
) -> str:
    def _one(match: re.Match[str]) -> str:
        kind, name = match.group(1), match.group(2).strip()
        key = f"{kind}:{name.casefold()}"
        if key in path:
            chain = " includes ".join([*names, name])
            raise NestingError(f"{name} includes itself: {chain}.")
        body = lookup(kind, name)
        if body is None:
            return match.group(0)
        if budget <= 0:
            raise NestingError(f"Entries can nest at most {MAX_DEPTH} levels deep.")
        return _inline(body, lookup, budget - 1, (*path, key), (*names, name))

    return NEST_TOKEN.sub(_one, text)


def inline_or_problem(text: str, lookup: Lookup, *, inside: str = "") -> tuple[str, str]:
    """``(text, problem)``: the inlined text, or the original and why not."""
    try:
        return inline_nested(text, lookup, inside=inside), ""
    except NestingError as error:
        return text, str(error.args[0])


def nesting_problems(text: str, lookup: Lookup) -> list[str]:
    """Loops, depth and missing entries in *text*, said in words."""
    problems: list[str] = []
    for match in NEST_TOKEN.finditer(text):
        kind, name = match.group(1), match.group(2).strip()
        if not name:
            problems.append(f"{match.group(0)} needs the name of an entry")
        elif lookup(kind, name) is None:
            what = "abbreviation" if kind == "abbr" else "snippet"
            problems.append(f"there is no {what} called {name}")
    _text, problem = inline_or_problem(text, lookup)
    if problem:
        problems.append(problem)
    return problems


def nested_names(text: str) -> list[tuple[str, str]]:
    """``[(kind, name)]`` for every entry *text* includes directly."""
    return [(m.group(1), m.group(2).strip()) for m in NEST_TOKEN.finditer(text)]


def users_of(name: str, entries: Iterable[tuple[str, str]], *, kind: str = "abbr") -> list[str]:
    """The triggers of entries whose text includes *name*.

    *entries* is ``(trigger, text)`` pairs.
    """
    folded = name.casefold()
    found: list[str] = []
    for trigger, text in entries:
        if trigger.casefold() == folded:
            continue
        if any(k == kind and n.casefold() == folded for k, n in nested_names(text)):
            found.append(trigger)
    return found


def delete_warning(name: str, entries: Iterable[tuple[str, str]], *, kind: str = "abbr") -> str:
    """ "sig is used by 4 other abbreviations", or ``""`` when nothing uses it."""
    count = len(users_of(name, entries, kind=kind))
    if not count:
        return ""
    noun = "abbreviation" if kind == "abbr" else "snippet"
    plural = "" if count == 1 else "s"
    return f"{name} is used by {count} other {noun}{plural}"
