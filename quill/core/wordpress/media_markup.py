"""The markup that puts a sound, a video or a document from the library at the caret.

Moved out of the Media Library window so it is wx-free and can be tested as
data. The title and the address come from the site, so both are written as
text and only a plain web address is linked or played (#4703 row 57).
"""

from __future__ import annotations

import html

from quill.core.url_guard import web_url
from quill.core.wordpress.site_media import MediaItem

__all__ = ["media_markup"]


def media_markup(text_format: str, m: MediaItem) -> str:
    """Sound, video and documents at the caret (6.4); pictures go through the image dialog."""
    # The title and the address are the site's words, not markup: a title of
    # ``<script>`` is text, and only a plain web address becomes a link or a
    # player (#4703 row 57). Anything else is inserted as the name alone.
    title = " ".join((m.title or m.filename).split())
    url = web_url(m.source_url)
    markdown = text_format == "markdown"
    if not url:
        return title if markdown else html.escape(title, quote=False)
    address = html.escape(url, quote=True)
    if m.kind_label in ("audio", "video"):
        tag = m.kind_label
        return (
            f'\n<figure class="wp-block-{tag}"><{tag} controls src="{address}"></{tag}></figure>\n'
        )
    if markdown:
        words = title.replace("\\", "\\\\").replace("[", "(").replace("]", ")")
        target = url
        for mark, code in (("(", "%28"), (")", "%29"), ("<", "%3C"), (">", "%3E")):
            target = target.replace(mark, code)
        return f"[{words}]({target})"
    return f'<a href="{address}">{html.escape(title, quote=False)}</a>'
