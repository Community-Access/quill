"""Does a post's text use one particular media file? (#3288, #3346)

A file is used where its exact address appears -- or one of its sized copies
(``-300x200``, ``-scaled``, ``-rotated``) -- or where its ``wp-image-<id>``
class or a block's own ``id`` names it. A stem *substring* is not enough:
``.../logo`` is inside ``.../logo-dark.png``, so a file called logo looked used
wherever another file starting with the same letters was, and a file that was
unused was never reported.
"""

from __future__ import annotations

import re
from functools import lru_cache


def stem_pattern(old_url: str) -> re.Pattern[str]:
    """The old file's address, its sized copies (``-300x200``, ``-scaled``) and escaped form."""
    base, _dot, ext = old_url.rpartition(".")
    if not base:
        return re.compile(re.escape(old_url))
    tail = r"(?:-\d+x\d+|-scaled|-rotated)*\." + re.escape(ext)
    plain = re.escape(base) + tail
    escaped = re.escape(base.replace("/", "\\/")) + tail
    return re.compile(f"(?:{plain}|{escaped})", re.IGNORECASE)


@lru_cache(maxsize=1024)
def media_use_pattern(url: str, media_id: int = 0) -> re.Pattern[str]:
    """Matches text that uses this file: its address, a sized copy, or its id."""
    parts: list[str] = []
    if url:
        parts.append(stem_pattern(url).pattern)
    if media_id > 0:
        parts.append(rf"\bwp-image-{int(media_id)}\b")
        parts.append(
            r"<!--\s*wp:(?:image|audio|video|file|cover|media-text|gallery)\b[^>]*?"
            rf'"(?:id|mediaId)"\s*:\s*{int(media_id)}\b'
        )
    if not parts:
        return re.compile(r"(?!)")
    return re.compile("|".join(f"(?:{part})" for part in parts), re.IGNORECASE)
