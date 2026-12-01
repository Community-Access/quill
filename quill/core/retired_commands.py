"""Command ids the family removed, which a saved keymap may still name.

The keymap loader normally *preserves* a binding for a command id this build
does not ship (``keymap.merge_keymaps``): the shared ``keymap.json`` is read and
rewritten by apps of different vintages, and the unknown id may be one a newer
sibling added. That argument does not hold for an id the family removed on
purpose, and keeping one is not inert either: the QuillVille menu's launcher
defaults (``quillville.open_<app>``, Ctrl+Alt+Shift+F7 to F11 and F12) were
merged into the in-memory keymap and so written to disk as if the listener had
chosen them, and an explicit choice outranks a default on load. Carried forward,
a dead launcher row would one day take its chord from whatever command is
given that chord as a default, and leave that command silently unbound.

So the loader drops these ids, and the next rewrite cleans them out of the file.

Removed on 2026-12-01 (Jeff): the QuillVille menu (Alt+Q) in every app, its
``quillville.open_<app>`` commands and their keys, and QUILL's palette-only
``app.open_radio`` / ``app.open_weather``.
"""

from __future__ import annotations

__all__ = ["RETIRED_COMMAND_IDS", "RETIRED_COMMAND_PREFIXES", "is_retired_command"]

#: Whole command ids that no longer exist anywhere in the family.
RETIRED_COMMAND_IDS: frozenset[str] = frozenset({"app.open_radio", "app.open_weather"})

#: Families of retired ids, matched by prefix (one per sibling app).
RETIRED_COMMAND_PREFIXES: tuple[str, ...] = ("quillville.open_",)


def is_retired_command(command_id: str) -> bool:
    """True when *command_id* names a command the family deliberately removed."""
    return command_id in RETIRED_COMMAND_IDS or command_id.startswith(RETIRED_COMMAND_PREFIXES)
