"""#4689 row 56: Copy to Site rewrites the source address and nothing that resembles it."""

from __future__ import annotations

import pytest

from quill.core.wordpress.workbench_site_copy import rewrite_links

SRC = "https://a.example"
DST = "https://b.example"


@pytest.mark.parametrize(
    ("text", "wanted"),
    [
        ("https://a.example", "https://b.example"),
        ("https://a.example/", "https://b.example/"),
        ("http://a.example/about", "https://b.example/about"),
        ('<a href="https://a.example">x</a>', '<a href="https://b.example">x</a>'),
        (
            "https://a.example?x=1 https://a.example#top",
            "https://b.example?x=1 https://b.example#top",
        ),
        ("Visit https://a.example. Thanks", "Visit https://b.example. Thanks"),
        (
            r'{"url":"https:\/\/a.example\/wp-content\/x.png"}',
            r'{"url":"https:\/\/b.example\/wp-content\/x.png"}',
        ),
    ],
)
def test_the_source_address_is_rewritten(text: str, wanted: str) -> None:
    assert rewrite_links(text, SRC, DST) == wanted


@pytest.mark.parametrize(
    "text",
    [
        "https://a.example.org/page",  # a longer host
        "https://a.example.evil.test/login",
        "https://a.examples/",
        "https://a.example-shop.test/",
        "https://a.example:8443/admin",  # another port is another site
        "https://a.example@evil.test/",  # the real host is evil.test
        r"https:\/\/a.example.org\/x",
    ],
)
def test_an_address_that_only_starts_the_same_is_left_alone(text: str) -> None:
    assert rewrite_links(text, SRC, DST) == text


def test_a_site_in_a_folder_does_not_claim_its_neighbours() -> None:
    text = "https://a.example/blog/post https://a.example/blogging https://a.example/blog-old/x"
    assert rewrite_links(text, "https://a.example/blog/", "https://b.example") == (
        "https://b.example/post https://a.example/blogging https://a.example/blog-old/x"
    )


def test_a_backslash_in_the_target_is_kept_as_written() -> None:
    assert rewrite_links("https://a.example/x", SRC, r"https://b.example/a\1") == (
        r"https://b.example/a\1/x"
    )
