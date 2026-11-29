"""vault.json is created whole and never overwritten (review #2233)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.sync import vault_file


def test_create_leaves_no_staging_file_and_round_trips(tmp_path: Path) -> None:
    info = vault_file.create(tmp_path, "correct horse battery staple")
    assert info.created
    folder = vault_file.vault_path(tmp_path).parent
    assert [p.name for p in folder.iterdir()] == ["vault.json"]
    again = vault_file.open_existing(tmp_path, "correct horse battery staple")
    assert again.key.key == info.key.key


def test_create_refuses_when_another_machine_won_the_race(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_exists = Path.is_file

    def lying_is_file(self: Path) -> bool:  # the pre-check passes, then the file appears
        if self.name == "vault.json":
            return False
        return real_exists(self)

    vault_file.create(tmp_path, "first phrase")
    first = vault_file.vault_path(tmp_path).read_text(encoding="utf-8")
    monkeypatch.setattr(Path, "is_file", lying_is_file)
    with pytest.raises(vault_file.VaultError):
        vault_file.create(tmp_path, "second phrase")
    monkeypatch.undo()
    assert vault_file.vault_path(tmp_path).read_text(encoding="utf-8") == first
    assert [p.name for p in vault_file.vault_path(tmp_path).parent.iterdir()] == ["vault.json"]
