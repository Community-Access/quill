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


def _rewrite(tmp_path: Path, **changes: object) -> None:
    import json

    path = vault_file.vault_path(tmp_path)
    envelope = json.loads(path.read_text(encoding="utf-8"))
    for name, value in changes.items():
        if value is None:
            envelope.pop(name, None)
        else:
            envelope[name] = value
    path.write_text(json.dumps(envelope), encoding="utf-8")


def test_open_derives_with_the_parameters_the_vault_was_made_with(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """#2316: the stored n/r/p were decorative, so raising the cost later would
    have made every existing vault read as "recovery phrase does not match"."""
    from quill.core.sync import crypto

    monkeypatch.setattr(crypto, "_SCRYPT_N", 2**14)
    made = vault_file.create(tmp_path, "made with a cheaper cost")
    monkeypatch.setattr(crypto, "_SCRYPT_N", 2**15)  # a later build raises it
    again = vault_file.open_existing(tmp_path, "made with a cheaper cost")
    assert again.key.key == made.key.key


@pytest.mark.parametrize(
    "changes",
    [{"n": 3}, {"n": 2**30}, {"r": 0}, {"p": "many"}, {"n": True}],
)
def test_unusable_stored_parameters_are_refused(tmp_path: Path, changes: dict) -> None:
    vault_file.create(tmp_path, "a phrase")
    _rewrite(tmp_path, **changes)
    with pytest.raises(vault_file.VaultError, match="not readable"):
        vault_file.open_existing(tmp_path, "a phrase")


def test_a_vault_without_its_check_value_is_refused(tmp_path: Path) -> None:
    """#2316: a missing check skipped verification, so any phrase was accepted."""
    vault_file.create(tmp_path, "the right phrase")
    _rewrite(tmp_path, check=None)
    with pytest.raises(vault_file.VaultError):
        vault_file.open_existing(tmp_path, "the wrong phrase")
