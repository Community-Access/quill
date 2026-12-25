"""#4689 row 46: bulk change and Publish never write over a row that changed meanwhile."""

from __future__ import annotations

from typing import Any

from quill.core.wordpress.api import WordPressApiError
from quill.core.wordpress.workbench_edit import run_checked_batch
from quill.core.wordpress.workbench_rows import WbRow


def _row(ident: int, title: str, modified: str, status: str = "draft") -> WbRow:
    return WbRow(
        "item",
        "Radio",
        title,
        {"title": title},
        title,
        route=f"wp/v2/posts/{ident}",
        status=status,
        modified_gmt=modified,
        raw={"id": ident, "status": status, "modified_gmt": modified},
    )


class _Site:
    """A fake site: what each post is now, and every write it was sent."""

    _quill_no_batch = True

    def __init__(self, now: dict[str, dict[str, Any]], *, refuse: tuple[str, ...] = ()) -> None:
        self.now = now
        self.refuse = refuse
        self.writes: list[tuple[str, dict[str, Any]]] = []

    def get(self, route: str, **_params: Any) -> Any:
        if route not in self.now:
            raise WordPressApiError("It is not there any more.", status=404)
        return self.now[route]

    def post(self, route: str, body: Any = None, **_params: Any) -> Any:
        if route in self.refuse:
            raise WordPressApiError("You may not publish this.", status=403)
        self.writes.append((route, dict(body)))
        return {**self.now[route], **body}


def test_a_row_changed_on_the_site_is_left_alone_and_the_rest_are_sent() -> None:
    rows = [_row(1, "One", "2026-12-01T10:00:00"), _row(2, "Two", "2026-12-01T10:00:00")]
    site = _Site({
        "wp/v2/posts/1": {"id": 1, "status": "draft", "modified_gmt": "2026-12-01T10:00:00"},
        # Somebody scheduled Two after the list was read.
        "wp/v2/posts/2": {"id": 2, "status": "future", "modified_gmt": "2026-12-02T08:00:00"},
    })
    results = run_checked_batch(site, rows, [{"status": "publish"}] * 2)
    assert [(r.ok, r.stale) for r in results] == [(True, False), (False, True)]
    assert site.writes == [("wp/v2/posts/1", {"status": "publish"})]
    assert "Two was changed on Radio" in results[1].sentence
    assert "Nothing was sent" in results[1].sentence


def test_undo_comes_from_the_site_as_it_was_just_before_the_write() -> None:
    # The list says draft; the site says pending and the version still matches
    # (a plugin changed status without touching modified). Undo must say pending.
    row = _row(1, "One", "2026-12-01T10:00:00", status="draft")
    site = _Site({
        "wp/v2/posts/1": {"id": 1, "status": "pending", "modified_gmt": "2026-12-01T10:00:00"}
    })
    (result,) = run_checked_batch(site, [row], [{"status": "publish"}])
    assert result.ok and result.before == {"status": "pending"}


def test_a_refused_row_is_reported_and_has_no_undo() -> None:
    rows = [_row(1, "One", "m"), _row(2, "Two", "m")]
    site = _Site(
        {
            "wp/v2/posts/1": {"id": 1, "status": "draft", "modified_gmt": "m"},
            "wp/v2/posts/2": {"id": 2, "status": "draft", "modified_gmt": "m"},
        },
        refuse=("wp/v2/posts/1",),
    )
    results = run_checked_batch(site, rows, [{"status": "publish"}] * 2)
    assert [r.ok for r in results] == [False, True]
    assert results[0].before == {} and not results[0].stale
    assert "You may not publish this." in results[0].sentence
    assert results[1].before == {"status": "draft"}


def test_a_row_that_cannot_be_read_again_is_not_sent() -> None:
    row = _row(9, "Gone", "m")
    site = _Site({})
    (result,) = run_checked_batch(site, [row], [{"status": "publish"}])
    assert not result.ok and site.writes == []
    assert "nothing was sent" in result.sentence
