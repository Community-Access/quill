"""Make text safe to put in an XML document, because .docx is XML (#1500).

Word files are zipped XML, and XML 1.0 cannot represent most control
characters at all -- not escaped, not encoded, not at any cost. `lxml` enforces
that at the point of assignment, so a single stray NUL or 0x01 anywhere in a
document turned Save into::

    ValueError: All strings must be XML compatible: Unicode or ASCII,
    no NULL bytes or control characters

which reached the user as a crash *while saving*, the one moment an editor must
never fail. They arrive by the routes nobody inspects: a paste out of a terminal
or a PDF, a dictation or AI bridge that returned a framing byte, a file recovered
from a damaged disk.

The rule is Unicode's, not ours: a character that cannot be written is dropped,
because there is no third option -- the alternative to dropping it is not
keeping it, it is failing to save the file. What can be done honestly is to
**say how many went**, which :func:`strip_xml_incompatible` reports so a caller
can tell the user rather than quietly changing their document.

Tab, newline and carriage return are the three control characters XML does
allow, and they are the three that carry meaning in prose, so they stay.
"""

from __future__ import annotations

import re

__all__ = [
    "count_xml_incompatible",
    "is_xml_compatible",
    "mark_xml_incompatible",
    "strip_xml_incompatible",
]

# The complement of the XML 1.0 Char production, shared by every output policy.
# Tab, LF, CR and the entire supplementary planes are legal characters.
_INCOMPATIBLE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def is_xml_compatible(text: str) -> bool:
    """Whether *text* can be written into an XML document unchanged."""
    return _INCOMPATIBLE.search(text) is None


def count_xml_incompatible(text: str) -> int:
    """How many characters of *text* XML cannot represent."""
    return sum(1 for _ in _INCOMPATIBLE.finditer(text))


def mark_xml_incompatible(text: str) -> tuple[str, int]:
    """Substitute U+FFFD so text on either side never joins into new markup."""
    return _INCOMPATIBLE.subn("\ufffd", text)


def strip_xml_incompatible(text: str) -> tuple[str, int]:
    """``(text without the characters XML cannot hold, how many were removed)``.

    The count is the point. Dropping a NUL is invisible on the page and in the
    ear -- it has no glyph and the reader says nothing for it -- so a save that
    silently rewrote somebody's document would be indistinguishable from one
    that did not. The caller says the number.
    """
    return _INCOMPATIBLE.subn("", text)
