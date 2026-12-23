"""Every page of a repository's GitHub release listing, for the release scripts.

``quill.tools.release_feed`` re-exports these. ``gh`` is passed in, so a test
answers with fake pages; nothing here reaches the network on its own.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence

from quill.core.error_codes import CodedError

MAIN_REPO = "Community-Access/quill"
Gh = Callable[[Sequence[str]], str]


#: The most releases :func:`release_pages` reads from one repository: ten pages
#: of 100. The main repository holds about 30 today. A longer listing is
#: refused (:class:`ReleaseListingTooLong`) rather than judged from a part,
#: because the page budget and the next build number both need every release,
#: and a partial list would answer both wrongly and in silence.
MAX_LISTED_RELEASES = 1000


class ReleaseListingTooLong(CodedError):
    """The repository lists more releases than the publishing scripts read."""

    code = "QUILL-RELEASE-LISTING-TOO-LONG"


def release_pages(gh: Gh, repo: str = MAIN_REPO) -> list[dict[str, object]]:
    """Every published (non-draft) release on *repo*, newest first, across all pages.

    GitHub serves 30 a page unless asked, and at most 100. ``gh api
    --paginate`` follows the ``Link: rel="next"`` header page by page and
    ``--slurp`` wraps the pages in one array; a bare array (one page) is read
    the same way. Raises :class:`ReleaseListingTooLong` past
    :data:`MAX_LISTED_RELEASES`.
    """
    raw = json.loads(
        gh(["api", f"repos/{repo}/releases?per_page=100", "--paginate", "--slurp"]) or "[]"
    )
    items: list[object] = []
    for entry in raw if isinstance(raw, list) else []:
        if isinstance(entry, list):
            items.extend(entry)
        else:
            items.append(entry)
    if len(items) > MAX_LISTED_RELEASES:
        raise ReleaseListingTooLong(
            f"{repo} lists {len(items)} releases, more than the {MAX_LISTED_RELEASES} "
            "the release scripts read, so nothing was published or promoted. Delete "
            "superseded Beta release objects (keep their tags), or raise "
            "MAX_LISTED_RELEASES in quill/tools/release_feed.py on purpose."
        )
    return [item for item in items if isinstance(item, dict) and not item.get("draft")]
