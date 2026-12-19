"""Character-level rules for the RTF reader (review #2233).

Kept out of ``rtf.py`` (GATE-11). Three things Word's ordinary output depends on:

* an RTF ``\\'hh`` escape is a *byte in the document's code page*, not a code
  point -- Word's curly quotes, dashes and ellipses (``\\'93 \\'94 \\'97 \\'85``)
  used to open as invisible C1 control characters;
* ``\\u`` carries UTF-16 units, so an emoji arrives as two signed 16-bit values
  that must be paired, never written as two lone surrogates (a UTF-8 save
  raises on those);
* picture data and the left/right/first header and footer destinations are not
  body text.
"""

from __future__ import annotations

import codecs
import re

DEFAULT_CODEC = "cp1252"

#: Destinations whose content is not body text.
EXTRA_SKIP_DESTINATIONS = frozenset({
    "pict",
    "nonshppict",
    "shppict",
    "blipuid",
    "headerl",
    "headerr",
    "headerf",
    "footerl",
    "footerr",
    "footerf",
})


def single_byte_codec(rtf: str) -> str:
    """The code page the header's ansicpg control names, or cp1252."""
    match = re.search(r"\\ansicpg(\d+)", rtf[:512])
    if match:
        name = f"cp{int(match.group(1))}"
        try:
            codecs.lookup(name)
            return name
        except LookupError:
            pass
    return DEFAULT_CODEC


def utf16_unit(code: int, high: int | None) -> tuple[str, int | None]:
    """Fold one ``\\u`` UTF-16 unit in.

    Returns ``(text_to_append, pending_high_surrogate)``: a high surrogate is
    held until its low half arrives; a lone half becomes U+FFFD, and so does
    a value no code point has (``\\u99999999``, #4697 row 71).
    """
    if not 0 <= code <= 0x10FFFF:
        return chr(0xFFFD), None
    if 0xD800 <= code <= 0xDBFF:
        return "", code
    if 0xDC00 <= code <= 0xDFFF:
        if high is None:
            return chr(0xFFFD), None
        return chr(0x10000 + ((high - 0xD800) << 10) + (code - 0xDC00)), None
    return chr(code), None
