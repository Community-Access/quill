"""Keys the editors bind in rows that are built when a menu opens.

``DEFAULT_KEYMAP``, ``DEFAULT_ALIASES`` and QUILL Lite's command table are the
commands. They are not every key an editor answers: **File, Open Recent** gives
its first eight rows Alt+Shift+1 to Alt+Shift+8, and QUILL Lite's Window menu
gives each open window Alt+1 to Alt+9. Those rows are data, made when the menu
is built, so no table holds them -- and a key "measured free" against the
tables alone can be one of theirs.

That happened on 2026-12-25: four AI commands were given Alt+Shift+3, 4, 7 and
8 in both editors. A key claimed twice means one of the pair silently never
fires, and the loser here would have been reopening a recent file, a habit
far older than the commands (rules 2 and 4).

So the rows are declared here, :func:`collisions` holds any binding table
against them, and ``tests/unit/core/test_editor_numbered_rows.py`` fails when
an editor command sits on one -- and when the family's menu scan
(:mod:`quill.core.family_chords`) finds a numbered row in an editor that this
module has not been told about. Anything measuring a free key should start
from :func:`bound_chords`.

wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from quill.core.recent_documents import NUMBERED as _RECENT_ROWS

__all__ = [
    "EDITORS",
    "EDITOR_ROWS",
    "NOT_THE_EDITORS",
    "NumberedRows",
    "bound_chords",
    "collisions",
    "unclassified",
]

#: The two editors, as this module names them.
EDITORS: tuple[str, ...] = ("quill", "lite")


@dataclass(frozen=True, slots=True)
class NumberedRows:
    """One run of numbered rows: ``prefix`` followed by 1 to ``count``."""

    #: The module that builds the label, as the family scan names it.
    source: str
    #: Where a person finds the rows, for the sentence a failure prints.
    where: str
    prefix: str
    count: int
    editors: tuple[str, ...]

    def chords(self) -> list[str]:
        return [f"{self.prefix}{digit}" for digit in range(1, self.count + 1)]


#: Every numbered run an editor builds. The Window menu's nine is
#: ``quill.apps.lite_shell.MAX_NUMBERED``, which a wx-free module cannot import;
#: the test holds the two together.
EDITOR_ROWS: tuple[NumberedRows, ...] = (
    NumberedRows(
        "core/recent_documents.py",
        "File, Open Recent",
        "Alt+Shift+",
        _RECENT_ROWS,
        ("quill", "lite"),
    ),
    NumberedRows("apps/lite_window_menus.py", "the Window menu", "Alt+", 9, ("lite",)),
)

#: Numbered rows the family scan attributes to an editor, or to no app, that
#: are not an editor's keys -- each with the reason, which is the review.
NOT_THE_EDITORS: dict[str, str] = {
    "ui/main_frame_radio.py": (
        "Quill Radio's Station menu, Recently Played. QUILL shares the module but "
        "shows these rows only in the tray's popup menu, where a key in a label "
        "presses nothing."
    ),
    "ui/window_menu.py": (
        "The Window menu of the QuillVille apps (Radio, Cast, Player and the rest). "
        "Neither editor installs it: QUILL's Ctrl+3 to Ctrl+9 are AI commands."
    ),
}


def _fold(chord: str) -> str:
    """*chord* with modifier order, case and spacing forgiven."""
    parts = [part.strip().lower() for part in chord.split("+") if part.strip()]
    if not parts:
        return ""
    return "+".join([*sorted(parts[:-1]), parts[-1]])


def bound_chords(editor: str) -> dict[str, str]:
    """Every key *editor*'s numbered rows answer: folded chord -> where it is."""
    found: dict[str, str] = {}
    for rows in EDITOR_ROWS:
        if editor in rows.editors:
            for chord in rows.chords():
                found[_fold(chord)] = f"{chord} ({rows.where})"
    return found


def collisions(editor: str, bindings: Mapping[str, str | Iterable[str]]) -> list[str]:
    """One sentence for each binding in *bindings* that is a numbered row's key.

    *bindings* is command -> chord, or command -> several chords. A chord with
    a second step (``"Ctrl+Shift+Grave, 3"``) is judged by its first, which is
    the key that would be taken.
    """
    taken = bound_chords(editor)
    problems: list[str] = []
    for command in sorted(bindings):
        value = bindings[command]
        for chord in [value] if isinstance(value, str) else list(value):
            owner = taken.get(_fold(str(chord).split(", ")[0]))
            if owner:
                problems.append(f"{command} is on {owner}, which already answers that key")
    return problems


def unclassified(numbered_sources: Iterable[str]) -> list[str]:
    """The sources among *numbered_sources* this module has not been told about."""
    known = {rows.source for rows in EDITOR_ROWS} | set(NOT_THE_EDITORS)
    return sorted(set(numbered_sources) - known)
