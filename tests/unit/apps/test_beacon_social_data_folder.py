"""Installed Beacon and Social keep their data in the person's own folder."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.apps.beacon import paths as beacon_paths
from quill.apps.social import paths as social_paths

APPS = [
    (beacon_paths, "QUILLBEACON_DATA", "QuillBeacon"),
    (social_paths, "QUILLSOCIAL_DATA", "QuillSocial"),
]


@pytest.mark.parametrize(("module", "variable", "folder"), APPS)
def test_the_shared_runtime_folder_never_holds_the_data(
    module, variable, folder, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The launcher exports the runtime's folder, and an update replaces that."""
    runtime = tmp_path / "runtime"
    monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("QUILL_APP_ROOT", str(runtime))
    monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
    monkeypatch.setattr(module.sys, "platform", "win32")
    assert module.data_dir() == tmp_path / "roaming" / folder
    assert not runtime.exists()

    monkeypatch.setenv(variable, str(tmp_path / "stick"))
    assert module.data_dir() == tmp_path / "stick" / folder
