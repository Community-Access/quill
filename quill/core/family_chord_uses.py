"""Which QUILL apps use a key, and for what: the words behind "Use This Shortcut Anyway".

QUILL Transcribe lets a person take a key another QUILL app uses (#5242), once
they have been told whose it is. :func:`family_uses` finds the apps and
:func:`uses_sentence` says them. A key nobody may choose
(:func:`quill.core.family_chords.fixed_key_problem`) has no uses here, so it is
never offered. wx-free.
"""

from __future__ import annotations

from quill.core import family_chords

__all__ = ["family_uses", "uses_sentence"]

#: How many apps are named before "and N more".
_NAMED = 4
_SHARED_APP = "a QuillVille app"


def _command_words(where: str) -> str:
    """``QUILL edit.quote_lines`` or ``apps/studio.py Play Queue...`` as a command name."""
    path, _space, label = where.partition(" ")
    if path.endswith(".py"):
        name = label.strip().rstrip(".\u2026").rstrip()
        # "Generate Captions (Offline)..." is called Generate Captions.
        return name.partition(" (")[0] if name.endswith(")") else name
    name = where.rsplit(" ", 1)[-1].rsplit(".", 1)[-1].removeprefix("cmd_")
    return name.replace("_", " ").title().removesuffix(" Mdi")


def _same(one: str, other: str) -> bool:
    return bool(set(one.lower().split()) & set(other.lower().split()))


def family_uses(
    chord: str,
    *,
    app_id: str,
    taken: dict[str, str] | None = None,
    menus: list[family_chords.FamilyChord] | None = None,
    own: dict[str, str] | None = None,
) -> list[str]:
    """``["QUILL for Quote Lines", ...]``, one for each app, or an empty list when
    no QUILL app uses *chord* or it may not be chosen at all. The arguments are
    :func:`~quill.core.family_chords.show_hide_key_problem`'s."""
    text = chord.strip()
    if not text or family_chords.fixed_key_problem(text, app_id=app_id, own=own):
        return []
    wanted = family_chords._identity(text)
    found: dict[str, str] = {}
    for system in family_chords.default_system_wide_keys():
        if system.app_id != app_id and family_chords._identity(system.chord) == wanted:
            purpose = system.purpose.removeprefix("system-wide key for ")
            words = f"its {purpose}" if purpose == system.purpose else _command_words(purpose)
            found.setdefault(family_chords._title(system.app_id), words)
    for other, key in (taken or {}).items():
        if other != app_id and key and family_chords._identity(key) == wanted:
            found.setdefault(family_chords._title(other), "its show and hide key")
    for row in family_chords.every_default_chord(menus):
        if family_chords._identity(row.chord) == wanted:
            words = _command_words(row.where)
            known = found.setdefault(row.app, words)
            # A menu's own label reads better than a command id ("Browse
            # Stations", not "Browse"), when it is the same command.
            if row.where.partition(" ")[0].endswith(".py") and _same(known, words):
                found[row.app] = words
    shared = found.pop(_SHARED_APP, "")
    if shared and not found:
        found["another QUILL app"] = shared
    return [f"{app} for {words}" for app, words in found.items()]


def uses_sentence(chord: str, uses: list[str], *, app_id: str) -> str:
    """What the question says before its two buttons."""
    named = uses[:_NAMED]
    if len(uses) > _NAMED:
        named.append(f"{len(uses) - _NAMED} more")
    listed = named[0] if len(named) == 1 else f"{', '.join(named[:-1])} and {named[-1]}"
    return (
        f"{chord} is already used by {listed}. If you use it here, it stops working "
        f"there while {family_chords._title(app_id)} is running."
    )
