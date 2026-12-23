"""Interrupted Radio updates must never consume the only remaining profile."""

from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

import pytest

from quill.core import self_update
from quill.core.updater import apply


@pytest.fixture(autouse=True)
def _family_signed(monkeypatch: pytest.MonkeyPatch) -> None:
    """Windows says every download here is the family's (see test_update_signature_policy)."""
    from quill.core.updater import signature_policy, update_trust
    from quill.platform.windows.authenticode import VALID, SignatureCheck

    monkeypatch.setattr(update_trust, "_publisher", lambda: "Jeffrey Bishop")
    monkeypatch.setattr(
        signature_policy,
        "default_verify",
        lambda _p: SignatureCheck(VALID, signer="Jeffrey Bishop"),
    )


@pytest.mark.parametrize("suffix", [".previous", ".failed", ".new"])
@pytest.mark.parametrize("when", ["now", "on_close"])
def test_selected_update_keeps_an_interrupted_profile(tmp_path, monkeypatch, suffix, when):
    app = tmp_path / "Quill Radio"
    (app / "data").mkdir(parents=True)
    old = Path(f"{app}{suffix}") / "data" / "favorites.json"
    old.parent.mkdir(parents=True)
    old.write_bytes(b'["Saved station"]')
    monkeypatch.setattr(self_update, "install_root_and_exe", lambda: (app, app / "QuillRadio.exe"))
    launch = Mock()
    monkeypatch.setattr(self_update, "write_and_launch_helper", launch)

    with pytest.raises(self_update.SelfUpdateError, match="recovery folder"):
        self_update.begin_self_update(
            download_path=tmp_path / "download.zip",
            portable=True,
            app_data_dir=app / "data",
            version="4.0.0",
            current_version="3.0.4",
            when=when,
        )

    assert old.read_bytes() == b'["Saved station"]'
    assert not apply.pending_path(app / "data" / "updates").exists()
    launch.assert_not_called()


def test_unreadable_recovery_state_blocks_staging(tmp_path, monkeypatch):
    app = tmp_path / "Quill Radio"
    app.mkdir()
    recovery = tmp_path / "Quill Radio.previous" / "data"
    original = Path.lstat

    def locked(path):
        if path == recovery:
            raise PermissionError("busy")
        return original(path)

    monkeypatch.setattr(Path, "lstat", locked)
    monkeypatch.setattr(self_update, "install_root_and_exe", lambda: (app, app / "QuillRadio.exe"))
    stage = Mock()
    monkeypatch.setattr(self_update, "stage_portable_update", stage)
    with pytest.raises(self_update.SelfUpdateError, match="Cannot check the recovery folder"):
        self_update.begin_self_update(
            download_path=tmp_path / "download.zip", portable=True, app_data_dir=app / "data"
        )
    stage.assert_not_called()
    assert not (app / "data" / "updates").exists()


@pytest.mark.parametrize("profile", [True, False])
def test_three_successful_starts_only_retire_a_profile_free_backup(tmp_path, profile):
    folder = tmp_path / "Radio.previous"
    folder.mkdir()
    if profile:
        (folder / "data").mkdir()
        (folder / "data" / "stations").write_bytes(b"only copy")
    updates = tmp_path / "updates"
    apply.record_pending(
        updates,
        app_key="radio",
        from_version="3.0.4",
        to_version="4.0.0",
        setup=None,
        portable_previous=folder,
    )
    for _ in range(apply.KEEP_STARTS + 1):
        apply.confirm_started(
            updates,
            app_key="radio",
            app_name="Quill Radio",
            version="4.0.0",
            history_path=tmp_path / "history.jsonl",
            now=datetime.now(UTC),
        )
    assert folder.exists() == profile
    if profile:
        assert (folder / "data" / "stations").read_bytes() == b"only copy"
