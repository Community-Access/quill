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


def import_validated(source: Path) -> dict[str, str]:
    """Validate *source* whole, then merge and save it; raise before touching anything."""
    from quill.core.keymap import DEFAULT_KEYMAP, merge_keymaps, save_keymap

    merged = merge_keymaps(load_keymap_file(source, frozenset(DEFAULT_KEYMAP)))
    save_keymap(merged)
    return merged
