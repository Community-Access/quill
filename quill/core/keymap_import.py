"""Read a keymap file for Import Keymap without ever guessing.

``read_json(default={})`` plus ``merge_keymaps`` meant a corrupt, empty or
wrong-shaped file came back as the *defaults*, ``save_keymap`` overwrote the
user's real keymap with them, and the status bar said "Imported keymap"
(review #2688). The file is validated whole here, before anything is applied;
every refusal is a sentence the user can act on, and the caller keeps the
keymap it already has.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any


def load_keymap_file(source: Path, known_command_ids: set[str] | frozenset[str]) -> dict[str, Any]:
    """Return the parsed bindings in *source*, or raise ``ValueError`` saying why not."""
    name = source.name
    try:
        text = source.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{name} is not a text file, so the keymap was not changed.") from exc
    except OSError as exc:
        raise ValueError(
            f"{name} could not be read ({exc.strerror or exc}), so the keymap was not changed."
        ) from exc
    if not text.strip():
        raise ValueError(f"{name} is empty, so the keymap was not changed.")
    try:
        raw = json.loads(text)
    except ValueError as exc:
        raise ValueError(f"{name} is not valid JSON, so the keymap was not changed.") from exc
    if not isinstance(raw, dict):
        raise ValueError(
            f"{name} is not a keymap: it should be a list of command names and keys, "
            "so the keymap was not changed."
        )
    bindings = {k: v for k, v in raw.items() if not (isinstance(k, str) and k.startswith("_"))}
    if not bindings:
        raise ValueError(f"{name} has no key bindings in it, so the keymap was not changed.")
    for command_id, binding in bindings.items():
        if not isinstance(binding, str):
            raise ValueError(
                f"{name} has a binding for {command_id} that is not text, "
                "so the keymap was not changed."
            )
    if not any(command_id in known_command_ids for command_id in bindings):
        raise ValueError(
            f"{name} names no command this version of QUILL knows, "
            "so it is not a QUILL keymap and the keymap was not changed."
        )
    return raw


def merge_imported_bindings(
    entries: Mapping[str, Any], *, file_epoch: object = None
) -> dict[str, str]:
    """Apply imported *entries* over the user's current keymap and return the result (#3047).

    An import changes only the commands it names. It used to be merged onto the
    *defaults* as a pre-epoch file, so every other custom binding was wiped, a
    deliberate unbinding (``""``) read as "use the default" and came back, and a
    swap (A takes B's chord, B takes A's) lost its first half to the still-
    default holder. Here the user's saved choices are the base, the imported
    ones are read after them as current-epoch choices, and so:

    * ``""`` for a command with a shipped chord stays unbound;
    * a swap inside the file lands whole;
    * an entry that collides with a chord the user chose for a command the
      file does not name is dropped, and the user's binding is kept;
    * an entry equal to the current default says nothing and is ignored, so a
      full snapshot does not pin yesterday's defaults over today's.

    A file stamped with an *older* ``_defaults_epoch`` is still given the legacy
    clean-up first (``merge_keymaps``), because that is what its stamp means.
    Nothing is written here; the caller saves the result.
    """
    from quill.core import keymap as _keymap

    defaults = _keymap.DEFAULT_KEYMAP
    current_epoch = _keymap.KEYMAP_DEFAULTS_EPOCH
    bindings = {
        command_id: binding
        for command_id, binding in entries.items()
        if isinstance(command_id, str)
        and not command_id.startswith("_")
        and isinstance(binding, str)
    }
    if isinstance(file_epoch, int) and file_epoch < current_epoch:
        cleaned = _keymap.merge_keymaps({**bindings, "_defaults_epoch": file_epoch})
        bindings = {
            command_id: cleaned[command_id] for command_id in bindings if command_id in cleaned
        }
    imported = {
        command_id: binding
        for command_id, binding in bindings.items()
        if not (command_id in defaults and binding.strip() == defaults[command_id].strip())
    }
    current = _keymap.load_keymap()
    base = _keymap._persisted_keymap_document(current, _keymap.saved_clears())
    raw: dict[str, object] = {
        command_id: binding
        for command_id, binding in base.items()
        if command_id not in imported and not command_id.startswith("_")
    }
    raw.update(imported)  # read last, so the user's unrelated choices hold their chords
    raw["_defaults_epoch"] = current_epoch
    return _keymap.merge_keymaps(raw)


def import_validated(source: Path) -> dict[str, str]:
    """Validate *source* whole, then merge it over the current keymap and save it.

    Raises before touching anything when the file is refused.
    """
    from quill.core.keymap import DEFAULT_KEYMAP, save_keymap

    raw = load_keymap_file(source, frozenset(DEFAULT_KEYMAP))
    merged = merge_imported_bindings(raw, file_epoch=raw.get("_defaults_epoch"))
    save_keymap(merged)
    return merged
