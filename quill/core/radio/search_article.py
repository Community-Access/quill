"""A station search that found nothing, tried again without a leading article.

Directories match a name as one phrase, so "The Ride Radio" finds nothing when
the station is listed as "Ride Radio" (#5317). Pure: no requests are made here.
"""

from __future__ import annotations

import re

_ARTICLE = re.compile(r"(?:the|an|a)\s+(?=\S)", re.IGNORECASE)


def without_article(query: str) -> str:
    """*query* without its leading The, A or An, or ``""`` when it has none to lose."""
    typed = query.strip()
    match = _ARTICLE.match(typed)
    return typed[match.end() :] if match else ""


def shorter_name_note(typed: str, shorter: str) -> str:
    """Said once, in front of the results, when the shorter name is what matched."""
    return f"Nothing matched {typed}; showing results for {shorter}. "
