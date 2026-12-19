"""A change to a list window that lands only once the site has confirmed it.

The Comments window (and others like it) changed its own list before the
request had finished: a moderation, an edit or Approve All that the site then
refused left the window showing a change that never happened, with nothing to
undo (#4698 row 29). :func:`confirmed_change` runs the request, and only when
it succeeds applies the change to the window's data and redraws the rows; a
refusal is said in one sentence and the list stays as the site has it.

Uses the ``window_holder`` of :func:`quill.ui.wordpress_dialogs.show_list_window`
so the open window can be redrawn from the callback.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = ["confirmed_change", "redraw"]


def redraw(
    holder: dict[str, Any],
    rows: Callable[[], list[str]],
    select: Callable[[], int | None] | None = None,
) -> None:
    """Show *rows* in the window *holder* keeps, if it is still open.

    The selection stays where it was, or moves to *select*'s row (a moved page
    stays selected, so Move Up can be pressed again).
    """
    window = holder.get("window")
    if window is not None and not holder.get("closed"):
        keep = select() if select is not None else window.selected()
        window.set_rows(rows(), keep=keep)


def confirmed_change(
    host: Any,
    doing: str,
    work: Callable[[], Any],
    apply: Callable[[Any], None],
    said: Callable[[Any], str],
    *,
    holder: dict[str, Any],
    rows: Callable[[], list[str]],
    select: Callable[[], int | None] | None = None,
) -> None:
    """Run *work*; on success *apply* it, redraw, and say *said*; on failure say why."""
    from quill.ui.wordpress_commands import failure_sentence

    def done(result: Any) -> None:
        apply(result)
        redraw(holder, rows, select)
        host.announce(said(result))

    def failed(exc: BaseException) -> None:
        host.announce(f"{failure_sentence(exc)} The list still shows the site as it is.")

    host.run_task(f"WordPress: {doing}", work, done, failed)
