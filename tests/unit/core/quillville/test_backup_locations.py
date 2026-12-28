"""Issue #5290: one app key, two folders, the same file name in both.

``family`` keeps ``dictation.md`` in QUILL's data folder (the word list from
before it moved) and in the family's dictation folder (the current one). A
format-2 backup wrote both as ``apps/family/dictation.md``: the zip had one name
twice, a restore wrote the current list over the legacy one and never touched the
dictation folder, and the staged review refused the whole file.

Every file here is synthetic and lives under ``tmp_path``.
"""

from __future__ import annotations

import json
import warnings
import zipfile
from pathlib import Path

import pytest

from quill.core.quillville import restore_stage_archive
from quill.core.quillville.backup import (
    MANIFEST_NAME,
    BackupSource,
    backup_family_settings,
    describe_backup,
    restore_family_settings,
)
from quill.core.quillville.backup_layout import (
    DUPLICATE_SENTENCE,
    MALFORMED_SENTENCE,
    TOO_NEW_SENTENCE,
)
from quill.core.quillville.restore_at_launch import (
    PENDING_NAME,
    apply_pending_restore,
    stage_restore,
)
from quill.core.quillville.restore_stage_archive import review_restore_source

LEGACY = "# Words from before the move\nOldword\n"
CURRENT = "# Words\nQuillville\nNemotron\n"
SHARED_FILES = ("family_preferences.json", "dictation.md")
DICTATION_FILES = ("family_dictation.json", "dictation.md", "dictation-before-merge.md")


def _sources(root: Path) -> list[BackupSource]:
    return [
        BackupSource("family", "Family settings", root / "shared", SHARED_FILES, "shared"),
        BackupSource("family", "Family settings", root / "dictation", DICTATION_FILES, "dictation"),
        BackupSource("quill", "QUILL", root / "shared", ("settings.json",), "shared"),
    ]


def _fill(root: Path, *, legacy: bool = True, current: bool = True) -> None:
    shared, dictation = root / "shared", root / "dictation"
    shared.mkdir(parents=True, exist_ok=True)
    dictation.mkdir(parents=True, exist_ok=True)
    (shared / "family_preferences.json").write_text('{"quiet": true}', encoding="utf-8")
    (shared / "settings.json").write_text('{"font": 21}', encoding="utf-8")
    if legacy:
        (shared / "dictation.md").write_text(LEGACY, encoding="utf-8")
    if current:
        (dictation / "dictation.md").write_text(CURRENT, encoding="utf-8")
        (dictation / "family_dictation.json").write_text('{"engine": "local"}', encoding="utf-8")
        (dictation / "dictation-before-merge.md").write_text("# Before\nMerged\n", encoding="utf-8")


def _backup(tmp_path: Path, **fill: bool) -> Path:
    old = tmp_path / "old"
    _fill(old, **fill)
    target = tmp_path / "family.zip"
    result = backup_family_settings(target, stamped="2026-12-28T09:00:00", sources=_sources(old))
    assert result.ok and not result.failed, result
    return target


def _manifest(path: Path) -> dict[str, object]:
    with zipfile.ZipFile(path) as archive:
        data = json.loads(archive.read(MANIFEST_NAME))
    assert isinstance(data, dict)
    return data


def _old_archive(path: Path, entries: list[tuple[str, str]], *, form: int = 2) -> Path:
    """A backup laid out as the format-1/2 writer laid it out: no folder in any name."""
    files: dict[str, list[str]] = {}
    for name, _text in entries:
        _apps, key, relative = name.split("/", 2)
        files.setdefault(key, []).append(relative)
    manifest = {
        "format": form,
        "kind": "quillville-family-settings",
        "created": "2026-12-27T20:00:00",
        "apps": [{"key": key, "name": key, "files": names} for key, names in files.items()],
        "sign_in_again": [],
        "left_out": [],
        "note": "",
    }
    with warnings.catch_warnings(), zipfile.ZipFile(path, "w") as archive:
        # zipfile warns on a duplicate name -- which is the old writer's bug.
        warnings.simplefilter("ignore", UserWarning)
        for name, text in entries:
            archive.writestr(name, text)
        archive.writestr(MANIFEST_NAME, json.dumps(manifest))
    return path


def _new_computer(tmp_path: Path) -> tuple[Path, list[BackupSource]]:
    new = tmp_path / "new"
    (new / "shared").mkdir(parents=True)
    (new / "dictation").mkdir(parents=True)
    return new, _sources(new)


# -- the new layout ------------------------------------------------------------- #


def test_each_folder_keeps_its_own_name_in_the_zip(tmp_path: Path) -> None:
    target = _backup(tmp_path)
    with zipfile.ZipFile(target) as archive:
        names = archive.namelist()
        assert archive.read("apps/family/dictation.md").decode("utf-8") == LEGACY
        assert archive.read("apps/family/@dictation/dictation.md").decode("utf-8") == CURRENT
    assert len(names) == len(set(names))
    assert "apps/family/@dictation/family_dictation.json" in names
    assert "apps/family/@dictation/dictation-before-merge.md" in names
    # The home folder's names are exactly what every released reader expects.
    assert "apps/family/family_preferences.json" in names
    assert "apps/quill/settings.json" in names
    manifest = _manifest(target)
    assert manifest["format"] == 3
    contents = describe_backup(target)
    assert contents is not None and contents.format == 3
    assert contents.apps == (("family", "Family settings"), ("quill", "QUILL"))
    assert "family/@dictation/dictation.md" in contents.files
    assert "family/dictation.md" in contents.files


def test_two_folders_round_trip_with_their_own_bytes(tmp_path: Path) -> None:
    target = _backup(tmp_path)
    new, sources = _new_computer(tmp_path)
    result = restore_family_settings(target, sources=sources)
    assert result.ok and not result.failed and not result.skipped, result
    assert result.restored == 6
    assert (new / "shared" / "dictation.md").read_text(encoding="utf-8") == LEGACY
    assert (new / "dictation" / "dictation.md").read_text(encoding="utf-8") == CURRENT
    assert json.loads((new / "dictation" / "family_dictation.json").read_text()) == {
        "engine": "local"
    }
    assert (new / "dictation" / "dictation-before-merge.md").is_file()
    assert json.loads((new / "shared" / "settings.json").read_text()) == {"font": 21}


def test_only_the_legacy_list_still_says_where_it_lives(tmp_path: Path) -> None:
    """A name another folder of its key also carries can never be written as format 2."""
    target = _backup(tmp_path, current=False)
    assert _manifest(target)["format"] == 3
    new, sources = _new_computer(tmp_path)
    result = restore_family_settings(target, sources=sources)
    assert result.ok and not result.failed, result
    assert (new / "shared" / "dictation.md").read_text(encoding="utf-8") == LEGACY
    assert not (new / "dictation" / "dictation.md").exists()


def test_a_backup_with_one_folder_per_app_is_still_format_2(tmp_path: Path) -> None:
    old = tmp_path / "old"
    (old / "shared").mkdir(parents=True)
    (old / "shared" / "settings.json").write_text('{"font": 21}', encoding="utf-8")
    target = tmp_path / "family.zip"
    sources = [BackupSource("quill", "QUILL", old / "shared", ("settings.json",), "shared")]
    assert backup_family_settings(target, stamped="now", sources=sources).ok
    assert _manifest(target)["format"] == 2
    with zipfile.ZipFile(target) as archive:
        assert archive.namelist()[0] == "apps/quill/settings.json"


def test_an_older_reader_refuses_a_format_3_backup_and_reads_a_format_2_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A released app reads up to format 2: a new backup it cannot place is refused whole."""
    located = _backup(tmp_path)
    plain = tmp_path / "plain.zip"
    _old_archive(plain, [("apps/quill/settings.json", '{"font": 21}')])
    monkeypatch.setattr(restore_stage_archive, "FORMAT_VERSION", 2)
    assert review_restore_source(located) is None
    assert review_restore_source(plain) is not None


# -- staging: review, the approved copy, the one-time claim ---------------------- #


def test_a_two_folder_backup_stages_and_restores_at_the_next_launch(tmp_path: Path) -> None:
    target = _backup(tmp_path)
    review = review_restore_source(target)
    assert review is not None
    assert review.contents.apps == (("family", "Family settings"), ("quill", "QUILL"))
    stage = tmp_path / "machine"
    pending = stage_restore(target, folder=stage, approved=review)
    assert pending is not None and pending.fingerprint
    new, sources = _new_computer(tmp_path)
    assert not any((new / "dictation").iterdir())
    said: list[str] = []
    result = apply_pending_restore(
        folder=stage, sources=sources, others_open=list, tell=said.append
    )
    assert result is not None and result.ok and not result.failed and not result.skipped
    assert (new / "shared" / "dictation.md").read_text(encoding="utf-8") == LEGACY
    assert (new / "dictation" / "dictation.md").read_text(encoding="utf-8") == CURRENT
    assert not (stage / PENDING_NAME).exists()
    assert not list(stage.glob("pending-family-restore-*.zip"))
    assert said and "Restored from family.zip" in said[0]
    # Claimed once: a second launch finds nothing to apply.
    assert apply_pending_restore(folder=stage, sources=sources, others_open=list) is None


# -- archives made before the fix ------------------------------------------------ #


def _format_2_with_both(tmp_path: Path, second: str = "apps/family/dictation.md") -> Path:
    """What the format-2 writer made when both dictation lists existed."""
    return _old_archive(
        tmp_path / "old-family.zip",
        [
            ("apps/family/family_preferences.json", '{"quiet": true}'),
            ("apps/family/dictation.md", LEGACY),
            ("apps/family/family_dictation.json", '{"engine": "local"}'),
            (second, CURRENT),
        ],
    )


@pytest.mark.parametrize("second", ["apps/family/dictation.md", "apps/family/Dictation.md"])
def test_a_backup_naming_one_file_twice_is_refused_whole(tmp_path: Path, second: str) -> None:
    archive = _format_2_with_both(tmp_path, second)
    assert describe_backup(archive) is None
    assert review_restore_source(archive) is None
    stage = tmp_path / "machine"
    assert stage_restore(archive, folder=stage) is None
    assert not (stage / PENDING_NAME).exists()
    new, sources = _new_computer(tmp_path)
    (new / "shared" / "dictation.md").write_text("mine", encoding="utf-8")
    result = restore_family_settings(archive, sources=sources)
    assert not result.ok and result.restored == 0
    assert result.message == DUPLICATE_SENTENCE
    assert "Nothing was changed" in result.message
    assert (new / "shared" / "dictation.md").read_text(encoding="utf-8") == "mine"
    assert not (new / "shared" / "family_preferences.json").exists()
    assert not any((new / "dictation").iterdir())


def test_an_older_backup_puts_each_unambiguous_file_in_its_only_folder(tmp_path: Path) -> None:
    """``family_dictation.json`` lives only in the dictation folder; it goes there."""
    archive = _old_archive(
        tmp_path / "old-family.zip",
        [
            ("apps/family/family_preferences.json", '{"quiet": true}'),
            ("apps/family/family_dictation.json", '{"engine": "local"}'),
            ("apps/quill/settings.json", '{"font": 21}'),
        ],
    )
    assert review_restore_source(archive) is not None
    new, sources = _new_computer(tmp_path)
    result = restore_family_settings(archive, sources=sources)
    assert result.ok and result.restored == 3 and not result.failed, result
    assert (new / "shared" / "family_preferences.json").is_file()
    assert (new / "dictation" / "family_dictation.json").is_file()
    assert not (new / "shared" / "family_dictation.json").exists()


def test_an_older_backup_never_guesses_which_folder_a_shared_name_came_from(
    tmp_path: Path,
) -> None:
    archive = _old_archive(
        tmp_path / "old-family.zip",
        [
            ("apps/family/family_preferences.json", '{"quiet": true}'),
            ("apps/family/dictation.md", CURRENT),
        ],
    )
    new, sources = _new_computer(tmp_path)
    (new / "shared" / "dictation.md").write_text("legacy here", encoding="utf-8")
    (new / "dictation" / "dictation.md").write_text("current here", encoding="utf-8")
    result = restore_family_settings(archive, sources=sources)
    assert result.restored == 1
    assert len(result.failed) == 1
    assert "does not say which of its folders" in result.failed[0]
    assert (new / "shared" / "dictation.md").read_text(encoding="utf-8") == "legacy here"
    assert (new / "dictation" / "dictation.md").read_text(encoding="utf-8") == "current here"
    assert (new / "shared" / "family_preferences.json").is_file()
    assert "1 could not be restored" in result.message


def test_an_older_single_folder_backup_restores_as_before(tmp_path: Path) -> None:
    archive = _old_archive(
        tmp_path / "old.zip",
        [
            ("apps/quill/settings.json", '{"font": 21}'),
            ("apps/family/family_preferences.json", '{"quiet": true}'),
        ],
    )
    new, sources = _new_computer(tmp_path)
    result = restore_family_settings(archive, sources=sources)
    assert result.ok and result.restored == 2 and not result.failed and not result.skipped
    assert json.loads((new / "shared" / "settings.json").read_text()) == {"font": 21}
    stage = tmp_path / "machine"
    assert stage_restore(archive, folder=stage) is not None
    again = apply_pending_restore(folder=stage, sources=sources, others_open=list)
    assert again is not None and again.ok and again.restored == 2


@pytest.mark.parametrize(
    ("entry", "form"),
    [
        ("apps/family/@dictation/dictation.md", 2),  # a mark before format 3
        ("apps/family/@shared/dictation.md", 3),  # the home folder is never marked
        ("apps/family/@machine/cache.json", 3),  # caches never travel
        ("apps/family/@nowhere/dictation.md", 3),
    ],
)
def test_a_misplaced_folder_mark_is_refused_whole(tmp_path: Path, entry: str, form: int) -> None:
    archive = _old_archive(
        tmp_path / "odd.zip",
        [("apps/family/family_preferences.json", '{"quiet": true}'), (entry, CURRENT)],
        form=form,
    )
    assert describe_backup(archive) is None
    assert review_restore_source(archive) is None
    new, sources = _new_computer(tmp_path)
    result = restore_family_settings(archive, sources=sources)
    assert not result.ok and result.message == MALFORMED_SENTENCE
    assert not (new / "shared" / "family_preferences.json").exists()


def test_a_backup_from_a_newer_format_is_refused(tmp_path: Path) -> None:
    archive = _old_archive(
        tmp_path / "future.zip", [("apps/quill/settings.json", '{"font": 21}')], form=4
    )
    assert review_restore_source(archive) is None
    new, sources = _new_computer(tmp_path)
    result = restore_family_settings(archive, sources=sources)
    assert not result.ok and result.message == TOO_NEW_SENTENCE
    assert not (new / "shared" / "settings.json").exists()
