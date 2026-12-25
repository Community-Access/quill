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

__all__ = ["replace_link", "rewrite_links"]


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


def rewrite_links(text: str, source_url: str, target_url: str) -> str:
    """Every link to *source_url* in *text* pointed at *target_url* instead.

    Both schemes of the source address are rewritten, and so is the escaped
    form (``https:\\/\\/``) that block attributes use.
    """
    source = source_url.rstrip("/")
    target = target_url.rstrip("/")
    if not source or source == target or not text:
        return text
    rest = source.split("://", 1)[-1]
    for scheme in ("https", "http"):
        plain = f"{scheme}://{rest}"
        for old, new in ((plain, target), (plain.replace("/", "\\/"), target.replace("/", "\\/"))):
            # The target is words, not a pattern: its backslashes are doubled so
            # re.sub writes them as they are.
            text = re.sub(re.escape(old) + _ADDRESS_ENDS, new.replace("\\", "\\\\"), text)
    return text


#: The source address has ended: what follows cannot continue its host, port or path
#: segment. A full stop is an end unless a letter or digit follows it. An address
#: that merely starts the same (``a.example.org`` for ``a.example``, another port,
#: ``/blogging`` for ``/blog``) is somebody else's and stays (#4689 row 56).
_ADDRESS_ENDS = r"(?![A-Za-z0-9_~%:@-]|\.[A-Za-z0-9])"
