"""Remember a cleared app chord whose editor default is empty (#3031, #4362).

``keymap.json`` is a delta against ``DEFAULT_KEYMAP``. A few commands ship
``""`` there and still have a chord in an app's ``APP_KEYMAPS`` (Quill Radio's
favourites on Alt+1..0 and Sound Enhancements on Ctrl+E, QUILL Cast's Player
Information on Ctrl+I). Clearing one gives ``""``, which equals the shipped
default, so the delta wrote nothing and the app chord came back at the next
launch.

Such a clear is written as ``""`` in a current-epoch file. That is the same
shape a cleared ``radio.pause`` already takes (#4351), so the file format does
not change. Before this, no current-epoch file held ``""`` for an empty-default
command, because the delta never wrote one. Any such entry is therefore a
deliberate clear, and existing files need no migration.

The in-memory keymap cannot tell the two apart: in QUILL both are ``""``. So
the entry is carried forward from the file:

* a save from an app (``app_defaults`` given) decides the app's own commands
  from its in-memory map. There an untouched command holds the app chord, and
  a cleared one holds ``""``;
* any other save, and the rewrite in ``load_keymap``, keeps a clear the file
  already holds while the command is still unbound;
* reset to defaults keeps nothing.

Pure: the caller passes ``DEFAULT_KEYMAP``, so this module never imports
``quill.core.keymap``.
"""

from __future__ import annotations

from collections.abc import Mapping


def explicit_clears(
    raw: Mapping[object, object], default_keymap: Mapping[str, str], *, current_epoch: bool
) -> frozenset[str]:
    """Empty-default commands that *raw*, a saved keymap file, clears on purpose.

    A pre-epoch file is a full snapshot in which ``""`` means "use the default",
    so it records no clears.
    """
    if not current_epoch:
        return frozenset()
    return frozenset(
        command_id
        for command_id, binding in raw.items()
        if isinstance(command_id, str)
        and isinstance(binding, str)
        and not binding.strip()
        and default_keymap.get(command_id) == ""
    )


def clears_after_save(
    previous: frozenset[str],
    keymap: Mapping[str, str],
    default_keymap: Mapping[str, str],
    *,
    app_defaults: Mapping[str, str] | None = None,
) -> frozenset[str]:
    """The clears to write when *keymap* is saved over a file that held *previous*."""
    decided: set[str] = set()
    cleared: set[str] = set()
    for command_id, chord in (app_defaults or {}).items():
        if chord.strip() and default_keymap.get(command_id) == "":
            decided.add(command_id)
            if not keymap.get(command_id, "").strip():
                cleared.add(command_id)
    for command_id in previous - decided:
        if not keymap.get(command_id, "").strip():
            cleared.add(command_id)
    return frozenset(cleared)
