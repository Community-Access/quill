"""#2774 and #2934: saved show notes are an allowlist; a corrupt date cannot break a row."""

from __future__ import annotations

from quill.core.podcasts.show_notes import strip_html_images


def test_active_and_remote_content_is_removed() -> None:
    dirty = (
        "<p onclick='x()'>Hello <b>world</b></p>"
        "<script>steal()</script><iframe src=//evil.example></iframe>"
        '<link rel="stylesheet" href="https://t.example/x.css">'
        '<video poster="https://t.example/p.jpg"></video>'
        '<img src="a>b"><svg><image href="https://t.example/i"/></svg>'
        '<div style="background:url(https://t.example/b)">kept text</div>'
    )
    clean = strip_html_images(dirty)
    for forbidden in (
        "script",
        "iframe",
        "link",
        "video",
        "img",
        "svg",
        "style",
        "onclick",
        "evil",
    ):
        assert forbidden not in clean
    assert "<p>Hello <b>world</b></p>" in clean
    assert "kept text" in clean and "b&quot;" not in clean and 'b">' not in clean


def test_links_keep_only_safe_targets() -> None:
    clean = strip_html_images(
        '<a href="https://ok.example/a?b=1&c=2" target="_blank">ok</a>'
        '<a href="javascript:alert(1)">bad</a><a href="mailto:me@example.test">mail</a>'
    )
    assert 'href="https://ok.example/a?b=1&amp;c=2"' in clean
    assert "javascript" not in clean and "target" not in clean
    assert 'href="mailto:me@example.test"' in clean


def test_text_is_escaped() -> None:
    assert strip_html_images("<p>1 &lt; 2 &amp; 3</p>") == "<p>1 &lt; 2 &amp; 3</p>"


def test_a_corrupt_added_at_does_not_break_the_row() -> None:
    from quill.core.radio.local_media import MediaItem
    from quill.ui.radio.local_media_rows import cells

    item = MediaItem(id=1, path="C:/music/a.mp3", added_at=1e300)
    assert cells(item)["added"] == ""
