"""Read back HTML the way a browser decodes attributes, without opening a URL."""

from html.parser import HTMLParser

from quill.core.browser_preview import render_preview_body, render_preview_html
from quill.core.markdown_clipboard import formatted_copy
from quill.io.html_page import standalone_html


class _Attributes(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag in {"img", "a"}:
            self.rows.append((tag, dict(attrs)))


def test_preview_export_and_formatted_copy_keep_original_destinations():
    link = "https://example.test/search?author=O'Reilly&year=2026&view=full"
    picture = "cover.png?w=48&h=72"
    alt = 'A & B "together"'
    text = f"[A & B]({link}) ![{alt}]({picture})"
    copied = formatted_copy(text, document_kind="markdown", mode="html")
    assert copied is not None
    for page in (
        render_preview_body(text, "markdown", source_map=True),
        render_preview_html("test", text, "markdown"),
        standalone_html(text, "markdown", "test"),
        copied.data,
    ):
        parser = _Attributes()
        parser.feed(page)
        assert parser.rows == [("a", {"href": link}), ("img", {"src": picture, "alt": alt})]
        assert "&amp;year=" in page and "&amp;h=" in page and "&quot;together&quot;" in page


def test_link_preserves_literal_entity_text_and_label_emphasis():
    page = render_preview_body("[**Book**](notes?a=1&amp;b=2)", "markdown")
    assert 'href="notes?a=1&amp;amp;b=2"' in page
    assert "<strong>Book</strong>" in page
