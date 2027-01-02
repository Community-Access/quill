"""F1 help for the Back Up and Restore Family Settings windows, one wording for every app.

Each app's help catalogue spreads :func:`family_backup_purposes` into its
``PURPOSES``. wx-free.
"""

from __future__ import annotations

__all__ = ["family_backup_purposes"]


def family_backup_purposes(whose: str, left_out: str = "") -> dict[str, str]:
    """The two windows' purposes. *whose* is the app ("Quill Converter's");
    *left_out* is a sentence on anything of its own the file does not hold."""
    return {
        "Back Up Family Settings": (
            "Choose where to save one zip file with the settings of every QUILL app on "
            f"this computer, {whose} among them. Caches, logs and recordings are left "
            f"out, and so are passwords and keys. {left_out}"
        ).strip(),
        "Restore Family Settings": (
            "Choose a family settings backup to read back. You are told which apps it "
            "changes and asked to close any other QUILL app first; No is the default, and "
            "even after Yes nothing is written until a QUILL app next starts with no other open."
        ),
    }
