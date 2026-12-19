"""Keep source when Markdown conversion would discard authored markup."""

import re

_RAW_HTML_FALLBACK_TAGS = (
    "<table",
    "<tr",
    "<td",
    "<th",
    "<figure",
    "<figcaption",
    "<iframe",
    "<svg",
    "<math",
    "<form",
    "<input",
    "<textarea",
    "<select",
    "<video",
    "<audio",
)


def needs_source(body_html: str) -> bool:

    lowered = body_html.lower()
    if "<!-- wp:" in lowered or re.search(r"\[/?[a-z][\w-]*(?:\s+[^\]]*)?\](?!\()", lowered):
        return True
    return any(tag in lowered for tag in _RAW_HTML_FALLBACK_TAGS)
