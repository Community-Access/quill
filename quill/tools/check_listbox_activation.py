"""No keyboard-inaccessible list activation gate (GATE-13).

A ``wx.ListBox`` emits no item-activated event, so a list that binds **only**
``EVT_LISTBOX_DCLICK`` to an action is unreachable for keyboard and screen-reader
users — they cannot trigger the double-click action at all. The accessible fix is
``quill.ui.dialog_contract.apply_listbox_activation`` (which binds the double-click
plus Enter / NumpadEnter / Space), or a hand-written key handler.

This gate flags any module under ``quill/ui`` or ``quill/apps`` (recursively)
that binds ``EVT_LISTBOX_DCLICK`` directly **and** has no keyboard-activation
mechanism in the same file (no ``apply_listbox_activation`` or
``bind_enter_on_list`` call and no ``EVT_KEY_DOWN`` / ``EVT_CHAR_HOOK``
handler). Inside a dialog, prefer ``quill.ui.list_enter_hook.bind_enter_on_list``:
Windows gives Enter to the default button before a list's ``EVT_KEY_DOWN``
sees it. A reviewer adding a new ``EVT_LISTBOX_DCLICK`` binding must pair it with
keyboard activation, which this forces.

Run::

    python -m quill.tools.check_listbox_activation

Or via pytest (``tests/unit/tools/test_listbox_activation_gap.py``). Exit code is
non-zero on any violation.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]

# A direct double-click bind: ``something.Bind(wx.EVT_LISTBOX_DCLICK, ...)``.
_DIRECT_DCLICK_RE = re.compile(r"\.Bind\(\s*[\w.]*EVT_LISTBOX_DCLICK")
# Any keyboard-activation mechanism that makes the list reachable by keyboard.
_KEYBOARD_RE = re.compile(r"apply_listbox_activation|bind_enter_on_list|EVT_KEY_DOWN|EVT_CHAR_HOOK")

# Files allowed to bind EVT_LISTBOX_DCLICK directly, each for its own reason.
# "Default button" means: the double-click runs exactly what the dialog's
# affirmative (ID_OK) button runs, so Enter on the list already reaches it --
# Windows gives Enter in a dialog to the default button. That is the one case
# the gate cannot see for itself; a list whose double-click does something
# *other* than the default button (Chapter Review's Preview, a rule dialog's
# Edit Test) does not belong here and needs
# quill.ui.list_enter_hook.bind_enter_on_list.
_ALLOWLIST: dict[str, str] = {
    "quill/ui/dialog_contract.py": "defines apply_listbox_activation, the sanctioned helper",
    "quill/ui/lineups/lists_dialog.py": "default button: double-click and Bring Back both end OK",
    "quill/ui/podcasts/episode_notes_dialog.py": "default button: both run _on_jump",
    "quill/ui/podcasts/search_everywhere_dialog.py": "default button: both run _on_go",
    "quill/ui/radio/audio_track_dialog.py": "default button: both run play_selected",
    "quill/ui/spotify/browse_dialog.py": "default button: both run _on_play_selected",
    "quill/apps/beacon/dialogs.py": "being fixed in a parallel branch",
}


#: Where windows are built. Recursive: until 2026-12-14 this was a flat
#: ``quill/ui/*.py`` glob, so every subpackage (podcasts, radio, lineups, ...)
#: and every app under ``quill/apps`` went unread -- which is how Chapter
#: Review, Search Sources and two rule dialogs shipped double-click-only lists.
_SCANNED_DIRS: tuple[str, ...] = ("quill/ui", "quill/apps")


def _scanned_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for name in _SCANNED_DIRS:
        folder = root / name
        if folder.is_dir():
            files.extend(folder.rglob("*.py"))
    return sorted(files)


def check_listbox_activation(root: Path = _REPO_ROOT) -> list[str]:
    """Return a list of violation messages (empty = clean)."""
    violations: list[str] = []
    for py_file in _scanned_files(root):
        rel = py_file.relative_to(root).as_posix()
        if rel in _ALLOWLIST:
            continue
        src = py_file.read_text(encoding="utf-8")
        if not _DIRECT_DCLICK_RE.search(src):
            continue
        if _KEYBOARD_RE.search(src):
            continue
        violations.append(
            f"{rel}: binds EVT_LISTBOX_DCLICK with no keyboard activation. Use "
            f"quill.ui.dialog_contract.apply_listbox_activation(listbox, handler) so "
            f"Enter/Space also activate the item (GATE-13)."
        )
    return violations


def main() -> int:
    violations = check_listbox_activation()
    if violations:
        print("GATE-13 keyboard-inaccessible list activation:")
        for message in violations:
            print(f"  {message}")
        return 1
    print("GATE-13 listbox-activation check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
