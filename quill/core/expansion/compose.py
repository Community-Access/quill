"""An entry's template as the form and the typing should see it.

Three things happen between an entry as stored and the template the fill-in
form reads, and every product does them the same way by calling
:func:`entry_template`:

1. a pattern trigger's captured parts fill ``${capture:N}``;
2. ``${abbr:name}`` and ``${snippet:name}`` bring in the entries they name
   (:mod:`.nesting`), so a field used in both is asked once;
3. a loop or a too-deep nest is refused, with the sentence to say.

Pure and wx-free.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from quill.core.expansion.nesting import Lookup, has_nesting, inline_or_problem
from quill.core.expansion.triggers import apply_captures

if TYPE_CHECKING:
    from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
    from quill.core.snippets import SnippetLibrary


def library_lookup(
    library: AbbreviationLibrary | None,
    snippet_library: SnippetLibrary | None = None,
) -> Lookup:
    """``(kind, name) -> text`` over the libraries at hand.

    An abbreviation is found by any of its plain triggers (disabled entries
    too: nesting a signature you switched off from typing is still a fair
    thing to want). A snippet is found by its trigger or its name, and its
    choices are converted to the abbreviation grammar on the way in.
    """

    def _lookup(kind: str, name: str) -> str | None:
        folded = name.strip().casefold()
        if not folded:
            return None
        if kind == "abbr" and library is not None:
            from quill.core.expansion.triggers import literal_triggers

            for entry in library.abbreviations:
                if any(t.casefold() == folded for t in literal_triggers(entry)):
                    return entry.expansion
            return None
        if kind == "snippet" and snippet_library is not None:
            from quill.core.expansion.fields import from_snippet_body

            for snippet in snippet_library.snippets:
                if folded in (snippet.trigger.strip().casefold(), snippet.name.strip().casefold()):
                    return from_snippet_body(snippet.body)
        return None

    return _lookup


def compose(
    text: str,
    lookup: Lookup | None = None,
    *,
    captures: Sequence[str] = (),
    inside: str = "",
) -> tuple[str, str]:
    """``(template, problem)`` for raw entry text; *problem* is ``""`` when fine.

    *inside* is the trigger of the entry the text belongs to, so a loop back to
    it is refused at the first step.
    """
    text = apply_captures(text, captures)
    if lookup is None or not has_nesting(text):
        return text, ""
    return inline_or_problem(text, lookup, inside=inside)


def entry_template(
    entry: Abbreviation,
    library: AbbreviationLibrary | None,
    *,
    snippet_library: SnippetLibrary | None = None,
    captures: Sequence[str] = (),
) -> tuple[str, str]:
    """``(template, problem)`` for *entry*: what the form asks and the text types."""
    lookup = library_lookup(library, snippet_library)
    inside = "" if entry.pattern else entry.abbreviation
    return compose(entry.expansion, lookup, captures=captures, inside=inside)
