"""#4699 D113: View in Browser keeps readable notes and nothing active.

The show notes are a feed's own HTML, written to a local page and opened in
the user's browser. Every known way past the old pattern-based cleaner is
fed in here; none may survive, while the text, structure, links and images
the page exists to show do.
"""

from __future__ import annotations

import pytest

from quill.core.podcasts import notes_export
from quill.core.podcasts.notes_sanitize import BROWSER_PAGE_POLICY, sanitize_notes_html


def _page(html: str) -> str:
    return notes_export.browser_page(html, title="Ep", page_title="Show - Ep")


@pytest.mark.parametrize(
    "hostile",
    [
        "<img/onerror=alert(1) src=https://cdn.example/a.png>",
        "<img src=https://cdn.example/a.png onerror  =  alert(1)>",
        "<script>alert(1)",
        "<script src=https://evil.example/x.js></script>",
        "<SCRIPT>alert(1)</SCRIPT >",
        '<a href="javascript:alert(1)">go</a>',
        '<a href=" JaVaScRiPt:alert(1)">go</a>',
        '<a href="data:text/html,<script>alert(1)</script>">go</a>',
        '<meta http-equiv="refresh" content="0;url=https://evil.example">',
        '<base href="https://evil.example/">',
        '<link rel="stylesheet" href="https://evil.example/x.css">',
        '<iframe srcdoc="<script>alert(1)</script>"></iframe>',
        '<object data="https://evil.example/x.swf"></object>',
        "<svg><script>alert(1)</script></svg>",
        "<svg onload=alert(1)>",
        '<form action="https://evil.example"><input name=q></form>',
        '<p style="background:url(https://evil.example/track)">t</p>',
        '<video src="https://evil.example/v.mp4" autoplay></video>',
        "<!--[if IE]><script>alert(1)</script><![endif]-->",
        "<style>@import 'https://evil.example/x.css';</style>",
    ],
)
def test_no_active_content_or_outside_resource_survives(hostile: str) -> None:
    page = _page(f"<p>Before</p>{hostile}<p>After</p>").lower()
    body = page.split("<main>", 1)[1]
    for marker in (
        "<script",
        "javascript:",
        "onerror",
        "onload",
        "<meta",
        "<base",
        "<link",
        "<iframe",
        "<object",
        "<svg",
        "<form",
        "<input",
        "style=",
        "<video",
        "<style",
        "evil.example",
        "data:",
    ):
        assert marker not in body, (marker, hostile)
    assert "before" in body
    # An element never closed (<script>alert(1), <svg ...>) swallows what follows,
    # as a browser's own parser would; anything closed leaves the rest readable.
    if hostile not in ("<script>alert(1)", "<svg onload=alert(1)>"):
        assert "after" in body


def test_readable_content_links_and_images_are_kept() -> None:
    html = (
        "<h2>Chapters</h2><ul><li><strong>00:00</strong> Intro &amp; news</li></ul>"
        '<p>See <a href="https://example.com/a?b=1&amp;c=2">the post</a> or '
        '<a href="mailto:host@example.com">write in</a>.</p>'
        '<img src="https://cdn.example.com/cover.jpg" alt="Cover">'
        "<table><tr><th>Guest</th></tr><tr><td>Ada</td></tr></table>"
    )
    body = sanitize_notes_html(html)
    assert "<h2>Chapters</h2>" in body
    assert "<strong>00:00</strong> Intro &amp; news" in body
    assert 'href="https://example.com/a?b=1&amp;c=2"' in body
    assert 'href="mailto:host@example.com"' in body
    assert '<img src="https://cdn.example.com/cover.jpg" alt="Cover">' in body
    assert "<td>Ada</td>" in body


def test_the_page_carries_a_policy_that_forbids_scripts() -> None:
    page = _page("<p>x</p>")
    assert BROWSER_PAGE_POLICY in page
    assert "default-src 'none'" in BROWSER_PAGE_POLICY
    assert "script-src" not in BROWSER_PAGE_POLICY


def test_relative_addresses_never_reach_the_local_disk() -> None:
    body = sanitize_notes_html('<a href="../../secret.txt">x</a><img src="file:///C:/a.png">')
    assert "secret.txt" not in body and "file:" not in body
    assert ">x</a>" in body


def test_deep_nesting_does_not_exhaust() -> None:
    body = sanitize_notes_html("<div>" * 5000 + "deep" + "</div>" * 5000)
    assert "deep" in body
