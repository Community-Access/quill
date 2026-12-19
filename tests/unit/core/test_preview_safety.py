"""#4695 C208 and C212: what a rendered preview may link to, load and run."""

from __future__ import annotations

import re
from html.parser import HTMLParser

import pytest

from quill.core.browser_preview import _render_markdown, render_preview_html
from quill.core.preview_safety import offline_images, safe_image_src, safe_link_href, sanitize_html


@pytest.mark.parametrize(
    "href",
    [
        "javascript:alert(1)",
        "JaVaScRiPt:alert(1)",
        " javascript:alert(1)",
        "java\tscript:alert(1)",
        "vbscript:msgbox(1)",
        "data:text/html,<script>alert(1)</script>",
        "file:///C:/Windows/win.ini",
        "//attacker.example/share",
        "\\\\attacker\\share",
        "C:\\Windows\\win.ini",
        "ms-settings:privacy",
    ],
)
def test_a_markdown_link_to_a_hostile_address_is_text_not_a_link(href: str) -> None:
    rendered = _render_markdown(f"See [the docs]({href}).")
    assert "<a " not in rendered
    assert "the docs" in rendered
    assert safe_link_href(href) is None


@pytest.mark.parametrize(
    "href",
    ["https://example.com/a", "http://example.com", "mailto:me@example.com", "#part", "a.md"],
)
def test_an_ordinary_markdown_link_still_links(href: str) -> None:
    assert f'<a href="{href}">x</a>' in _render_markdown(f"[x]({href})")


@pytest.mark.parametrize(
    "src",
    [
        "javascript:alert(1)",
        "file:///C:/secret.png",
        "//attacker.example/beacon.png",
        "data:image/svg+xml,<svg onload=alert(1)>",
        "data:text/html,hi",
    ],
)
def test_a_hostile_picture_is_its_alt_text(src: str) -> None:
    rendered = _render_markdown(f"![a chart]({src})")
    assert "<img" not in rendered and "a chart" in rendered


def test_local_and_web_pictures_still_load_in_the_editor_preview() -> None:
    assert '<img src="pics/a.png" alt="A">' in _render_markdown("![A](pics/a.png)")
    assert "<img" in _render_markdown("![A](https://example.com/a.png)")
    assert safe_image_src("data:image/png;base64,AAAA") is not None


def test_the_ai_viewer_never_loads_a_remote_picture() -> None:
    from quill.core.ai.chat_navigation import message_view_html

    class _Message:
        position = "Reply 1"
        text = "![tracking pixel](https://tracker.example/p.png) and [site](javascript:x)"

    page = message_view_html(_Message())  # type: ignore[arg-type]
    assert "<img" not in page and "tracker.example" not in page
    assert "<a " not in page
    assert "tracking pixel" in page
    with offline_images():
        assert "<img" in _render_markdown("![local](a.png)")
    assert "<img" in _render_markdown("![web](https://example.com/a.png)")  # reset after


@pytest.mark.parametrize(
    ("hostile", "gone"),
    [
        ('<a href="x"onclick="steal()">t</a>', "steal"),
        ("<svg/onload=alert(1)>", "onload"),
        ('<a href="jav&#x61;script:alert(1)">x</a>', "alert"),
        ('<a href="java\tscript:alert(1)">x</a>', "alert"),
        ("<img src=x onerror=alert(1)>", "onerror"),
        ('<iframe src="http://evil.example"></iframe>', "evil"),
        ('<meta http-equiv="refresh" content="0;url=http://evil.example">', "evil"),
        ('<base href="http://evil.example/">', "evil"),
        ('<object data="data:text/html,x"></object>', "data:text"),
        ('<iframe srcdoc="<script>alert(1)</script>"></iframe>', "alert"),
        ("<SCRIPT>alert(1)</SCRIPT >", "alert"),
        ("<ScRiPt src=x>alert(2)</sCrIpT>", "alert"),
    ],
)
def test_an_opened_html_document_loses_active_content(hostile: str, gone: str) -> None:
    assert gone not in sanitize_html(hostile)


class _ScriptTags(HTMLParser):
    """Every <script> start tag's attributes, as a browser's tokenizer sees them."""

    def __init__(self, page: str) -> None:
        super().__init__(convert_charrefs=True)
        self.scripts: list[dict[str, str | None]] = []
        self.feed(page)
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "script":  # the parser lower-cases tag names: <SCRIPT>, <ScRiPt> too
            self.scripts.append(dict(attrs))


@pytest.mark.parametrize(
    "hostile",
    ["<script>alert(1)</script>", "<SCRIPT>alert(1)</SCRIPT>", "<ScRiPt>alert(1)</sCrIpT>"],
)
def test_no_script_element_survives_in_any_letter_case(hostile: str) -> None:
    assert _ScriptTags(sanitize_html(f"<p>a</p>{hostile}<p>b</p>")).scripts == []


def test_sanitizing_keeps_ordinary_markup() -> None:
    page = '<p title="a onclick=x">Hi <a href="https://ok.example">ok</a> <img src="a.png"></p>'
    assert sanitize_html(page) == page


def test_the_preview_page_runs_only_its_own_nonce_stamped_scripts() -> None:
    page = render_preview_html("T", "# Hello", "markdown")
    policy = re.search(r'Content-Security-Policy" content="([^"]+)"', page)
    assert policy is not None
    nonce = re.search(r"'nonce-([^']+)'", policy.group(1))
    assert nonce is not None
    assert "default-src 'none'" in policy.group(1)
    scripts = _ScriptTags(page).scripts
    assert scripts and all(tag.get("nonce") == nonce.group(1) for tag in scripts)
    anchored = render_preview_html("T", "# Hello", "markdown", start_anchor="hello")
    assert all(tag.get("nonce") for tag in _ScriptTags(anchored).scripts)
    assert render_preview_html("T", "x", "markdown") != render_preview_html("T", "x", "markdown")
