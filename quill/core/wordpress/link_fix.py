"""Replace one link address in a post's HTML, and only as a link (#4698 row 11).

Fix a Broken Link used ``str.replace`` on the whole post, so the same address
written as text ("Our old site was http://old.example") was rewritten too, and
its undo posted the whole earlier body back -- wiping any edit made on the site
in between. These two functions touch ``href`` and ``src`` attribute values and
nothing else, so a fix and its undo each change exactly the links they name.

wx-free, strict-typed.
"""

from __future__ import annotations

import html
import re

__all__ = ["replace_link"]


def replace_link(text: str, old: str, new: str) -> tuple[str, int]:
    """*text* with every ``href``/``src`` equal to *old* set to *new*, and how many.

    Matches the attribute value exactly, as written or HTML-escaped (WordPress
    stores ``&amp;`` in a query string), quoted either way. Text outside an
    attribute is never touched.
    """
    if not old:
        return text, 0
    forms = sorted({old, html.escape(old, quote=False)}, key=len, reverse=True)
    pattern = re.compile(
        r"""(?P<lead>\b(?:href|src)\s*=\s*)(?P<q>["'])(?P<value>"""
        + "|".join(re.escape(form) for form in forms)
        + r""")(?P=q)""",
        re.IGNORECASE,
    )
    count = 0

    def swap(match: re.Match[str]) -> str:
        nonlocal count
        count += 1
        escaped = match.group("value") != old
        value = html.escape(new, quote=False) if escaped else new
        return f"{match.group('lead')}{match.group('q')}{value}{match.group('q')}"

    return pattern.sub(swap, text), count
