"""Every setting in Settings, explained with the site's own example (PRD D2, WP-R-047).

wp-admin labels a field and leaves the rest to you. Each row of a site's
Settings list says what the setting does *on this site*, built from what the
Settings list already read: "Posts page: News, so visitors see your latest
posts at https://radio.example/news/." The only extra request is for the
two pages a site names as its front and posts pages (their titles and
addresses), made by :func:`page_names` when either is set; a site that will
not say leaves the page by number.

The settings REST does not share (Permalinks, the Discussion rules, search
engine visibility, and plugins' own settings) are explained beside these by
:mod:`quill.core.wordpress.workbench_settings_more`, with the newest post's
address under each Permalinks choice and how many recent comments each
Discussion rule would have held.

Wx-free and network-free apart from :func:`page_names`.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from typing import Any

from quill.core.counted import plural
from quill.core.wordpress.api import WordPressApi, WordPressApiError

__all__ = ["EXPLAINED", "explain", "page_names"]

Page = tuple[str, str]  # (title, address)
Pages = Mapping[int, Page]

_DAYS = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")

_MONTHS = (
    "January", "February", "March", "April", "May", "June", "July", "August", "September",
    "October", "November", "December",
)  # fmt: skip

#: A fixed moment, so an example reads the same every time: Monday 9 November 2026, 14:05:00.
_SAMPLE = time.struct_time((2026, 11, 9, 14, 5, 0, 0, 313, 0))


def _ordinal_suffix(day: int) -> str:
    if 11 <= day % 100 <= 13:
        return "th"
    return {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")


def _php_token(char: str) -> str | None:
    """What PHP's ``date()`` writes for *char* at the sample moment; None if not shown here.

    Worked out by hand rather than through ``strftime``, whose month and day
    names follow this computer's language and whose ``%-d`` Windows lacks.
    """
    t = _SAMPLE
    hour12 = t.tm_hour % 12 or 12
    weekday = _DAYS[(t.tm_wday + 1) % 7]  # struct_time counts from Monday
    month = _MONTHS[t.tm_mon - 1]
    leap = t.tm_year % 4 == 0 and (t.tm_year % 100 != 0 or t.tm_year % 400 == 0)
    values: dict[str, str] = {
        "d": f"{t.tm_mday:02d}",
        "j": str(t.tm_mday),
        "D": weekday[:3],
        "l": weekday,
        "N": str(t.tm_wday + 1),
        "w": str((t.tm_wday + 1) % 7),
        "S": _ordinal_suffix(t.tm_mday),
        "z": str(t.tm_yday - 1),
        "W": "46",
        "m": f"{t.tm_mon:02d}",
        "n": str(t.tm_mon),
        "F": month,
        "M": month[:3],
        "t": "30",
        "L": "1" if leap else "0",
        "o": str(t.tm_year),
        "Y": str(t.tm_year),
        "y": f"{t.tm_year % 100:02d}",
        "a": "am" if t.tm_hour < 12 else "pm",
        "A": "AM" if t.tm_hour < 12 else "PM",
        "g": str(hour12),
        "G": str(t.tm_hour),
        "h": f"{hour12:02d}",
        "H": f"{t.tm_hour:02d}",
        "i": f"{t.tm_min:02d}",
        "s": f"{t.tm_sec:02d}",
        "u": "000000",
        "v": "000",
    }
    return values.get(char)


#: Format letters PHP gives a meaning that depends on the site's own clock or
#: on the real moment, which a fixed example cannot honestly show (#3333).
_NOT_SHOWN = frozenset("eIOPpTZcrUB")


def _sample_parts(php: str) -> tuple[str, list[str]]:
    """The example text for *php*, and the format letters it had to leave out.

    A backslash makes the next character a literal, as in PHP (a backslash before each of
    ``a`` and ``t`` reads "at", not "pmt"); a letter PHP gives no meaning is written as it stands.
    """
    out: list[str] = []
    left_out: list[str] = []
    chars = iter(php)
    for char in chars:
        if char == "\\":
            out.append(next(chars, ""))
            continue
        if char in _NOT_SHOWN:
            if char not in left_out:
                left_out.append(char)
            continue
        text = _php_token(char)
        out.append(char if text is None else text)
    return " ".join("".join(out).split()), left_out


def _sample(php: str) -> str:
    """*php* (WordPress's date format) applied to a fixed day, so a person hears the result.

    Says so when a part of the format is not in the example, instead of
    reading the bare letter out as if it were the result.
    """
    text, left_out = _sample_parts(php)
    if not left_out:
        return text
    letters = ", ".join(left_out)
    one = len(left_out) == 1
    what = "part written" if one else "parts written"
    verb = "follows" if one else "follow"
    shown = text or "nothing else"
    return f"{shown} (the {what} {letters} {verb} the site's own clock and is left out here)"


def _page(value: Any, pages: Pages) -> tuple[str, str]:
    number = int(value or 0)
    if not number:
        return "", ""
    title, link = pages.get(number, ("", ""))
    return title or f"page {number}", link


def _show_on_front(v: Any, s: Mapping[str, Any], p: Pages, url: str) -> str:
    if v == "page":
        title, link = _page(s.get("page_on_front"), p)
        where = f" ({link})" if link else ""
        return f"Your home page is a page you chose, {title or 'not yet chosen'}{where}."
    return f"Your home page, {url or 'the site address'}, lists your latest posts."


def _front(v: Any, s: Mapping[str, Any], p: Pages, url: str) -> str:
    title, link = _page(v, p)
    if not title:
        return "No page is chosen for the home page, so it lists your latest posts."
    if s.get("show_on_front") != "page":
        return (
            f"{title} is chosen, but Front page shows is set to your latest posts, so it is unused."
        )
    return f"{title}, so visitors arriving at {url or 'the site address'} see it first."


def _posts(v: Any, s: Mapping[str, Any], p: Pages, url: str) -> str:
    title, link = _page(v, p)
    if not title:
        return "No posts page is chosen; your posts are listed on the home page."
    return f"{title}, so visitors see your latest posts at {link or 'that page'}."


def _open(word: str) -> Callable[[Any, Mapping[str, Any], Pages, str], str]:
    def said(v: Any, _s: Mapping[str, Any], _p: Pages, _u: str) -> str:
        if v == "open":
            return f"New posts take {word} unless you turn them off on the post."
        return f"New posts take no {word} unless you turn them on on the post."

    return said


EXPLAINED: dict[str, Callable[[Any, Mapping[str, Any], Pages, str], str]] = {
    "title": lambda v, _s, _p, _u: (
        f"{v or '(none)'}: the name in the browser tab, search results and feeds."
    ),
    "description": lambda v, _s, _p, _u: (
        f"{v or 'Empty'}: the tagline many themes show under the site's name."
        if v
        else "Empty, so themes that show a tagline show nothing there."
    ),
    "language": lambda v, _s, _p, _u: (
        f"{v or 'en_US'}: the language of wp-admin and of the words WordPress writes, "
        "such as Read more."
    ),
    "timezone": lambda v, _s, _p, _u: (
        f"{v or 'UTC'}: scheduled posts go out, and dates are shown, by this clock."
    ),
    "date_format": lambda v, _s, _p, _u: f"{v}: a date reads {_sample(str(v or 'F j, Y'))}.",
    "time_format": lambda v, _s, _p, _u: f"{v}: a time reads {_sample(str(v or 'g:i a'))}.",
    "start_of_week": lambda v, _s, _p, _u: (
        f"Calendars start their week on {_DAYS[int(v or 0) % 7]}."
    ),
    "email": lambda v, _s, _p, _u: (
        f"{v}: where WordPress sends notices meant for whoever runs the site. Changing it "
        "sends a confirmation there first."
    ),
    "show_on_front": _show_on_front,
    "page_on_front": _front,
    "page_for_posts": _posts,
    "posts_per_page": lambda v, _s, _p, _u: (
        f"{v}: the posts page and archives show {plural(v, 'post')}, then a link to older ones."
    ),
    "default_comment_status": _open("comments"),
    "default_ping_status": _open("pingbacks from other blogs"),
    "use_smilies": lambda v, _s, _p, _u: (
        "Typed :-) becomes a picture, which a screen reader names by its alt text."
        if v
        else "Typed :-) stays as text, the way a screen reader reads it best."
    ),
    "default_post_format": lambda v, _s, _p, _u: (
        f"New posts start as the {v or 'standard'} format, which some themes style differently."
    ),
    "site_icon": lambda v, _s, _p, _u: (
        f"Picture {v} is the small icon in browser tabs and bookmarks."
        if v
        else "No site icon, so browser tabs show their default."
    ),
}
"""One explanation per setting the Settings list shows (``site_admin.SETTINGS_FIELDS``)."""


def explain(
    key: str,
    settings: Mapping[str, Any],
    *,
    pages: Pages | None = None,
    site_url: str = "",
) -> str:
    """What *key* does on this site, with its own value as the example ("" if unknown)."""
    said = EXPLAINED.get(key)
    if said is None:
        return ""
    return said(settings.get(key), settings, pages or {}, site_url.rstrip("/"))


def page_names(api: WordPressApi, settings: Mapping[str, Any]) -> dict[int, Page]:
    """The titles and addresses of the front and posts pages; ``{}`` if neither is set."""
    ids = sorted({int(settings.get(k) or 0) for k in ("page_on_front", "page_for_posts")} - {0})
    if not ids:
        return {}
    try:
        raw = api.get("wp/v2/pages", include=ids, _fields="id,title,link")
    except WordPressApiError:
        return {}
    found: dict[int, Page] = {}
    for page in raw if isinstance(raw, list) else []:
        if isinstance(page, dict):
            title = page.get("title")
            text = title.get("rendered", "") if isinstance(title, dict) else str(title or "")
            found[int(page.get("id", 0) or 0)] = (str(text), str(page.get("link", "") or ""))
    return found
