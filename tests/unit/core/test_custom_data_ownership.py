"""Disposable model for the custom-folder uninstall consent boundary."""

import os
from pathlib import Path

import pytest

from quill.core.storage import write_json_atomic
from scripts.build_windows_distribution import build_inno_setup_script


def test_uninstaller_never_recurses_by_name_and_checks_every_candidate():
    for text in (
        build_inno_setup_script("9.9.9"),
        Path("installer/quill.iss").read_text(encoding="utf-8"),
    ):
        removal = text.split("function RemoveQuillOwnedEntries", 1)[1].split(
            "function NormalizedDir", 1
        )[0]
        assert "DelTree(" not in removal
        assert "VerifiedDataFile(Path, Name)" in removal
        assert "GetSHA256OfFile(Path)" in text and ":QuillOwnerV1" in text
        assert "GetFileAttributesW" in text
        step = text[text.index("HasCustom := ") :]
        assert (
            step.index("not UninstallSilent")
            < step.index("MB_DEFBUTTON2, IDNO) = IDYES")
            < step.index("RemoveQuillOwnedEntries(CustomDir)")
        )


def test_only_confirmed_unchanged_created_files_are_eligible(tmp_path, monkeypatch):
    from quill.core import custom_data_ownership as owner

    data = tmp_path / "shared"
    data.mkdir()
    records = tmp_path / "manifest"
    marks = {}
    monkeypatch.setattr(
        owner, "manifest_for", lambda p: records / p.name if p.parent == data else None
    )
    monkeypatch.setattr(owner, "mark", lambda p, value: marks.__setitem__(p.stat().st_ino, value))
    monkeypatch.setattr(owner, "marker", lambda p: marks.get(p.stat().st_ino, ""))
    prior = data / "keymap.json"
    prior.write_text("existing", encoding="utf-8")
    write_json_atomic(prior, {"setting": 1})
    assert not (records / prior.name).exists()
    (data / "library").mkdir()
    book = data / "library" / "book.json"
    write_json_atomic(book, {"book": 1})
    changed = data / "recent.json"
    clean = data / "settings.json"
    replaced = data / "bookmarks.json"
    for path in (changed, clean, replaced):
        write_json_atomic(path, {"sample": 1})
        write_json_atomic(path, {"sample": 2})
        assert owner.verified(path, records / path.name)
    changed.write_text("user edit", encoding="utf-8")
    replacement = data / "copy"
    replacement.write_bytes(replaced.read_bytes())
    replacement.replace(replaced)
    assert not owner.verified(changed, records / changed.name)
    assert not owner.verified(replaced, records / replaced.name)
    assert not owner.verified(book, records / book.name)
    proof = records / clean.name
    expected = proof.read_bytes()
    proof.write_bytes(b"damaged")
    assert not owner.verified(clean, proof)
    proof.write_bytes(expected)

    def remove(consent):
        if consent:
            for candidate in (prior, changed, replaced, book, clean):
                if owner.verified(candidate, records / candidate.name):
                    candidate.unlink()

    remove(False)
    assert clean.exists()
    remove(True)
    assert not clean.exists()
    assert all(p.exists() for p in (prior, book, changed, replaced))


def test_missing_file_metadata_cannot_prevent_a_save(tmp_path, monkeypatch):
    from quill.core import custom_data_ownership as owner

    def unsupported(path, token):
        raise OSError("file streams unsupported")

    proof = tmp_path / "local" / "settings.json"
    monkeypatch.setattr(owner, "manifest_for", lambda path: proof)
    monkeypatch.setattr(owner, "mark", unsupported)
    target = tmp_path / "settings.json"
    write_json_atomic(target, {"still": "saved"})
    assert "saved" in target.read_text(encoding="utf-8")
    assert not proof.exists()


@pytest.mark.skipif(os.name != "nt", reason="Windows file streams")
def test_native_windows_receipt_follows_the_atomic_file(tmp_path, monkeypatch):

    from quill.core import custom_data_ownership as owner
    from quill.core import storage_mode

    folder = tmp_path / "local"
    folder.mkdir()
    data = tmp_path / "shared"
    data.mkdir()
    monkeypatch.setattr(storage_mode, "custom_path", lambda: data.resolve())
    monkeypatch.setattr(
        storage_mode, "storage_mode_path", lambda: folder.resolve() / "storage-mode.json"
    )
    path = data.resolve() / "settings.json"
    proof = folder / "owned-files-v1" / "settings.json"
    write_json_atomic(path, {"reading": "first"})
    assert owner.verified(path, proof)
    write_json_atomic(path, {"reading": "second"})
    assert owner.verified(path, proof)
    path.write_text("changed outside QUILL", encoding="utf-8")
    assert not owner.verified(path, proof)
