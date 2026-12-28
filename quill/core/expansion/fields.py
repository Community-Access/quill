"""Expansions that ask you something before they finish.

A signature or an address is the same every time, and a plain expansion is
perfect for it. A letter opening, a bug report, a booking confirmation is *not*:
it is the same except for a name, a date, a reference number. Without a way to
ask, those become "expand, then arrow back through the text hunting for the bits
to change", which is exactly the fiddly work an expander is supposed to remove --
and it is worse for someone reviewing by ear.

A field is written ``${field:Label}``, or ``${field:Label=default}`` to offer a
starting value. ``${input:Label}`` is the same field in the spelling QUILL's
snippets use, so a blank copied from a snippet into an abbreviation still
asks. The same label used twice is asked once and filled everywhere, so a name
typed in the greeting also lands in the sign-off.

The whole language -- multi-line boxes, numbers, dates, multi-select choices,
optional and conditional sections, calculations and repeating rows -- is
parsed by :mod:`quill.core.expansion.template`; this module is the small,
stable surface the fill-in form and older callers use.

Pure and wx-free: this module finds the fields and fills them in. Asking is the
UI's job (:mod:`quill.ui.fill_in_dialog`), so QUILL's editor, QUILL Lite and
Quill Inkwell ask the same way from the same definition.
"""

from __future__ import annotations

import re

from quill.core.expansion.template import PICK_SEPARATOR, FieldSpec, _parse_choices
from quill.core.expansion.template_fill import default_values, form_specs, needs_form, render

__all__ = [
    "PICK_SEPARATOR",
    "FieldSpec",
    "default_values",
    "fill_fields",
    "from_snippet_body",
    "has_fields",
    "parse_fields",
]


def has_fields(expansion: str) -> bool:
    """Whether *expansion* asks for anything (a field, a choice, a section...)."""
    return needs_form(expansion)


#: A snippet's own placeholders (``quill.core.snippets``): ``${choice:A|B|C}``
#: lists options only, and ``${name:x}`` is its other spelling of an input.
_SNIPPET_CHOICE_RE = re.compile(r"\$\{choice:([^}]*)\}")
_SNIPPET_NAME_RE = re.compile(r"\$\{name:([^}=]+)\}")


def from_snippet_body(body: str) -> str:
    """A snippet body in this module's grammar, so the shared form asks it right.

    Snippets write a choice as ``${choice:A|B|C}``, every part an option, while
    an abbreviation writes ``${choice:Label|a|b}``. Read with this module's rule,
    a snippet's first option became the question and could never be chosen.
    Each snippet choice gets a label made of its options ("A, B or C"), so two
    identical choices are still asked once and every option stays an option.
    Only a snippet body is ever passed here; an abbreviation keeps its own
    labelled grammar untouched.
    """

    def _choice(match: re.Match[str]) -> str:
        options = _parse_choices(match.group(1))
        if not options:
            return match.group(0)
        label = options[0] if len(options) == 1 else ", ".join(options[:-1]) + " or " + options[-1]
        return "${choice:" + label + "|" + "|".join(options) + "}"

    body = _SNIPPET_NAME_RE.sub(lambda m: "${input:" + m.group(1) + "}", body)
    return _SNIPPET_CHOICE_RE.sub(_choice, body)


def parse_fields(expansion: str, answers: dict[str, str] | None = None) -> list[FieldSpec]:
    """Every distinct question in *expansion*, in the order they are first asked.

    Repeats collapse onto the first occurrence, and the first non-empty default
    wins -- so a template can give the default once and reuse the field bare.
    *answers* carries how many rows each repeating section has.
    """
    return form_specs(expansion, answers)


def fill_fields(expansion: str, values: dict[str, str]) -> str:
    """Replace every field in *expansion* with its value from *values*.

    *values* is keyed by :attr:`FieldSpec.key`. A field with no value falls back
    to its default, and then to the empty string: a half-answered form should
    leave a gap, never the literal ``${field:...}`` text, which would be both
    ugly and confusing to hear read back. Sections, calculations and rows are
    worked out too; other variables (``${date}``, ``${cursor}``) are left for
    the next stage.
    """
    return render(expansion, values)
