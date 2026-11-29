"""A portable copy is restricted to its own data and standards (Jeff, 2026-11-28).

It uses only its own folder and settings, never reads or writes the installed
app's data, and imports only what the portable app itself owns.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core import storage_mode
from quill.core.lite import paths as lite_paths
from quill.core.lite import settings as settings_mod
from quill.core.lite import spelling
from quill.core.settings_portable import UNMARKED


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for name in ("QUILL_LITE_DATA_DIR", "QUILL_PORTABLE", "QUILL_APP_ROOT"):
        monkeypatch.delenv(name, raising=False)
    exe_dir = tmp_path / "fake-python" / "bin"
    exe_dir.mkdir(parents=True)
    monkeypatch.setattr(storage_mode.sys, "executable", str(exe_dir / "python.exe"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "host-profile"))


def test_a_damaged_portable_folder_never_falls_back_to_the_host(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    damaged = tmp_path / "QuillLite"  # no launcher, no data folder: not verifiable
    damaged.mkdir()
    monkeypatch.setenv("QUILL_PORTABLE", "1")
    monkeypatch.setenv("QUILL_APP_ROOT", str(damaged))

    assert lite_paths.data_dir() == (damaged / "data" / "QuillLite").resolve()
    assert not (tmp_path / "host-profile").exists()


def test_a_portable_copy_that_cannot_find_itself_stops_instead_of_using_the_host(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("QUILL_PORTABLE", "1")

    with pytest.raises(lite_paths.PortableDataUnavailableError):
        lite_paths.data_dir()
    assert not (tmp_path / "host-profile").exists()


def test_a_portable_copy_never_shares_quills_dictionary(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    own = tmp_path / "own"
    settings = SimpleNamespace(share_quill_dictionary=True)
    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path / "quill")

    assert spelling.dictionary_dir(settings, own) == tmp_path / "quill"  # installed: shared
    monkeypatch.setenv("QUILL_PORTABLE", "1")
    assert spelling.dictionary_dir(settings, own) == own
    assert not spelling.sharing_quill_dictionary(settings)


def test_the_importer_takes_only_what_quill_lite_wrote() -> None:
    mapping = {"font_size": 19}
    quill_export = {
        "schema_version": 1,
        "app": "quill",
        "settings": {f"s{i}": i for i in range(109)},
    }
    assert settings_mod.import_portable(mapping)[1].foreign_app == UNMARKED
    assert settings_mod.import_portable({"settings": mapping})[1].foreign_app == UNMARKED
    assert settings_mod.import_portable(quill_export)[1].foreign_app == "quill"
    own = {"schema_version": 1, "app": "quilllite", "settings": mapping}
    imported, report = settings_mod.import_portable(own)
    assert not report.foreign_app and imported.font_size == 19
