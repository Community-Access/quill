"""Applying a Work Persona never silently replaces the user's own shortcuts (#4691 row 15).

A persona that names a keymap called ``save_keymap`` with it, without a word:
every shortcut the user had set by hand was replaced the first time the persona
was applied. Now the user's own shortcuts are asked about and saved beside
keymap.json first, so Import Keymap brings them back.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core import keymap as keymap_module
from quill.core.keymap import DEFAULT_KEYMAP, import_keymap, load_keymap, save_keymap
from quill.core.keymap_profiles import list_keymap_profiles, load_keymap_profile
from quill.core.work_persona import WorkPersona
from quill.ui.main_frame_work_persona import PERSONA_KEYMAP_BACKUP, WorkPersonaMixin

YES, NO = 2, 8


class _Host(WorkPersonaMixin):
    def __init__(self, answer: int) -> None:
        self.features = SimpleNamespace(switch_profile=lambda _id: None)
        self.status: list[str] = []
        self.asked: list[str] = []
        self.frame = None
        self._answer = answer
        self._wx = SimpleNamespace(ICON_QUESTION=0, YES_NO=0, NO_DEFAULT=0, YES=YES)

    def open_file(self, _path: Path, **_kwargs: object) -> None:
        pass

    def _set_status(self, message: str) -> None:
        self.status.append(message)

    def _show_message_box(self, message: str, _title: str, _style: int) -> int:
        self.asked.append(message)
        return self._answer


@pytest.fixture
def keymap_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "keymap.json"
    monkeypatch.setattr(keymap_module, "keymap_path", lambda: path)
    return path


def _profile() -> str:
    """A shipped profile that really differs from the defaults."""
    for name in list_keymap_profiles():
        if load_keymap_profile(name) != DEFAULT_KEYMAP:
            return name
    pytest.skip("no shipped keymap profile differs from the defaults")


def _custom() -> dict[str, str]:
    custom = DEFAULT_KEYMAP.copy()
    custom["file.save"] = "Ctrl+Alt+Shift+F9"
    return custom


def test_the_users_own_shortcuts_are_kept_when_they_say_no(keymap_file: Path) -> None:
    save_keymap(_custom())
    host = _Host(NO)

    host.apply_persona(WorkPersona(name="Work", keymap_profile=_profile()))

    assert len(host.asked) == 1 and "replaces the keyboard shortcuts" in host.asked[0]
    assert load_keymap()["file.save"] == "Ctrl+Alt+Shift+F9"
    assert not (keymap_file.parent / PERSONA_KEYMAP_BACKUP).exists()
    assert "keymap left as it was" in host.status[-1]


def test_yes_replaces_them_and_leaves_a_copy_that_imports_back(keymap_file: Path) -> None:
    save_keymap(_custom())
    profile = _profile()
    host = _Host(YES)

    host.apply_persona(WorkPersona(name="Work", keymap_profile=profile))

    assert load_keymap() == load_keymap_profile(profile)
    backup = keymap_file.parent / PERSONA_KEYMAP_BACKUP
    assert backup.exists()
    assert import_keymap(backup)["file.save"] == "Ctrl+Alt+Shift+F9"
    assert PERSONA_KEYMAP_BACKUP in host.status[-1]


def test_default_shortcuts_are_replaced_without_a_question(keymap_file: Path) -> None:
    profile = _profile()
    host = _Host(NO)

    host.apply_persona(WorkPersona(name="Work", keymap_profile=profile))

    assert host.asked == [], "nothing of the user's own is at stake"
    assert load_keymap() == load_keymap_profile(profile)
    assert "keymap (takes effect next restart)" in host.status[-1]


def test_a_persona_whose_keymap_is_already_in_use_changes_nothing(keymap_file: Path) -> None:
    profile = _profile()
    save_keymap(load_keymap_profile(profile))
    before = keymap_file.read_bytes()
    host = _Host(NO)

    host.apply_persona(WorkPersona(name="Work", keymap_profile=profile))

    assert host.asked == []
    assert keymap_file.read_bytes() == before
    assert "keymap" not in host.status[-1]
