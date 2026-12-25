"""What a publishing Browse asks for, and whether it got all of it (#4708 row 7).

Two faults lived in the WordPress browse and neither was visible from the
list it produced:

* **Statuses.** Only ``publish`` and ``draft`` were accepted, and anything else
  was dropped *silently* -- a request for scheduled posts came back as a list
  of published and draft ones, labelled as what was asked for. The statuses a
  site actually keeps posts in are all accepted here, and one this module does
  not know is refused in words rather than swapped for the default.
* **Completeness.** One page of fifty was fetched and reported as "Loaded
  publishing content", so a site with 300 posts looked like a site with 50.
  WordPress states the real total in ``X-WP-Total``; :func:`collect_pages`
  follows the pages up to a ceiling and reports the total beside what it
  holds, and :func:`incomplete_note` turns a shortfall into a sentence.

Pure: the caller supplies the function that performs one request.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field

__all__ = [
    "BROWSE_STATUSES",
    "DEFAULT_STATUSES",
    "MAX_PAGES",
    "PAGE_SIZE",
    "BrowseListing",
    "collect_pages",
    "incomplete_note",
    "loaded_message",
    "normalized_statuses",
    "unsupported_statuses_message",
]

#: Every status WordPress keeps a post or page in that an author can browse.
#: ``trash`` is left out on purpose: Browse opens things to edit.
BROWSE_STATUSES: tuple[str, ...] = ("publish", "draft", "future", "pending", "private")
#: What a Browse with no status named asks for (unchanged).
DEFAULT_STATUSES: tuple[str, ...] = ("publish", "draft")

PAGE_SIZE = 50
#: Per content kind. 200 newest items is a list a person can still walk; past
#: that the honest answer is "there are more", not a longer wait.
MAX_PAGES = 4

_STATUS_NAMES = {
    "publish": "published",
    "draft": "draft",
    "future": "scheduled",
    "pending": "pending review",
    "private": "private",
}


def _clean(statuses: Iterable[str]) -> list[str]:
    return list(dict.fromkeys(s.strip().lower() for s in statuses if s.strip()))


def normalized_statuses(statuses: Iterable[str]) -> tuple[str, ...]:
    """The statuses to request: the defaults when none are named.

    Returns ``()`` when any named status is not one Browse supports, so the
    caller refuses instead of answering a different question.
    """
    named = _clean(statuses)
    if not named:
        return DEFAULT_STATUSES
    if any(status not in BROWSE_STATUSES for status in named):
        return ()
    return tuple(named)


def unsupported_statuses_message(statuses: Iterable[str]) -> str:
    unknown = [s for s in _clean(statuses) if s not in BROWSE_STATUSES]
    names = ", ".join(_STATUS_NAMES[s] for s in BROWSE_STATUSES)
    return (
        f"Cannot browse by status {', '.join(unknown) or '(none)'}. "
        f"Publishing content can be browsed as: {names}."
    )


@dataclass(frozen=True, slots=True)
class BrowseListing:
    """One content kind's rows, and how many the site says exist."""

    items: list[object] = field(default_factory=list)
    #: From ``X-WP-Total``; ``None`` when the site did not say.
    total: int | None = None
    #: False when a response was not a list at all.
    valid: bool = True
    #: True when the last page fetched was full and the total is unknown.
    may_have_more: bool = False

    @property
    def complete(self) -> bool:
        if self.total is not None:
            return len(self.items) >= self.total
        return not self.may_have_more


def _total(headers: Mapping[str, str]) -> int | None:
    for name, value in headers.items():
        if name.lower() == "x-wp-total":
            try:
                return max(0, int(str(value).strip()))
            except ValueError:
                return None
    return None


def collect_pages(
    fetch_page: Callable[[int], tuple[object, Mapping[str, str]]],
    *,
    is_cancelled: Callable[[], bool] | None = None,
    on_cancel: Callable[[], None] | None = None,
) -> BrowseListing:
    """Fetch pages until the site's total is held, or :data:`MAX_PAGES` is reached.

    ``fetch_page(page)`` returns the decoded body and the response headers and
    raises on a transport failure (left to the caller, which knows how to word
    it). Without a total the first page is all that is fetched: asking for a
    page past the end is an HTTP 400 on WordPress, and a guess that turns a
    good list into an error is worse than saying "there may be more".
    """
    items: list[object] = []
    total: int | None = None
    for page in range(1, MAX_PAGES + 1):
        if page > 1 and is_cancelled is not None and is_cancelled():
            if on_cancel is not None:
                on_cancel()
            break
        payload, headers = fetch_page(page)
        if not isinstance(payload, list):
            return BrowseListing(items, total, valid=False)
        items.extend(payload)
        if page == 1:
            total = _total(headers)
        if total is None:
            return BrowseListing(items, None, may_have_more=len(payload) >= PAGE_SIZE)
        if len(items) >= total or not payload:
            break
    return BrowseListing(items, total)


def loaded_message(host: str, failures: list[str], partial: list[str]) -> str:
    """The Browse outcome sentence: whole, short of the site's total, or part failed."""
    if failures:
        return (
            f"Loaded partial publishing content from {host}. "
            f"Some content could not be loaded: {'; '.join(failures)}. "
            + "".join(f"{note} " for note in partial)
            + "Try again with a narrower content scope."
        )
    if partial:
        return (
            f"Loaded part of the publishing content from {host}. {' '.join(partial)} "
            "The list is incomplete: browse one status at a time to see the rest."
        )
    return f"Loaded publishing content from {host}."


def incomplete_note(label: str, listing: BrowseListing) -> str:
    """One sentence for a list that is not the whole of what the site holds, else ``""``."""
    if listing.complete:
        return ""
    shown = len(listing.items)
    if listing.total is None:
        return f"{label}: showing the newest {shown}; the site may have more."
    return f"{label}: showing the newest {shown} of {listing.total}."
