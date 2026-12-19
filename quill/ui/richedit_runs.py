"""Character formatting one run at a time, through the Text Object Model.

A selection that spans runs of different formatting reports that property as
``tomUndefined`` -- the control's way of saying "mixed". Two commands treated
the story or the selection as if it had one value:

* **Grow and Shrink Font** (#4513) read one size and wrote one ladder step to
  the whole selection. On a mixed selection the size read back as -9999999,
  so every run jumped to the smallest size on the ladder and the difference
  between them was gone. The policy now, Word's: each run moves one step
  along the ladder from its own size, so a heading and its body text both grow
  and stay apart.
* **The theme colour** (#4514) was painted over every run in the story and
  taken off again (``tomAutoColor``) for every Save, so a run the author had
  coloured red came back from a theme switch or a Save in the theme's grey or
  in automatic black. Now the colour runs the author chose are set aside and
  put back: only automatic runs and runs in the previous theme's colour take
  the theme. One limit, by construction: a run whose author colour is exactly
  the theme colour cannot be told apart from it and follows the theme.

Pure functions over a TOM ``ITextDocument`` (or anything shaped like one), so
the behaviour is testable without a window. Wx-free.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from typing import Any

__all__ = [
    "author_colour_runs",
    "author_colours_kept",
    "char_runs",
    "mixed_size_message",
    "recolour_story",
    "restore_colour_runs",
    "step_runs_font_size",
    "step_size",
]

_TOM_CHAR_FORMAT = 13
_TOM_UNIT_STORY = 6
_TOM_UNDEFINED = -9999999
_TOM_AUTOCOLOR = -9999997
_TOM_SUSPEND = -9999995
_TOM_RESUME = -9999994

#: A story with more runs than this is walked no further; a guard against a
#: control that stops advancing, never a limit a real document reaches.
_MAX_RUNS = 200_000


def char_runs(document: Any, start: int, end: int) -> list[tuple[int, int]]:
    """``(start, end)`` of every run of uniform character formatting in ``[start, end)``."""
    runs: list[tuple[int, int]] = []
    position = int(start)
    while position < end and len(runs) < _MAX_RUNS:
        probe = document.Range(position, position)
        probe.Expand(_TOM_CHAR_FORMAT)
        run_end = min(int(probe.End), int(end))
        if run_end <= position:
            run_end = position + 1  # a control that will not advance still moves on
        runs.append((position, run_end))
        position = run_end
    return runs


def _story_end(document: Any) -> int:
    story = document.Range(0, 0)
    story.Expand(_TOM_UNIT_STORY)
    return int(story.End)


def step_size(current: float, *, larger: bool, ladder: Sequence[float]) -> float:
    """One step along *ladder* from *current*, or *current* at either end of it."""
    if larger:
        return next((size for size in ladder if size > current + 0.01), current)
    return next((size for size in reversed(ladder) if size < current - 0.01), current)


def mixed_size_message(larger: bool) -> str:
    """What Grow or Shrink Font says after moving a selection of mixed sizes."""
    return f"Mixed sizes, each one step {'larger' if larger else 'smaller'}"


def step_runs_font_size(
    document: Any, start: int, end: int, *, larger: bool, ladder: Sequence[float]
) -> None:
    """Move every run in ``[start, end)`` one ladder step from its own size."""
    for run_start, run_end in char_runs(document, start, end):
        font = document.Range(run_start, run_end).Font
        current = float(getattr(font, "Size", 0) or 0)
        if current <= 0:
            continue  # unreadable; leave it rather than guess
        font.Size = step_size(current, larger=larger, ladder=ladder)


def author_colour_runs(document: Any, theme: int | None) -> list[tuple[int, int, int]]:
    """``(start, end, colorref)`` for every run in a colour the author chose.

    Automatic runs, unreadable ones and runs in the *theme* colour are not the
    author's and are left out.
    """
    kept: list[tuple[int, int, int]] = []
    for start, end in char_runs(document, 0, _story_end(document)):
        colour = int(document.Range(start, end).Font.ForeColor)
        if colour in (_TOM_AUTOCOLOR, _TOM_UNDEFINED) or colour == theme:
            continue
        kept.append((start, end, colour))
    return kept


def restore_colour_runs(document: Any, runs: list[tuple[int, int, int]]) -> None:
    """Put each run's author colour back."""
    for start, end, colour in runs:
        document.Range(start, end).Font.ForeColor = colour


@contextmanager
def _undo_suspended(document: Any) -> Iterator[None]:
    """A theme is presentation, not an edit: keep it out of the undo history."""
    try:
        document.Undo(_TOM_SUSPEND)
    except Exception:  # noqa: BLE001 - suspending undo is best effort
        pass
    try:
        yield
    finally:
        try:
            document.Undo(_TOM_RESUME)
        except Exception:  # noqa: BLE001
            pass


def recolour_story(document: Any, colour: int, *, previous_theme: int | None) -> None:
    """Give the story *colour* (COLORREF or ``tomAutoColor``) save where the author chose one."""
    with _undo_suspended(document):
        authored = author_colour_runs(document, previous_theme)
        story = document.Range(0, 0)
        story.Expand(_TOM_UNIT_STORY)
        story.Font.ForeColor = colour
        restore_colour_runs(document, authored)


@contextmanager
def author_colours_kept(wrapper: Any, rgb: tuple[int, int, int] | None) -> Iterator[None]:
    """Keep the author's colours through a block that recolours the whole story.

    wxMSW's ``SetForegroundColour`` on a rich control is an ``SCF_ALL``
    character colour: every run, the author's included. Around it, the author's
    runs are read first and put back after, and *rgb* is recorded as the theme
    colour so Save can tell it apart from theirs. Best effort both ways: with no
    Text Object Model (a plain editor, another platform) the block just runs.
    """
    document = None
    authored: list[tuple[int, int, int]] = []
    try:
        from quill.ui.richedit_rtf_surface import _get_text_document

        document = _get_text_document(wrapper.hwnd())
        authored = author_colour_runs(document, getattr(wrapper, "_theme_colorref", None))
    except Exception:  # noqa: BLE001 - nothing to keep
        document = None
    yield
    if document is None:
        return
    try:
        with _undo_suspended(document):
            restore_colour_runs(document, authored)
        if rgb is not None:
            red, green, blue = rgb
            wrapper._theme_colorref = red | (green << 8) | (blue << 16)
    except Exception:  # noqa: BLE001 - a theme must never break the window
        pass
