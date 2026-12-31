"""GATE-BACKUP: everything a person set up travels, or has a written reason not to.

Moving to a new computer must bring along everything, in every app. The
inventory (``quill/core/quillville/backup_inventory*.py``) is the list; these
tests keep it complete as the code grows, and prove the engine carries it --
abbreviations, dictionaries, sound schemes, places, profiles, QUILL Lite's and
QUILL Scan's own folders -- while secrets, caches and big things stay behind and
are named. The restore of a backup made by the 2026-12-27 engine is here too.
"""

from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path

import pytest

from quill.core.data_location_companions import LITE, SCAN
from quill.core.quillville import backup_extras
from quill.core.quillville.backup import (
    MANIFEST_NAME,
    SUMMARY_NAME,
    backup_family_settings,
    default_sources,
    describe_backup,
    is_secret_name,
    restore_family_settings,
)
from quill.core.quillville.backup_inventory import (
    DECISIONS,
    ENTRIES,
    LOCATIONS,
    backed_up,
    entries_in,
    is_classified,
)
from quill.tools.backup_inventory_audit import discovered_names, unclassified

FIXTURE = Path(__file__).parent / "fixtures" / "family-backup-2026-12-27.zip"
DPAPI_BLOB = "AQAAANCMnd8BFdERjHoAwE/Cl+sBAAAA" + "x" * 40


# -- the inventory is complete -------------------------------------------------- #


def test_every_name_an_app_keeps_is_classified() -> None:
    """A new settings file nobody classified would silently stay on the old computer."""
    missing = unclassified()
    assert not missing, (
        "These names are kept in a data folder but have no row in the backup inventory "
        "(quill/core/quillville/backup_inventory_rows.py or _more.py). Add a row: back it "
        "up, or leave it out with a reason a person could read.\n"
        + "\n".join(f"  {name}  ({where})" for name, where in sorted(missing.items()))
    )


def test_the_scan_sees_the_shapes_it_promises() -> None:
    found = discovered_names()
    for name in ("macros.json", "sound_schemes", "weather_locations.json", "scanner-profiles"):
        assert name in found, name
    assert is_classified("preset-novel.json")


def test_every_row_is_well_formed() -> None:
    seen: set[tuple[str, str]] = set()
    for entry in ENTRIES:
        assert entry.location in LOCATIONS, entry
        assert entry.decision in DECISIONS, entry
        assert entry.why.strip(), entry
        assert (entry.location, entry.name) not in seen, entry
        seen.add((entry.location, entry.name))
        if entry.decision == "backup":
            assert entry.location != "machine", entry
            assert not is_secret_name(entry.name.rstrip("/").rsplit("/", 1)[-1]), entry


def test_the_gaps_of_2026_12_27_are_closed() -> None:
    carried = {(entry.location, entry.name) for entry in backed_up()}
    for row in (
        ("shared", "abbreviations.json"),
        ("shared", "dictionaries/personal.json"),
        ("shared", "macros.json"),
        ("shared", "snippets.json"),
        ("shared", "sound_schemes/"),
        ("shared", "quillin_settings/"),
        ("shared", "publishing-connections.json"),
        ("shared", "mastodon-accounts.json"),
        ("shared", "wordpress-sites.json"),
        ("shared", "weather_locations.json"),
        ("shared", "podcasts_library.json"),
        ("shared", "radio-youtube-saved.json"),
        ("shared", "listening_positions.json"),
        ("lite", "abbreviations.json"),
        ("lite", "dictionaries/personal.json"),
        ("lite", "settings.json"),
        ("scan", "scanner-profiles/"),
        ("scan", "preset-*.json"),
        ("dictation", "dictation.md"),
    ):
        assert row in carried, row


def test_secrets_never_travel() -> None:
    for entry in ENTRIES:
        if entry.name in ("assistant-secret.json", "keys.enc", "remote-site-secrets.json"):
            assert entry.decision == "secret", entry


def test_companion_local_lists_agree_with_the_inventory() -> None:
    """What stays on this computer when Lite's and Scan's folders follow a synced folder."""
    for companion, location in ((LITE, "lite"), (SCAN, "scan")):
        rows = {entry.name.rstrip("/"): entry for entry in entries_in(location)}
        for name in companion.local:
            assert name in rows, (companion.name, name)
            assert rows[name].decision != "backup", (companion.name, name)
        for name, entry in rows.items():
            if entry.decision in ("machine", "log") and "/" not in name:
                assert name in companion.local, (companion.name, name)


# -- the engine carries it ------------------------------------------------------- #


def _write(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture
def computer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Path]:
    """One computer's family folders, and the inventory pointed at them."""
    folders = {name: tmp_path / "old" / name for name in ("shared", "lite", "scan", "dictation")}

    def location_dir(location: str) -> Path | None:
        return folders.get(location)

    monkeypatch.setattr(backup_extras, "location_dir", location_dir)
    monkeypatch.setattr(backup_extras, "_extra_folders", lambda _shared: [])
    return folders


def _fill(folders: dict[str, Path]) -> None:
    shared, lite, scan = folders["shared"], folders["lite"], folders["scan"]
    _write(shared / "settings.json", {"font": "Arial", "wordpress_password": "hunter2"})
    _write(shared / "abbreviations.json", {"brb": "be right back"})
    _write(shared / "dictionaries" / "personal.json", ["Quillville"])
    _write(shared / "dictionaries" / "en_US-download.json", ["not mine"])
    _write(shared / "sound_schemes" / "Calm" / "scheme.json", {"name": "Calm"})
    (shared / "sound_schemes" / "Calm" / "open.wav").write_bytes(b"RIFF....WAVE")
    _write(shared / "weather_locations.json", {"places": ["Denver"]})
    _write(shared / "listening_positions.json", {"example": 1234})
    _write(shared / "player-last-session.json", {"rows": [["Private", "/private/player-file", 0]]})
    _write(shared / "mastodon-accounts.json", {"accounts": [{"handle": "@me@example.social"}]})
    _write(shared / "wordpress-sites.json", {"sites": [{"name": "My Blog", "site_url": "x"}]})
    _write(
        shared / "publishing-connections.json",
        {"connections": [{"provider_id": "micropub", "label": "micro.blog/me"}]},
    )
    _write(shared / "assistant-secret.json", {"protected_secret": DPAPI_BLOB})
    _write(shared / "logs" / "quill.json", {"log": True})
    (shared / "backups").mkdir(parents=True)
    (shared / "backups" / "doc.bak").write_text("an old version", encoding="utf-8")
    _write(lite / "settings.json", {"theme": "dark"})
    _write(lite / "abbreviations.json", {"omw": "on my way"})
    _write(lite / "dictionaries" / "personal.json", ["Lite"])
    (lite / "dictation.md").parent.mkdir(parents=True, exist_ok=True)
    (lite / "dictation.md").write_text("# Words\nQuillville\n", encoding="utf-8")
    _write(lite / "recovery" / "slot.json", {"unsaved": True})
    _write(scan / "options.json", {"announce": True})
    _write(scan / "scanner-profiles" / "Book.json", {"dpi": 300})
    _write(scan / "preset-novel.json", {"pages": 2})
    _write(scan / "scanner.json", {"device": "this computer's scanner"})


def test_a_backup_carries_what_people_made_and_names_what_it_leaves(
    tmp_path: Path, computer: dict[str, Path]
) -> None:
    _fill(computer)
    target = tmp_path / "family.zip"
    result = backup_family_settings(target, stamped="2026-12-27T20:00:00")
    assert result.ok, result
    with zipfile.ZipFile(target) as archive:
        names = set(archive.namelist())
        manifest = json.loads(archive.read(MANIFEST_NAME))
        everything = b"".join(archive.read(n) for n in names).decode("utf-8", "replace")
        summary = archive.read(SUMMARY_NAME).decode("utf-8")
    for carried in (
        "apps/quill/abbreviations.json",
        "apps/quill/dictionaries/personal.json",
        "apps/family/sound_schemes/Calm/scheme.json",
        "apps/family/sound_schemes/Calm/open.wav",
        "apps/weather/weather_locations.json",
        "apps/player/listening_positions.json",
        "apps/quilllite/abbreviations.json",
        "apps/quilllite/dictionaries/personal.json",
        "apps/quilllite/dictation.md",
        "apps/quillscan/scanner-profiles/Book.json",
        "apps/quillscan/preset-novel.json",
    ):
        assert carried in names, carried
    for left in ("scanner.json", "recovery/slot.json", "en_US-download", "logs/", "doc.bak"):
        assert not any(left in name for name in names), left
    assert "hunter2" not in everything and "AQAAANCMnd8" not in everything
    assert not any("player-last-session.json" in name for name in names)
    assert "/private/player-file" not in everything
    session = next(row for row in ENTRIES if row.name == "player-last-session.json")
    assert session.decision == "machine" and "local paths" in session.why
    assert manifest["format"] == 2
    accounts = manifest["sign_in_again"]
    assert "Mastodon: @me@example.social" in accounts
    assert "WordPress: My Blog" in accounts
    assert "Micro.blog: micro.blog/me" in accounts
    assert "your AI provider (its key)" in accounts
    assert any("timestamped backups of your documents" in item for item in manifest["left_out"])
    assert str(computer["shared"] / "backups") in result.message
    assert "Mastodon: @me@example.social" in result.message
    assert "Mastodon: @me@example.social" in summary


def test_a_backup_comes_back_on_a_new_computer(
    tmp_path: Path, computer: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _fill(computer)
    target = tmp_path / "family.zip"
    assert backup_family_settings(target, stamped="now").ok
    new = {name: tmp_path / "new" / name for name in computer}
    monkeypatch.setattr(backup_extras, "location_dir", lambda location: new.get(location))
    result = restore_family_settings(target)
    assert result.ok and result.restored >= 10
    assert json.loads((new["shared"] / "abbreviations.json").read_text()) == {
        "brb": "be right back"
    }
    assert (new["shared"] / "sound_schemes" / "Calm" / "open.wav").read_bytes() == b"RIFF....WAVE"
    assert (new["lite"] / "dictation.md").read_text(encoding="utf-8").startswith("# Words")
    assert (new["scan"] / "scanner-profiles" / "Book.json").is_file()
    assert not (new["scan"] / "scanner.json").exists()
    assert not (new["shared"] / "player-last-session.json").exists()
    assert json.loads((new["shared"] / "listening_positions.json").read_text()) == {"example": 1234}
    assert "Mastodon: @me@example.social" in result.sign_in_again
    assert "sign in again to" in result.message


def test_restore_refuses_what_its_rows_do_not_carry(
    tmp_path: Path, computer: dict[str, Path]
) -> None:
    _fill(computer)
    target = tmp_path / "family.zip"
    assert backup_family_settings(target, stamped="now").ok
    with zipfile.ZipFile(target, "a") as archive:
        archive.writestr("apps/quill/run.exe", b"MZ")
        archive.writestr("apps/quill/macros.wav", b"RIFF")  # a sound only inside a folder
        archive.writestr("apps/family/sound_schemes/../../escape.json", "{}")
        archive.writestr("apps/quill/dictionaries/other.json", "[]")
        archive.writestr("apps/quillscan/scanner.json", "{}")
    for folder in computer.values():
        shutil.rmtree(folder, ignore_errors=True)
    result = restore_family_settings(target)
    assert not (computer["shared"] / "run.exe").exists()
    assert not (computer["shared"] / "macros.wav").exists()
    assert not (tmp_path / "old" / "escape.json").exists()
    assert not (computer["shared"] / "dictionaries" / "other.json").exists()
    assert not (computer["scan"] / "scanner.json").exists()
    assert "apps/quill/run.exe" in result.skipped


def test_default_sources_read_the_inventory(quill_data_dir: Path) -> None:
    sources = default_sources()
    keys = {source.app_key for source in sources}
    assert {"quill", "quilllite", "quillscan", "radio", "cast", "weather", "family"} <= keys
    for source in sources:
        assert source.location in LOCATIONS
        assert not any(is_secret_name(name.rsplit("/", 1)[-1]) for name in source.files)


# -- a backup made by the 2026-12-27 engine ------------------------------------------- #


def test_an_older_backup_is_described(tmp_path: Path) -> None:
    contents = describe_backup(FIXTURE)
    assert contents is not None and contents.format == 1
    assert [key for key, _ in contents.apps] == [
        "quill",
        "quillville",
        "radio",
        "cast",
        "player",
        "quillscan",
    ]
    assert contents.sign_in_again == ()


def test_an_older_backup_restores_into_newer_apps(
    tmp_path: Path, computer: dict[str, Path]
) -> None:
    result = restore_family_settings(FIXTURE)
    assert result.ok, result
    assert result.restored == 13
    assert not result.failed
    shared = computer["shared"]
    assert json.loads((shared / "keymap.json").read_text())["file.save"] == "Ctrl+S"
    favorites = json.loads((shared / "radio_favorites.json").read_text())
    assert favorites["favorites"][0]["name"] == "WAMU 88.5"
    # radio/bookmarks.json in the old file: bookmarks belong to QUILL's row now,
    # in the same folder, and still come back.
    assert (shared / "bookmarks.json").is_file()
    assert (computer["scan"] / "options.json").is_file()
    assert "wordpress_password" not in (shared / "settings.json").read_text()
    assert "Passwords, keys and sign-ins are not included" in result.message


def test_an_older_backup_restores_through_the_next_launch(
    tmp_path: Path, computer: dict[str, Path]
) -> None:
    from quill.core.quillville.restore_at_launch import apply_pending_restore, stage_restore

    stage = tmp_path / "machine"
    assert stage_restore(FIXTURE, folder=stage) is not None
    said: list[str] = []
    result = apply_pending_restore(folder=stage, others_open=list, tell=said.append)
    assert result is not None and result.restored == 13
    assert said and "Quill Radio" in said[0] and "QUILL Scan" in said[0]
    assert (computer["shared"] / "podcasts_library.json").is_file()


def test_the_restore_review_accepts_old_and_new_backups(
    tmp_path: Path, computer: dict[str, Path]
) -> None:
    """The check every app runs before asking Yes or No reads both formats."""
    from quill.core.quillville.restore_stage_archive import review_restore_source

    old = review_restore_source(FIXTURE)
    assert old is not None and old.contents.format == 1
    _fill(computer)
    target = tmp_path / "family.zip"
    assert backup_family_settings(target, stamped="now").ok
    new = review_restore_source(target)
    assert new is not None
    assert "Mastodon: @me@example.social" in new.contents.sign_in_again
    assert any(name.endswith("open.wav") for name in new.contents.files)


def test_guarded_cast_state_requires_its_own_backup(tmp_path, computer):
    from quill.core.podcasts import public_collection_library as guarded
    from quill.core.quillville.backup import BackupSource

    _fill(computer)
    base = computer["shared"]
    private = base / guarded.FILENAME
    private.write_bytes(b'{"private":"https://publisher.example.org/guarded.xml"}')
    downloads = base / guarded.DOWNLOAD_DIR
    downloads.mkdir()
    (downloads / "guarded-audio.mp3").write_bytes(b"private media")
    entries = {row.name: row for row in ENTRIES}
    for name in (guarded.FILENAME, guarded.DOWNLOAD_DIR + "/"):
        assert entries[name].app == "cast"
        assert entries[name].decision == "app_backup"
        assert entries[name] not in backed_up()
    target = tmp_path / "family-with-guarded.zip"
    result = backup_family_settings(target, stamped="now")
    assert result.ok
    assert "versioned Back Up command" in result.message
    assert "download them again explicitly" in result.message
    with zipfile.ZipFile(target) as archive:
        assert not any(
            guarded.FILENAME in name for name in archive.namelist() if name.startswith("apps/")
        )
        assert not any(
            guarded.DOWNLOAD_DIR in name for name in archive.namelist() if name.startswith("apps/")
        )
        summary = archive.read(SUMMARY_NAME).decode()
        assert "versioned Back Up command" in summary
        assert "publisher.example.org" not in summary
    # Even an explicit generic source or crafted family archive cannot turn
    # the private sidecar into a generic restore path.
    custom = [
        BackupSource("cast", "Cast", base, (guarded.FILENAME, guarded.DOWNLOAD_DIR + "/"), "shared")
    ]
    custom_zip = tmp_path / "custom.zip"
    assert backup_family_settings(custom_zip, stamped="now", sources=custom).files == 0
    malicious = tmp_path / "misrouted.zip"
    with zipfile.ZipFile(malicious, "w") as archive:
        archive.writestr(
            MANIFEST_NAME,
            json.dumps({
                "format": 1,
                "kind": "quillville-family-settings",
                "apps": [{"key": "cast", "name": "Cast", "files": [guarded.FILENAME]}],
            }),
        )
        archive.writestr("apps/cast/" + guarded.FILENAME, b'{"overwrite":true}')
    before = private.read_bytes()
    result = restore_family_settings(malicious, sources=custom)
    assert result.restored == 0 and private.read_bytes() == before
