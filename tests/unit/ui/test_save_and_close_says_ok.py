"""A button that keeps the changes and closes the window says OK, in every app.

Save is for a window that stays open, and for a button that writes a file the
person picked. A settings window that ends in Save and Cancel is neither.
"""

from __future__ import annotations

import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3] / "quill"

_SAVE = r'"(?:&?Save|S&ave|Sa&ve)"'
_CLOSES_WITH_SAVE = re.compile(
    rf"wx\.ID_(?:OK|SAVE),\s*(?:label=)?{_SAVE}"
    rf"|affirmative_label=\(?[^)\n]*{_SAVE}"
    rf"|ok_button\.SetLabel\({_SAVE}\)"
)

#: These windows pick where a file is written, so Save is the right word.
_WRITES_A_FILE = {
    "apps/scan_pdf_export.py",
    "ui/podcasts/clip_editor_dialog.py",
    "ui/remote_sites_dialog.py",
}


def test_no_window_keeps_changes_and_closes_with_save() -> None:
    found = {
        f"{path.relative_to(_ROOT).as_posix()}: {match.group(0)}"
        for folder in ("apps", "ui")
        for path in (_ROOT / folder).rglob("*.py")
        if path.relative_to(_ROOT).as_posix() not in _WRITES_A_FILE
        for match in _CLOSES_WITH_SAVE.finditer(path.read_text(encoding="utf-8"))
    }
    assert sorted(found) == []


def test_the_pattern_finds_each_way_of_saying_it() -> None:
    for line in (
        'wx.Button(panel, wx.ID_OK, "Save")',
        'wx.Button(self.dialog, id=wx.ID_SAVE, label="S&ave")',
        'affirmative_label="&Save",',
        'ok_button.SetLabel("Save")',
    ):
        assert _CLOSES_WITH_SAVE.search(line), line
