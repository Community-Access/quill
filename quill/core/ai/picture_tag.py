"""The web tag for a picture, with its alternative text, and a local page to view it.

Shared by every Picture Maker (QUILL Scan, QUILL Studio, QUILLPress and QUILL's
WordPress pictures): the window asks the app's picture AI for drafts, and this
builds the ``<img>`` tag, or a ``<figure>`` when the description is long, and
the simple page a sighted helper can look at. No wx and no network here.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape
from pathlib import Path

from quill.core.ai.reviewed_picture_alt import alt_prompt, known_purpose, parse_drafts

#: The three lengths a person chooses between, and the draft each one uses.
LENGTHS: tuple[tuple[str, str], ...] = (
    ("Short", "Short"),
    ("Medium", "Medium"),
    ("Long", "Long / extended description"),
)
#: The widths offered, in pixels; only those smaller than the picture are shown.
WIDTHS = (1200, 800, 600, 400)
SHRINK_STYLE = "max-width: 100%; height: auto;"


def drafts_question(context: str = "", purpose: str = "Informative") -> str:
    """The question that asks the picture AI for every length at once.

    Never asked for a decorative picture: there is nothing to draft.
    """
    return alt_prompt(known_purpose(purpose), context)


def read_drafts(answer: str) -> dict[str, str]:
    """``{"Short": ..., "Medium": ..., "Long": ...}`` from the AI's answer.

    Raises ValueError, in words, when the answer is not three usable drafts.
    """
    drafts = parse_drafts(answer)
    return {label: drafts[key] for label, key in LENGTHS}


@dataclass(frozen=True)
class TagChoice:
    """What the person chose: the alternative text, the size and how it shrinks."""

    alt: str
    long_description: str = ""
    width: int = 0  # 0: the picture's own size
    shrink: bool = True
    #: Decorative: ``alt=""`` on purpose (never a missing alt, which a screen
    #: reader fills in with the file name) and no caption, whatever text is kept.
    decorative: bool = False


def display_size(size: tuple[int, int], width: int) -> tuple[int, int]:
    """The width and height to write: *width* wide, the height in proportion."""
    real_width, real_height = size
    if not width or width >= real_width:
        return real_width, real_height
    return width, max(1, round(real_height * width / real_width))


def picture_tag(source: str, size: tuple[int, int], choice: TagChoice) -> str:
    """The HTML for the picture: ``<img>``, or ``<figure>`` with a long description.

    The long description keeps its paragraphs (one ``<p>`` each) and is left out
    when it only repeats the alt, so nothing is read twice. A decorative picture
    is ``alt=""`` and never a figure: a caption would be read aloud, which is
    exactly what decorative means not to be.
    """
    width, height = display_size(size, choice.width)
    style = f' style="{SHRINK_STYLE}"' if choice.shrink else ""
    alt = "" if choice.decorative else " ".join(choice.alt.split())
    image = (
        f'<img src="{escape(source)}" alt="{escape(alt)}" '
        f'width="{width}" height="{height}"{style} loading="lazy">'
    )
    paragraphs = [" ".join(part.split()) for part in choice.long_description.splitlines()]
    paragraphs = [part for part in paragraphs if part]
    if choice.decorative or not paragraphs or " ".join(paragraphs) == alt:
        return image
    caption = "".join(f"<p>{escape(part)}</p>" for part in paragraphs)
    return f"<figure>\n  {image}\n  <figcaption>{caption}</figcaption>\n</figure>"


def viewing_page(
    picture: Path, alt: str, description: str, tag: str, *, decorative: bool = False
) -> str:
    """A simple page that shows the picture, its words and its tag; local only."""
    title = f"{picture.name}: picture and alternative text"
    if decorative:
        shown_alt = ""
        alt_words = (
            "None, on purpose: this picture is decorative, so its tag says "
            "alt=&quot;&quot; and screen readers skip it."
        )
    else:
        shown_alt = alt or f"{picture.name} (no alternative text written yet)"
        alt_words = escape(alt) or "None written yet."
    words = escape(description).replace(chr(10), "<br>") or "None yet."
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{escape(title)}</title>\n"
        "<style>body{font-family:Segoe UI,Arial,sans-serif;max-width:60rem;margin:2rem auto;"
        "padding:0 1rem;line-height:1.5;color:#1a1a1a;background:#fff}"
        "img{max-width:100%;height:auto;border:1px solid #888}"
        "pre{white-space:pre-wrap;overflow-wrap:anywhere;color:#1a1a1a;background:#f3f3f3;"
        "padding:1rem}</style>\n"
        "</head>\n<body>\n<main>\n"
        f"<h1>{escape(picture.name)}</h1>\n"
        f'<p><img src="{escape(picture.resolve().as_uri())}" alt="{escape(shown_alt)}"></p>\n'
        "<h2>Alternative text</h2>\n"
        f"<p>{alt_words}</p>\n"
        "<h2>Description and AI check</h2>\n"
        f"<p>{words}</p>\n"
        "<h2>Picture tag</h2>\n"
        f"<pre><code>{escape(tag)}</code></pre>\n"
        "<p>This page is on this computer only. Nothing was sent.</p>\n"
        "</main>\n</body>\n</html>\n"
    )


def drafts_as_json(drafts: dict[str, str]) -> str:
    """The drafts as text, for a test or a log line that never holds a key."""
    return json.dumps(drafts, indent=1)
