"""Every family message's own page on the QUILL website, from the same text the apps show.

A message is read in full in the app (its title, its date and its body, in one
read-only box) and online, at :func:`.news_schema.page_url` -- which is the
message's ``url``, so Open in Browser, Open Details and Read Online always have
somewhere to go. The page is **generated, never written**: from the same
:class:`~quill.core.quillville.catalog.NewsItem` the catalogue publishes, so the
two cannot say different things. ``scripts/build_quillville_catalog.py`` writes
``docs/site/news/<id>.html`` and ``docs/site/news/index.html`` (every message,
newest first), and its ``--check`` fails when one differs from ``news.json``.

The shell is the site's own (``docs/site/assets/style.css``, the skip link, the
header and footer of the other pages), with **relative** links so a page works
wherever the site is served from. One ``h1`` (the title), the date as a
``<time>``, the body as real paragraphs (the summary when there is no body),
and ``more_url`` as a link naming what it is for. Every piece of text is
escaped; a body cannot carry markup in the first place
(:mod:`.news_schema`).

wx-free, strict-typed, and deterministic: the same messages make the same bytes.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import date
from html import escape
from typing import Any

from quill.core.quillville.news_schema import INTERRUPTING_KINDS, body_paragraphs

__all__ = [
    "INDEX_NAME",
    "KIND_WORDS",
    "long_date",
    "page_name",
    "page_title",
    "render_index",
    "render_page",
    "site_pages",
]

#: The index of every message, beside the pages.
INDEX_NAME = "index.html"
#: How a page names a kind; news is the ordinary case and says nothing.
KIND_WORDS: Mapping[str, str] = {"news": "", "tip": "Tip", "notice": "Notice", "urgent": "Urgent"}
_MONTHS = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


def page_name(news_id: str) -> str:
    """The file name of *news_id*'s page: its id is unique, so the name is too."""
    return f"{news_id}.html"


def long_date(text: str) -> str:
    """``2026-12-08`` as ``8 December 2026``; anything else as written."""
    try:
        day = date.fromisoformat(text)
    except ValueError:
        return text
    return f"{day.day} {_MONTHS[day.month - 1]} {day.year}"


def _shell(title: str, description: str, content: str, *, is_index: bool = False) -> str:
    # The index is the "Family news" page itself: say so (WCAG 2.4.8).
    current = ' aria-current="page"' if is_index else ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description)}">
  <link rel="stylesheet" href="../assets/style.css">
</head>
<body>
  <a class="skip-link" href="#main">Skip to main content</a>
  <header class="site">
    <div class="wrap">
      <a class="brand" href="../index.html">
        <span class="quill">QUILL</span>
        <span class="tag">accessible software, built with you</span>
      </a>
      <nav class="site" aria-label="Primary">
        <ul>
          <li><a href="../index.html">QUILL home</a></li>
          <li><a href="{INDEX_NAME}"{current}>Family news</a></li>
          <li><a href="../faq.html">FAQ</a></li>
        </ul>
      </nav>
    </div>
  </header>

  <main id="main" tabindex="-1">
    <section class="band">
      <div class="wrap">
{content}
      </div>
    </section>
  </main>

  <footer class="site">
    <div class="wrap">
      <p class="note">
        <strong class="quill">QUILL</strong> is a family of free apps for Windows, made by
        Community Access for people who use screen readers.
        <a href="mailto:support@community-access.org">Email QUILL support</a>.
      </p>
    </div>
  </footer>
</body>
</html>
"""


def _dateline(item: Any) -> str:
    kind = KIND_WORDS.get(str(item.kind), "")
    when = f'<time datetime="{escape(item.date)}">{escape(long_date(item.date))}</time>'
    return f"{escape(kind)}. Published {when}." if kind else f"Published {when}."


def render_page(item: Any) -> str:
    """The page for one message (a :class:`~quill.core.quillville.catalog.NewsItem`)."""
    body = str(getattr(item, "body", "") or "")
    paragraphs = body_paragraphs(body) if body else ((item.summary,) if item.summary else ())
    lines = [
        f"        <h1>{escape(item.title)}</h1>",
        f'        <p class="note">{_dateline(item)}</p>',
    ]
    lines += [f"        <p>{escape(paragraph)}</p>" for paragraph in paragraphs]
    ends = str(getattr(item, "ends", "") or "")
    if ends and item.kind in INTERRUPTING_KINDS:
        until = f'<time datetime="{escape(ends)}">{escape(long_date(ends))}</time>'
        lines.append(f"        <p>This applies until {until}.</p>")
    more = str(getattr(item, "more_url", "") or "")
    if more:
        # The link says what is there (more_label); without one the address does,
        # which passes 2.4.4 but is read out a character at a time.
        shown = escape(more.removeprefix("https://"))
        label = str(getattr(item, "more_label", "") or "")
        text = f"{escape(label)}</a> ({shown})" if label else f"{shown}</a>"
        lines.append(f'        <p>More information: <a href="{escape(more)}">{text}</p>')
    lines.append(f'        <p><a href="{INDEX_NAME}">All QUILL family news</a></p>')
    return _shell(page_title(item), item.summary or item.title, "\n".join(lines))


def page_title(item: Any) -> str:
    """The tab's title: an interrupting kind first, then the message, then the site."""
    kind = KIND_WORDS.get(str(item.kind), "") if item.kind in INTERRUPTING_KINDS else ""
    name = f"{kind}: {item.title}" if kind else str(item.title)
    return f"{name} - QUILL family news"


def render_index(items: Iterable[Any]) -> str:
    """Every message, newest first, each linking to its page."""
    ordered = sorted(items, key=lambda item: (str(item.date), str(item.id)), reverse=True)
    lines = [
        "        <h1>QUILL family news</h1>",
        "        <p>Every message the QUILL family has sent to its apps, newest first. "
        "Each one is also in the apps: QuillVille's Notifications page, and Family News "
        "on every app's Help menu.</p>",
    ]
    if not ordered:
        lines.append("        <p>There are no messages yet.</p>")
    else:
        # A heading per message, so H moves from one to the next.
        lines.append("        <ul>")
        for item in ordered:
            link = f'<a href="{escape(page_name(item.id))}">{escape(item.title)}</a>'
            lines.append(
                f"          <li><h2>{link}</h2><p>{_dateline(item)} {escape(item.summary)}</p></li>"
            )
        lines.append("        </ul>")
    return _shell(
        "QUILL family news",
        "Every message the QUILL family has sent to its apps, newest first.",
        "\n".join(lines),
        is_index=True,
    )


def site_pages(items: Iterable[Any]) -> dict[str, str]:
    """Every file ``docs/site/news/`` should hold: name to text."""
    news = list(items)
    if any(page_name(item.id) == INDEX_NAME for item in news):
        raise ValueError("a message may not have the id 'index': that name is the index page.")
    pages = {page_name(item.id): render_page(item) for item in news}
    pages[INDEX_NAME] = render_index(news)
    return pages
