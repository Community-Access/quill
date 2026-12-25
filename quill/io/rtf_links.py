"""Find RTF hyperlink fields in one pass (#4713 row 39).

The reader used to find ``{\\field{\\*\\fldinst HYPERLINK "url"}{\\fldrslt text}}``
with one regular expression whose address was ``[^"]*`` and whose text was a
lazy ``.*?`` up to the closing ``}}``. On a file that opens many fields and
never closes them -- a damaged export, a truncated download, or one built to
do exactly this -- every field start scanned to the end of the file looking
for a quote or a ``}}`` that was not there: quadratic work, on the thread
that opens the document, with the editor frozen for as long as it took.

This scanner does the same job in linear time. It finds each field start with
``str.find``, reads the head with an anchored pattern whose address is
bounded, and looks for the closing ``}}`` with ``str.find``. The two things a
complete field needs after its head -- a closing quote and a closing ``}}`` --
are each searched for once: when one is missing from here to the end of the
file it is missing for every later field too, so the scan stops and the rest
of the text is passed through as it is. An incomplete field is not a link; it
stays ordinary RTF for the reader, which already tolerates unbalanced groups.

A complete field is replaced exactly as the old expression replaced it: same
groups, first closing ``}}`` after the result text, scanning resumed after it.
"""

from __future__ import annotations

import re
from collections.abc import Callable

__all__ = ["MAX_LINK_ADDRESS", "replace_hyperlink_fields"]

#: The longest address read as a link. Browsers stop near two thousand
#: characters and servers near eight; nothing a person can follow is longer.
MAX_LINK_ADDRESS = 8192

_START = "{\\field{\\*\\fldinst"
_HEAD_RE = re.compile(
    r"\{\\field\{\\\*\\fldinst\s*HYPERLINK\s*\"([^\"]{0,"
    + str(MAX_LINK_ADDRESS)
    + r"})\"\s*\}\{\\fldrslt\s*"
)
_CLOSE = "}}"


def replace_hyperlink_fields(rtf: str, replace: Callable[[str, str], str]) -> str:
    """*rtf* with each complete hyperlink field replaced by ``replace(address, result)``.

    *result* is the field's result text as raw RTF, as the old expression's
    second group was.
    """
    start = rtf.find(_START)
    if start < 0:
        return rtf
    out: list[str] = []
    done = 0
    quote = -1  # the next quote at or after ``start``, found once and reused
    while start >= 0:
        head = _HEAD_RE.match(rtf, start)
        if head is None:
            if quote < start:
                quote = rtf.find('"', start)
                if quote < 0:
                    break  # no quote from here on: no later field has an address
            start = rtf.find(_START, start + 1)
            continue
        close = rtf.find(_CLOSE, head.end())
        if close < 0:
            break  # no closing braces from here on: no later field is complete
        out.append(rtf[done:start])
        out.append(replace(head.group(1), rtf[head.end() : close]))
        done = close + len(_CLOSE)
        start = rtf.find(_START, done)
    out.append(rtf[done:])
    return "".join(out)
