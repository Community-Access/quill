"""GATE-13: no keyboard-inaccessible wx.ListBox double-click activation."""

from __future__ import annotations

from pathlib import Path

from quill.tools import check_listbox_activation as gate
from quill.tools.check_listbox_activation import check_listbox_activation

_DCLICK_ONLY = "self._list.Bind(wx.EVT_LISTBOX_DCLICK, self._go)\n"


def test_no_listbox_activation_violations() -> None:
    violations = check_listbox_activation()
    assert not violations, "Keyboard-inaccessible list activation:\n" + "\n".join(violations)


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_the_scan_reaches_subpackages_and_the_apps(tmp_path: Path) -> None:
    """The scan was a flat ``quill/ui/*.py`` glob until 2026-12-14, so Chapter
    Review (quill/ui/podcasts) and Search Sources (quill/ui/radio) were never read."""
    _write(tmp_path, "quill/ui/top.py", _DCLICK_ONLY)
    _write(tmp_path, "quill/ui/podcasts/nested.py", _DCLICK_ONLY)
    _write(tmp_path, "quill/apps/some_app/dialogs.py", _DCLICK_ONLY)
    flagged = {message.split(":", 1)[0] for message in check_listbox_activation(tmp_path)}
    assert flagged == {
        "quill/ui/top.py",
        "quill/ui/podcasts/nested.py",
        "quill/apps/some_app/dialogs.py",
    }


def test_the_shared_enter_hook_counts_as_keyboard_activation(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "quill/ui/podcasts/fixed.py",
        _DCLICK_ONLY + "bind_enter_on_list(self.dialog, self._list, self._go)\n",
    )
    assert check_listbox_activation(tmp_path) == []


def test_every_allowlist_entry_has_a_reason_and_still_needs_one() -> None:
    """No blanket entries, and none left behind once its file is fixed or gone."""
    root = Path(gate.__file__).resolve().parents[2]
    for rel, reason in gate._ALLOWLIST.items():
        assert reason.strip(), rel
        path = root / rel
        assert path.is_file(), f"{rel} is allowlisted but no longer exists"
        src = path.read_text(encoding="utf-8")
        assert gate._DIRECT_DCLICK_RE.search(src), f"{rel} no longer binds a double-click"
