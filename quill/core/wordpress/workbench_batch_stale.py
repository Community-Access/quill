"""The stale check of a Workbench batch (#4689 row 46): never overwrite what changed since.

Change Several, Publish and the plain-language batch send one body per row that
was read minutes before. Each row whose version is known (``modified_gmt``, or
the edited fields of a term or comment, by
:func:`~quill.core.wordpress.workbench_moderation.version_of`) is read again
first; one changed on the site since, or gone from it, is not sent and its
result says so, so the batch reports a partial result instead of overwriting.

The batch's own Undo sends to the same row objects, whose loaded version the
batch itself has moved on. :func:`remember_written` keeps the version each
save produced, so Undo compares against that: it goes through when nobody else
touched the row, and refuses the row somebody edited after the batch.

Wx-free; runs off the UI thread.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any
from weakref import WeakKeyDictionary

from quill.core.wordpress.api import WordPressApi, WordPressApiError
from quill.core.wordpress.workbench_moderation import version_of
from quill.core.wordpress.workbench_rows import WbRow

if TYPE_CHECKING:
    from quill.core.wordpress.workbench_edit import BatchResult

__all__ = ["remember_written", "split_stale"]

_WRITTEN: WeakKeyDictionary[WbRow, str] = WeakKeyDictionary()


def _expected(row: WbRow) -> str:
    return _WRITTEN.get(row) or version_of(row.kind, row.raw)


def split_stale(
    api: WordPressApi, rows: Sequence[WbRow], bodies: Sequence[Mapping[str, Any]]
) -> tuple[list[BatchResult], list[WbRow], list[Mapping[str, Any]]]:
    """The refused results for rows changed or gone since read, and the rows still to send."""
    from quill.core.wordpress.workbench_edit import BatchResult

    refused: list[BatchResult] = []
    keep_rows: list[WbRow] = []
    keep_bodies: list[Mapping[str, Any]] = []
    for row, body in zip(rows, bodies, strict=True):
        expected = _expected(row) if row.route else ""
        if expected:
            try:
                current = api.get(row.route, context="edit")
            except WordPressApiError as exc:
                why = "it is no longer on the site" if exc.status == 404 else exc.plain
                refused.append(BatchResult(row, False, f"{row.title}: not sent, {why}"))
                continue
            now = version_of(row.kind, current) if isinstance(current, Mapping) else ""
            if now and now != expected:
                refused.append(
                    BatchResult(
                        row,
                        False,
                        f"{row.title}: not sent, it was changed on {row.site} after it was read",
                    )
                )
                continue
        keep_rows.append(row)
        keep_bodies.append(body)
    return refused, keep_rows, keep_bodies


def remember_written(results: Sequence[BatchResult]) -> None:
    """Keep the version each saved row now has, for the batch's own Undo."""
    for result in results:
        if not result.ok or not isinstance(result.raw, Mapping):
            continue
        now = version_of(result.row.kind, result.raw)
        if now:
            _WRITTEN[result.row] = now
