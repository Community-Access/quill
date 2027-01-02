"""Back Up and Restore Family Settings: the keys these rows have in seven apps.

Quill Converter, QUILL Studio, QUILL Transcribe, QUILL Capture, QuillPress,
Quill Beacon and QUILL Social carry the two rows in their first menu, on the
keys Quill Radio, QUILL Cast, QUILL Player, QUILL Scan, Quill Weather and Quill
Inkwell give them (rule 2): once-a-year commands on a long key (rule 9).
:data:`quill.core.app_keymaps.APP_KEYMAPS` merges the rows in at import, and
each menu reads its label from there. QUILL Social keeps its own keymap and
reads :data:`BACKUP_KEY` and :data:`RESTORE_KEY`. wx-free.
"""

from __future__ import annotations

__all__ = ["BACKUP_KEY", "FAMILY_BACKUP_TITLES", "RESTORE_KEY", "with_family_backup"]

BACKUP_KEY = "Ctrl+Shift+F10"
RESTORE_KEY = "Ctrl+Shift+F11"

_RESTORE_KEYS: dict[str, str] = {
    "converter": RESTORE_KEY,
    "studio": RESTORE_KEY,
    "capture": RESTORE_KEY,
    "quillpress": RESTORE_KEY,
    "beacon": RESTORE_KEY,
    # Ctrl+Shift+F11 is Switch Dictation Language here, the editors' key for it,
    # so Restore takes the next F-key along (rule 11). Free on this bar.
    "transcribe": "Ctrl+Shift+F12",
}

#: Command id -> menu title, for the generated keyboard reference.
FAMILY_BACKUP_TITLES: dict[str, str] = {
    f"{app}.family_{verb}": title
    for app in _RESTORE_KEYS
    for verb, title in (
        ("backup", "Back Up Family Settings..."),
        ("restore", "Restore Family Settings..."),
    )
}


def with_family_backup(keymaps: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
    """*keymaps* with the two rows added to each of these apps."""
    for app, restore_key in _RESTORE_KEYS.items():
        rows = keymaps.setdefault(app, {})
        rows[f"{app}.family_backup"] = BACKUP_KEY
        rows[f"{app}.family_restore"] = restore_key
    return keymaps
