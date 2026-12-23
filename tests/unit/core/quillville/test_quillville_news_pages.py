"""Every family message's own page: generated from news.json, and held to it.

A message is read in full in the apps and online, at its ``url``. The page is
written by ``scripts/build_quillville_catalog.py`` from the same title, date
and body, so the two cannot drift; ``--check`` fails the build when they do.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from types import ModuleType

import pytest

from quill.core.quillville.builtin import load_news
from quill.core.quillville.catalog import NewsItem
from quill.core.quillville.news_pages import (
    INDEX_NAME,
    page_name,
    page_title,
    render_index,
    render_page,
    site_pages,
)
from quill.core.quillville.news_schema import page_url

_ROOT = Path(__file__).resolve().parents[4]
_PAGES = _ROOT / "docs" / "site" / "news"


def _builder() -> ModuleType:
    path = _ROOT / "scripts" / "build_quillville_catalog.py"
    spec = importlib.util.spec_from_file_location("_qv_catalog_builder", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class _Outline(HTMLParser):
    """The parts of a page a screen reader leans on."""

    def __init__(self) -> None:
        super().__init__()
        self.lang = ""
        self.tags: list[str] = []
        self.h1: list[str] = []
        self.paragraphs: list[str] = []
        self.links: list[tuple[str, str]] = []
        self.times: list[str] = []
        self.current: list[str] = []
        self._text: list[str] = []
        self._link: list[str] | None = None
        self._href = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        self.tags.append(tag)
        if tag == "html":
            self.lang = values.get("lang") or ""
        if tag == "time":
            self.times.append(values.get("datetime") or "")
        if tag == "a":
            self._href = values.get("href") or ""
            if values.get("aria-current") == "page":
                self.current.append(self._href)
        if tag == "a":
            self._link = []
        elif tag in ("h1", "p"):
            self._text = []

    def handle_data(self, data: str) -> None:
        self._text.append(data)
        if self._link is not None:
            self._link.append(data)

    def handle_endtag(self, tag: str) -> None:
        text = " ".join("".join(self._text).split())
        if tag == "a" and self._link is not None:
            self.links.append((self._href, " ".join("".join(self._link).split())))
            self._link = None
        elif tag == "h1":
            self.h1.append(text)
        elif tag == "p":
            self.paragraphs.append(text)
        if tag in ("h1", "p"):
            self._text = []


def _outline(html: str) -> _Outline:
    parser = _Outline()
    parser.feed(html)
    return parser


def _item(news_id: str = "2026-12-23-hello", **kw: object) -> NewsItem:
    base: dict[str, object] = {
        "date": "2026-12-23",
        "title": "Hello from QuillVille",
        "summary": "A short version.",
        "url": page_url(news_id),
    }
    base.update(kw)
    return NewsItem(id=news_id, **base)  # type: ignore[arg-type]


# -- the gate: the pages on disk are the pages news.json makes -----------------


def test_the_published_pages_match_news_json() -> None:
    builder = _builder()
    stale = builder.stale_pages(_PAGES, site_pages(load_news()))
    assert stale == [], "Run: python scripts/build_quillville_catalog.py"


def test_every_message_has_a_page_and_its_url_is_that_page() -> None:
    for item in load_news():
        assert (_PAGES / page_name(item.id)).is_file(), item.id
        assert item.url == page_url(item.id)
        assert item.url.endswith("/news/" + page_name(item.id))
    assert (_PAGES / INDEX_NAME).is_file()


def test_a_changed_missing_or_left_over_page_is_stale_and_writing_puts_it_right(
    tmp_path: Path,
) -> None:
    builder = _builder()
    pages = site_pages([_item("2026-12-23-a"), _item("2026-12-22-b", date="2026-12-22")])
    builder.write_pages(tmp_path, pages)
    assert builder.stale_pages(tmp_path, pages) == []
    (tmp_path / "2026-12-23-a.html").write_text("edited by hand", encoding="utf-8")
    (tmp_path / "2026-12-22-b.html").unlink()
    (tmp_path / "2026-01-01-gone.html").write_text("old", encoding="utf-8")
    stale = {Path(path).name for path in builder.stale_pages(tmp_path, pages)}
    assert stale == {"2026-12-23-a.html", "2026-12-22-b.html", "2026-01-01-gone.html"}
    builder.write_pages(tmp_path, pages)
    assert builder.stale_pages(tmp_path, pages) == []
    assert not (tmp_path / "2026-01-01-gone.html").exists()  # a removed message's page goes


def test_no_message_may_be_called_index() -> None:
    with pytest.raises(ValueError, match="index"):
        site_pages([_item("index")])


# -- what a page says ------------------------------------------------------------


def test_a_page_is_one_h1_the_date_and_the_whole_body_as_paragraphs() -> None:
    item = _item(body="The first paragraph.\n\nThe second paragraph.")
    page = _outline(render_page(item))
    assert page.lang == "en"
    assert page.h1 == ["Hello from QuillVille"]
    assert page.tags.count("h1") == 1 and "main" in page.tags and "nav" in page.tags
    assert page.times == ["2026-12-23"]
    assert "Published 23 December 2026." in page.paragraphs
    assert "The first paragraph." in page.paragraphs
    assert "The second paragraph." in page.paragraphs
    assert "A short version." not in page.paragraphs  # the body is the whole message


def test_without_a_body_the_summary_is_the_text() -> None:
    page = _outline(render_page(_item()))
    assert "A short version." in page.paragraphs


def test_the_kind_is_said_in_words_and_a_notice_says_when_it_ends() -> None:
    notice = _outline(render_page(_item(kind="notice", ends="2027-01-31")))
    assert "Notice. Published 23 December 2026." in notice.paragraphs
    assert "This applies until 31 January 2027." in notice.paragraphs
    assert notice.times == ["2026-12-23", "2027-01-31"]
    tip = _outline(render_page(_item(kind="tip")))
    assert "Tip. Published 23 December 2026." in tip.paragraphs


def test_the_tab_title_puts_an_interrupting_kind_first() -> None:
    assert page_title(_item()) == "Hello from QuillVille - QUILL family news"
    urgent = _item(kind="urgent", ends="2027-01-01")
    assert page_title(urgent) == "Urgent: Hello from QuillVille - QUILL family news"
    assert page_title(_item(kind="tip")) == "Hello from QuillVille - QUILL family news"


def test_more_information_names_where_it_goes() -> None:
    labelled = _outline(
        render_page(_item(more_url="https://example.org/scan/", more_label="the Scan page"))
    )
    assert ("https://example.org/scan/", "the Scan page") in labelled.links
    assert "More information: the Scan page (example.org/scan/)" in labelled.paragraphs
    bare = _outline(render_page(_item(more_url="https://example.org/scan/")))
    assert ("https://example.org/scan/", "example.org/scan/") in bare.links
    none = render_page(_item())
    assert "More information" not in none


def test_links_in_the_shell_are_relative_and_text_is_escaped() -> None:
    html = render_page(_item(title='Ask "QuillVille" > me'))
    assert 'href="../assets/style.css"' in html and 'href="../index.html"' in html
    assert re.search(r'href="/(?!/)', html) is None  # nothing assumes the site root
    assert "&quot;QuillVille&quot; &gt; me" in html


def test_the_index_lists_every_message_newest_first_with_a_heading_each() -> None:
    items = [
        _item("2026-12-01-old", date="2026-12-01", title="Old"),
        _item("2026-12-23-new", title="New", kind="tip"),
    ]
    html = render_index(items)
    page = _outline(html)
    assert page.h1 == ["QUILL family news"]
    assert [link for link in page.links if link[0].startswith("2026")] == [
        ("2026-12-23-new.html", "New"),
        ("2026-12-01-old.html", "Old"),
    ]
    assert html.count("<h2>") == 2  # H moves from one message to the next
    assert page.current == [INDEX_NAME]  # the nav says which page this is
    assert "aria-current" not in render_page(items[0])
