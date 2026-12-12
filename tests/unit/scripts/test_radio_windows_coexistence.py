"""Offline coverage for the hosted Windows Radio/Cast installer check."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core import ipc
from quill.core.lineups import ops
from quill.core.lineups.handoff import ACTION, read_request
from quill.core.lineups.store import LineupStore
from quill.core.podcasts import history as cast_history
from quill.core.podcasts import subscriptions
from quill.core.radio import history as radio_history
from standalone.radio.scripts import verify_windows_coexistence as pair
from standalone.radio.scripts import verify_windows_upgrade as upgrade

HOSTED = {
    "RUNNER_OS": "Windows",
    "GITHUB_ACTIONS": "true",
    "RUNNER_ENVIRONMENT": "github-hosted",
    "RADIO_TEST_RUNNER": "github-hosted",
    "GITHUB_REPOSITORY": "Community-Access/quill",
}


@pytest.mark.parametrize(
    "key, value",
    [
        ("GITHUB_ACTIONS", "false"),
        ("RUNNER_OS", "Linux"),
        ("RUNNER_ENVIRONMENT", "self-hosted"),
        ("RADIO_TEST_RUNNER", "self-hosted"),
        ("GITHUB_REPOSITORY", "unrelated/project"),
        ("QUILL_DATA_DIR", "existing-profile"),
    ],
)
def test_non_hosted_or_redirected_runner_never_installs(monkeypatch, tmp_path, key, value):
    monkeypatch.setattr(upgrade, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.delenv("QUILL_DATA_DIR", raising=False)
    for variable, expected in HOSTED.items():
        monkeypatch.setenv(variable, expected)
    upgrade.require_runner()
    monkeypatch.setenv(key, value)
    install = Mock()
    monkeypatch.setattr(pair, "subprocess", install)
    monkeypatch.setattr(upgrade, "asset", Mock())
    with pytest.raises(RuntimeError, match="GitHub-hosted"):
        upgrade.main()
    with pytest.raises(RuntimeError, match="GitHub-hosted"):
        pair.check(tmp_path, tmp_path, tmp_path, "candidate")
    upgrade.asset.assert_not_called()
    assert not install.mock_calls


def test_existing_profile_stops_before_download(monkeypatch, tmp_path):
    monkeypatch.setattr(upgrade, "require_runner", lambda: None)
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(upgrade, "asset", Mock())
    (tmp_path / "Quill").mkdir()
    with pytest.raises(RuntimeError, match="clean profile"):
        upgrade.main()
    upgrade.asset.assert_not_called()


def test_both_apps_read_and_preserve_the_offline_fixture(quill_data_dir):
    upgrade.seed(quill_data_dir, "Installed")
    radio = radio_history.load_history(quill_data_dir)
    cast = cast_history.load_history(quill_data_dir)
    assert not radio.check_updates_on_startup and not cast.check_updates_on_startup
    assert not radio.catalog_enabled and not radio.catalog_refresh_on_startup
    assert not radio.podcast_refresh_on_launch and not radio.podcast_refresh_minutes
    assert not cast.podcast_check_enabled and not cast.podcast_check_interval_minutes
    assert not radio.resume_on_launch and not cast.resume_on_launch
    assert radio.close_action == cast.close_action == "exit"
    assert radio.onboarding.completed_first_run and cast.onboarding.completed_first_run
    library = subscriptions.load_library(quill_data_dir, strict=True)
    assert library.shows[0].episodes[0].position_ms == 123000
    subscriptions.save_library(quill_data_dir, library)
    cast_history.save_history(quill_data_dir, cast)
    radio_history.save_history(quill_data_dir, radio)
    upgrade.verify(quill_data_dir, "Installed")


def test_only_local_dev_installer_and_matching_runtime_are_accepted(tmp_path):
    version = "2.0.0-dev.20261212.8"
    assert pair.cast_setup(version).name == f"QUILL-Cast-Setup-Shared-{version}.exe"
    with pytest.raises(ValueError):
        pair.cast_setup("2.0.0")
    ini = tmp_path / "quill-app-version.ini"
    fields = f"[app]\nversion={version}\nchannel=dev\n[runtime]\nslot="
    ini.write_text(fields + "3.14-dev", encoding="utf-8-sig")
    pair.check_slot(tmp_path, version)
    ini.write_text(fields + "3.14", encoding="utf-8-sig")
    with pytest.raises(AssertionError):
        pair.check_slot(tmp_path, version)


def test_only_an_unavailable_reference_reaches_the_radio_queue(quill_data_dir):
    _, created = LineupStore(quill_data_dir).update(ops.create_lineup("Offline coexistence"))
    with pytest.raises(RuntimeError, match="disposable profile"):
        pair.queue_unavailable(quill_data_dir / "other", created.lineup_id)
    path = pair.queue_unavailable(quill_data_dir, created.lineup_id)
    assert ipc.drain_open_requests(slot="cast") == []
    [row] = ipc.drain_open_requests(slot="radio")
    assert row.action == ACTION and row.path == path
    request = read_request(path)
    assert request.lineup_id == created.lineup_id
    assert request.tokens == ("station:unavailable",)
    assert not path.exists()


def test_runner_reuses_the_runtime_without_signing_or_upload():
    repo = Path(__file__).resolve().parents[3]
    workflow = (repo / ".github/workflows/radio-upgrade-check.yml").read_text(encoding="utf-8")
    assert "permissions:\n  contents: read" in workflow
    assert "runs-on: windows-latest" in workflow
    assert (
        "cast/scripts/build_release.ps1 -Python $python -DevVersion $version -SkipSharedRuntime"
        in workflow
    )
    assert "CAST_TEST_BUILD=$version" in workflow
    for forbidden in ("upload-artifact", "gh release", "-Sign", "-SkipPublishedCheck", "secrets."):
        assert forbidden not in workflow


def test_pair_uses_real_radio_timer_without_invoking_a_player(quill_data_dir, monkeypatch):
    pytest.importorskip("wx")
    from quill.apps.radio import RadioAppFrame

    upgrade.seed(quill_data_dir, "Installed")
    _, created = LineupStore(quill_data_dir).update(ops.create_lineup("Offline coexistence"))
    notices = []
    radio = SimpleNamespace(_radio_controller=Mock(), _announce=notices.append)
    first, second = Mock(), Mock()
    first.child.pid, second.child.pid = 101, 102
    monkeypatch.setattr(pair, "launch", Mock(side_effect=[first, second]))
    monkeypatch.setattr(
        pair,
        "time",
        SimpleNamespace(
            monotonic=Mock(side_effect=[0, 1, 31]),
            sleep=lambda delay: RadioAppFrame._on_ipc_timer(radio, None),
        ),
    )
    pair.run_pair(
        Path(pair.CAST), Path(pair.RADIO), Path("fake-runtime"), quill_data_dir, created.lineup_id
    )
    assert notices
    radio._radio_controller.play_station.assert_not_called()
    first.close.assert_called_once()
    second.close.assert_called_once()


def test_waits_for_the_post_uninstall_reference_update(tmp_path, monkeypatch):
    clock = SimpleNamespace(monotonic=lambda: 0, sleep=Mock())
    monkeypatch.setattr(pair, "time", clock)
    refs = Mock(side_effect=[{pair.SLOT: ["cast", "radio"]}, {pair.SLOT: ["radio"]}])
    monkeypatch.setattr(pair.runtime_refs, "all_refs", refs)
    pair.wait_for_cast_removal(tmp_path / pair.CAST, tmp_path, tmp_path / "log")
    clock.sleep.assert_called_once_with(0.5)


@pytest.mark.parametrize(
    "launcher, refs",
    [
        (True, {pair.SLOT: ["radio"]}),
        (False, {"3.14": ["radio"]}),
        (False, {pair.SLOT: ["cast", "radio"]}),
        (False, {}),
    ],
)
def test_wrong_slot_missing_radio_or_incomplete_uninstall_fails(
    tmp_path, monkeypatch, launcher, refs, capsys
):
    cast = tmp_path / pair.CAST
    if launcher:
        cast.touch()
    log = tmp_path / "log"
    log.write_text("uninstall diagnostic", encoding="utf-8")
    monkeypatch.setattr(pair.runtime_refs, "all_refs", lambda _: refs)
    monkeypatch.setattr(pair, "time", SimpleNamespace(monotonic=Mock(side_effect=[0, 60])))
    with pytest.raises(AssertionError, match="runtime references="):
        pair.wait_for_cast_removal(cast, tmp_path, log)
    assert "uninstall diagnostic" in capsys.readouterr().out


@pytest.mark.parametrize("portable", [False, True])
def test_upgrade_harness_requires_the_correct_edition(tmp_path, portable):
    setup = tmp_path / "Quill-Radio-Setup-Shared-3.0.4.exe"
    archive = tmp_path / "Quill-Radio-Portable-3.0.4.zip"
    if portable:
        (tmp_path / "data").mkdir()
    else:
        (tmp_path / "quill-edition.txt").write_text("installer-full")
    upgrade.check_edition(tmp_path, setup, archive, portable=portable)
    with pytest.raises(AssertionError):
        upgrade.check_edition(tmp_path, setup, archive, portable=not portable)


@pytest.mark.parametrize("fault", ["", "lost", "changed", "no-restart"])
def test_refused_swap_verifies_old_and_recovery_profiles(monkeypatch, tmp_path, fault):
    portable = tmp_path / "portable"
    stage = tmp_path / "stage"
    stage.mkdir()
    upgrade.seed(portable / "data", "Portable")
    (portable / upgrade.LAUNCHER).write_bytes(b"old")
    (stage / upgrade.LAUNCHER).write_bytes(b"new")
    monkeypatch.setattr(upgrade, "require_runner", lambda: None)
    close = Mock()
    monkeypatch.setattr(upgrade, "close_radio", close)
    fake = Mock()
    fake.Popen.return_value.pid = 123
    monkeypatch.setattr(upgrade, "subprocess", fake)

    def apply(arguments, **_options):
        import json

        assert arguments == ["cmd.exe", "/c", str(tmp_path / "interrupted.bat")]
        record = {"version": upgrade.OLD, "failed_version": upgrade.DEV, "install_failed": True}
        if fault == "no-restart":
            record.clear()
        (tmp_path / "interrupted.json").write_text(json.dumps(record))
        if fault == "lost":
            (tmp_path / "portable.previous/data/saved-place.txt").unlink()
        if fault == "changed":
            (portable / upgrade.LAUNCHER).write_bytes(b"new")

    fake.run.side_effect = apply
    if fault:
        with pytest.raises((AssertionError, FileNotFoundError)):
            upgrade.check_interrupted_swap(tmp_path, portable, stage)
        assert not (tmp_path / "recovered").exists()
    else:
        upgrade.check_interrupted_swap(tmp_path, portable, stage)
        upgrade.verify(tmp_path / "recovered/data", "Earlier")
        close.assert_called_once_with(portable, True)
