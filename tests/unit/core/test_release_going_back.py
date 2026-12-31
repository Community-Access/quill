"""Release channels, Phase 4: safe downgrades, saved copies and undoing updates.

"Back to Stable only if safe" as a table (the ledger against what Stable can
read, losses declared by the writer, withdrawn builds, the security floor);
restoring the copy saved when an app joined Beta (a copy of now first, shared
files a sibling on Beta wrote left alone, the ledger lowered); and the update
helper's books -- the start marker, the kept installer, the undo notice, the
3-starts-or-7-days ageing -- plus the batch lines for the portable swap and the
health check. No installer runs and nothing is downloaded.
"""

from __future__ import annotations

import json
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from quill.core.data_format_ledger import Ledger, LedgerEntry, read_ledger, record
from quill.core.data_formats import formats_for
from quill.core.self_update import build_apply_update_script
from quill.core.updater import apply, history
from quill.core.updater.apply_script import health_lines, swap_lines
from quill.core.updater.channels import ChannelState
from quill.core.updater.feed import FeedAsset, FeedRelease, ReleaseFeed
from quill.core.updater.going_back import (
    UnsafeDowngradeError,
    assess_return,
    authorize_downgrade,
    downgrade_verdict,
    shared_formats_kept,
)
from quill.core.updater.snapshots import restore_snapshot, take_snapshot
from quill.core.updater.wording import return_text

NOW = datetime(2026, 10, 20, 12, 0, tzinfo=UTC)


def _release(version: str, reads: dict[str, int], **kw) -> FeedRelease:
    asset = FeedAsset(
        "installer",
        f"Quill-Radio-Setup-Shared-{version}.exe",
        f"https://github.com/Community-Access/quill/releases/download/quill-radio-v{version}/x.exe",
        10,
        "a" * 64,
    )
    return FeedRelease(
        version=version,
        tag=f"quill-radio-v{version}",
        channels=kw.pop("channels", ("stable", "beta")),
        assets=(asset,),
        reads_formats=reads,
        data_formats=dict(reads),
        **kw,
    )


def _ledger(**highs: int) -> Ledger:
    return Ledger({k.replace("_", ".", 1): LedgerEntry(v) for k, v in highs.items()})


# -- the verdict -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("reads", "ledger", "lossy", "kind", "named"),
    [
        ({"radio.favorites": 1}, {"radio_favorites": 1}, {}, "safe", ()),
        ({"radio.favorites": 1}, {"radio_favorites": 2}, {}, "unsafe", ("radio.favorites",)),
        ({}, {"radio_favorites": 1}, {}, "unsafe", ("radio.favorites",)),
        (
            {"radio.favorites": 1},
            {"radio_favorites": 2},
            {"radio.favorites": 1},
            "safe_with_losses",
            ("radio.favorites",),
        ),
        ({"radio.favorites": 1}, {"quill_settings": 9, "radio_favorites": 1}, {}, "safe", ()),
    ],
)
def test_downgrade_verdict_table(reads, ledger, lossy, kind, named) -> None:
    verdict = downgrade_verdict(
        _release("3.2.0", reads), [_ledger(**ledger)], app_key="radio", lossy_ok=lossy
    )
    assert verdict.kind == kind
    assert (verdict.blockers or verdict.losses) == named


def test_a_withdrawn_or_insecure_target_is_never_safe() -> None:
    reads = {"radio.favorites": 1}
    assert downgrade_verdict(_release("3.2.0", reads, revoked=True), [], app_key="radio").kind == (
        "unsafe"
    )
    floor = downgrade_verdict(_release("3.1.0", reads), [], app_key="radio", security_floor="3.2.0")
    assert floor.kind == "unsafe" and "security" in floor.reason


def _feed(stable_reads: dict[str, int]) -> ReleaseFeed:
    return ReleaseFeed(
        app="radio",
        app_name="Quill Radio",
        sequence=4,
        generated_at="",
        expires_at=(NOW + timedelta(days=60)).isoformat(),
        releases=(
            _release("3.2.0", stable_reads),
            _release("3.4.0-beta.1", {"radio.favorites": 2}, channels=("beta",)),
        ),
    )


def test_assess_and_authorize(tmp_path: Path) -> None:
    copy = tmp_path / "radio-3.2.0-joined-beta.qrbackup"
    copy.write_bytes(b"x")
    state = ChannelState(channel="beta", snapshot=str(copy), joined_at="2026-10-03T10:00:00Z")
    unsafe = assess_return(
        "radio",
        "3.4.0-beta.1",
        _feed({"radio.favorites": 1}),
        state,
        [_ledger(radio_favorites=2)],
        {},
    )
    assert unsafe.is_downgrade and unsafe.verdict.kind == "unsafe"
    assert unsafe.snapshot == copy and unsafe.snapshot_date == "3 October"
    with pytest.raises(UnsafeDowngradeError, match="favorites"):
        authorize_downgrade(unsafe)
    assert authorize_downgrade(unsafe, restored=True).version == "3.2.0"
    text = return_text(unsafe, "Quill Radio", "beta")
    assert "Use the copy from 3 October" in text and "Wait for Stable" in text
    safe = assess_return(
        "radio",
        "3.4.0-beta.1",
        _feed({"radio.favorites": 2}),
        state,
        [_ledger(radio_favorites=2)],
        {},
    )
    assert authorize_downgrade(safe).version == "3.2.0"
    assert "safe to go back now" in return_text(safe, "Quill Radio", "beta")


def test_no_copy_means_waiting_is_the_only_choice() -> None:
    state = ChannelState(channel="beta")
    unsafe = assess_return(
        "radio",
        "3.4.0-beta.1",
        _feed({"radio.favorites": 1}),
        state,
        [_ledger(radio_favorites=2)],
        {},
    )
    assert "only safe choice is to wait" in return_text(unsafe, "Quill Radio", "beta")


def test_shared_files_stay_while_a_sibling_is_on_beta() -> None:
    channels = {"radio": ChannelState(channel="beta")}
    assert set(shared_formats_kept("cast", channels)) == {
        "cast.library",
        "shared.media_bookmarks",
        "shared.listens",
    }
    assert shared_formats_kept("cast", {}) == ()


def test_guarded_public_collection_data_blocks_older_cast_and_radio() -> None:
    guarded = _ledger(cast_library=4, radio_favorites=3)
    old_cast = _release("3.2.0", {"cast.library": 3})
    old_radio = _release("4.0.1", {"radio.favorites": 2})
    cast = downgrade_verdict(old_cast, [guarded], app_key="cast")
    radio = downgrade_verdict(old_radio, [guarded], app_key="radio")
    assert cast.kind == "unsafe" and cast.blockers == ("cast.library",)
    assert radio.kind == "unsafe" and set(radio.blockers) == {"cast.library", "radio.favorites"}
    # Radio snapshots intentionally do not replace the podcast library.
    assessed = assess_return(
        "radio",
        "4.1.0-beta.1",
        _feed({"radio.favorites": 2}),
        ChannelState(channel="beta"),
        [guarded],
        {},
    )
    assert "saved copy cannot replace" in assessed.verdict.reason


# -- restoring the saved copy --------------------------------------------------------


def test_restore_puts_the_copy_back_and_lowers_the_ledger(tmp_path: Path) -> None:
    data = tmp_path / "data"
    data.mkdir()
    (data / "podcasts_library.json").write_text('{"old": true}', encoding="utf-8")
    (data / "media_bookmarks.json").write_text('{"bookmarks": "old"}', encoding="utf-8")
    record(data, formats_for("cast"), "cast 2.0.0")
    copy = take_snapshot("cast", "2.0.0", "joined-beta", data=data, now=NOW)
    assert copy.with_name(copy.name + ".ledger.json").is_file()
    # Beta moves on: newer files, a newer format in the ledger.
    (data / "podcasts_library.json").write_text('{"new": true}', encoding="utf-8")
    (data / "media_bookmarks.json").write_text('{"bookmarks": "new"}', encoding="utf-8")
    # Derived from the table, not written in: the library format moves on.
    shipped = next(f.current for f in formats_for("cast") if f.id == "cast.library")
    raised = tuple(
        type(f)(**{**f.__dict__, "current": shipped + 1})
        for f in formats_for("cast")
        if f.id == "cast.library"
    )
    record(data, raised, "cast 2.1.0-beta.1")
    assert read_ledger(data).high("cast.library") == shipped + 1
    outcome = restore_snapshot(
        "cast",
        copy,
        version_now="2.1.0-beta.1",
        keep_shared=("shared.media_bookmarks",),
        data=data,
        now=NOW + timedelta(seconds=5),
    )
    assert json.loads((data / "podcasts_library.json").read_text("utf-8")) == {"old": True}
    assert json.loads((data / "media_bookmarks.json").read_text("utf-8")) == {"bookmarks": "new"}
    assert "media_bookmarks.json" in outcome.kept
    assert outcome.before.is_file() and "before-restore" in outcome.before.name
    assert read_ledger(data).high("cast.library") == shipped


def test_quill_restores_only_its_own_files_from_the_shared_folder(tmp_path: Path) -> None:
    data = tmp_path / "data"
    data.mkdir()
    copy = tmp_path / "quill-1.1.0-joined-beta.zip"
    with zipfile.ZipFile(copy, "w") as archive:
        archive.writestr("settings.json", '{"v": "old"}')
        archive.writestr("radio_favorites.json", '{"radio": "old"}')
    (data / "radio_favorites.json").write_text('{"radio": "mine"}', encoding="utf-8")
    restore_snapshot("quill", copy, version_now="1.1.0-beta.2", data=data, now=NOW)
    assert (data / "settings.json").read_text("utf-8") == '{"v": "old"}'
    assert (data / "radio_favorites.json").read_text("utf-8") == '{"radio": "mine"}'


def test_the_joined_copy_outlives_ordinary_pruning(tmp_path: Path) -> None:
    data = tmp_path / "data"
    data.mkdir()
    (data / "settings.json").write_text("{}", encoding="utf-8")
    joined = take_snapshot("quilllite", "1.2.0", "joined-beta", data=data, now=NOW)
    for minute in range(1, 6):
        take_snapshot(
            "quilllite", "1.3.0", "before-update", data=data, now=NOW + timedelta(minutes=minute)
        )
    assert joined.is_file()
    others = [
        p
        for p in joined.parent.glob("quilllite-*")
        if "before-update" in p.name and not p.name.endswith(".json")
    ]
    assert len(others) == 3


# -- the helper's books ------------------------------------------------------------


def test_a_good_update_keeps_the_new_installer_and_ages_out_the_old(tmp_path: Path) -> None:
    updates = tmp_path / "updates"
    log = tmp_path / "history.jsonl"
    old_setup = updates / "rollback" / "Setup-3.2.0.exe"
    old_setup.parent.mkdir(parents=True)
    old_setup.write_bytes(b"old")
    (updates / "rollback" / "rollback-state.json").write_text(
        json.dumps({"installed": {"version": "3.2.0", "setup": str(old_setup)}}), "utf-8"
    )
    assert apply.rollback_setup_for(updates, "3.2.0") == old_setup
    new_setup = updates / "Setup-3.3.0.exe"
    new_setup.write_bytes(b"new")
    apply.record_pending(
        updates, app_key="radio", from_version="3.2.0", to_version="3.3.0", setup=new_setup
    )
    report = apply.confirm_started(
        updates, app_key="radio", app_name="Quill Radio", version="3.3.0", now=NOW, history_path=log
    )
    assert report.installed == "3.3.0" and report.notice == "Updated to 3.3.0."
    assert apply.started_marker(updates, "3.3.0").is_file()
    assert apply.rollback_setup_for(updates, "3.3.0") == updates / "rollback" / "Setup-3.3.0.exe"
    assert old_setup.is_file()
    for day in (1, 2):
        apply.confirm_started(
            updates,
            app_key="radio",
            app_name="Quill Radio",
            version="3.3.0",
            now=NOW + timedelta(days=day),
            history_path=log,
        )
    assert not old_setup.exists()
    assert [e.kind for e in history.read_events(path=log)] == ["installed"]


def test_a_failed_update_is_reported_once_and_recorded(tmp_path: Path) -> None:
    updates = tmp_path / "updates"
    log = tmp_path / "history.jsonl"
    apply.record_pending(
        updates, app_key="radio", from_version="3.2.0", to_version="3.3.0", setup=None
    )
    apply.result_path(updates).write_text(
        '{"version": "3.2.0", "rolled_back": true, "failed_version": "3.3.0"}', "utf-8"
    )
    report = apply.confirm_started(
        updates, app_key="radio", app_name="Quill Radio", version="3.2.0", now=NOW, history_path=log
    )
    assert report.rolled_back_from == "3.3.0"
    assert report.notice.startswith(
        "The update to 3.3.0 didn't start, so Quill Radio went back to 3.2.0."
    )
    assert history.read_events(path=log)[0].kind == "rolled_back"
    again = apply.confirm_started(
        updates, app_key="radio", app_name="Quill Radio", version="3.2.0", now=NOW, history_path=log
    )
    assert again.notice == ""


def test_an_install_that_did_not_finish_is_reported_once_and_recorded(tmp_path: Path) -> None:
    """The installer exited with an error: nothing changed, the old version was
    started again at once, and it says so -- not "went back", which it never left."""
    updates = tmp_path / "updates"
    log = tmp_path / "history.jsonl"
    apply.record_pending(
        updates, app_key="radio", from_version="3.2.0", to_version="3.3.0", setup=None
    )
    apply.result_path(updates).write_text(
        '{"version": "3.2.0", "install_failed": true, "failed_version": "3.3.0"}', "utf-8"
    )
    report = apply.confirm_started(
        updates, app_key="radio", app_name="Quill Radio", version="3.2.0", now=NOW, history_path=log
    )
    assert report.install_failed == "3.3.0"
    assert report.rolled_back_from == ""
    assert report.notice.startswith(
        "The update to 3.3.0 could not be installed, so Quill Radio is still 3.2.0."
    )
    assert history.read_events(path=log)[0].kind == "failed"
    assert not apply.result_path(updates).exists()
    assert not apply.pending_path(updates).exists()
    again = apply.confirm_started(
        updates, app_key="radio", app_name="Quill Radio", version="3.2.0", now=NOW, history_path=log
    )
    assert again.notice == ""


def test_the_version_being_replaced_comes_from_the_marker_on_a_first_update(
    tmp_path: Path,
) -> None:
    """Before any update has gone through, the books know no version; without
    one the undo happened but the app never recognised it as its own."""
    (tmp_path / "quill-app-version.ini").write_text(
        "[app]\nversion=3.2.0\nversion_build=3.2.0+4\n", encoding="utf-8"
    )
    assert apply.running_version(tmp_path, "radio") == "3.2.0+4"
    assert apply.running_version(tmp_path / "nothing", "radio") == ""
    assert apply.running_version(tmp_path / "nothing", "quill")  # QUILL's own build


def test_spellings_of_one_version_agree() -> None:
    assert apply.started_marker(Path("u"), "1.1.0 Beta 1") == apply.started_marker(
        Path("u"), "1.1.0-beta.1"
    )


# -- the batch lines -----------------------------------------------------------------


def test_portable_swap_keeps_previous_and_falls_back_to_copying(tmp_path: Path) -> None:
    lines = swap_lines(
        source_dir=tmp_path / "staging" / "QuillRadio",
        install_dir=tmp_path / "QuillRadio",
        data_dirname="data",
        mir_fallback="robocopy MIR",
    )
    text = "\n".join(lines)
    assert f'move "{tmp_path / "QuillRadio"}" "{tmp_path / "QuillRadio"}.previous"' in text
    assert "robocopy MIR" in text and ":swapfailed" in text


def test_health_check_undoes_an_installed_update_with_the_kept_installer(tmp_path: Path) -> None:
    script = build_apply_update_script(
        pid=7,
        mode="installer",
        install_dir=tmp_path,
        exe_path=tmp_path / "QuillRadio.exe",
        log_path=tmp_path / "apply.log",
        setup_exe=tmp_path / "Setup-3.3.0.exe",
        channel="beta",
        health_marker=tmp_path / "started-3.3.0.ok",
        result_file=tmp_path / "apply-result.json",
        from_version="3.2.0",
        to_version="3.3.0",
        rollback_setup=tmp_path / "rollback" / "Setup-3.2.0.exe",
    )
    assert "started-3.3.0.ok" in script
    assert "if %HEALTH% LSS 120 goto :healthloop" in script
    assert "Setup-3.2.0.exe" in script and '"rolled_back": true' in script


def test_an_installed_copy_with_nothing_kept_cannot_undo() -> None:
    lines = health_lines(
        marker=Path("m.ok"),
        result_file=Path("r.json"),
        from_version="3.2.0",
        to_version="3.3.0",
        relaunch='start "" x',
        portable=False,
        install_dir=Path("app"),
    )
    assert "Start-Process" not in "\n".join(lines)
    assert "could not go back" in "\n".join(lines)


def test_an_apostrophe_in_the_installer_path_is_escaped_for_powershell() -> None:
    """PowerShell ends a single-quoted string at the next quote unless it is
    doubled, so O'Brien's profile folder used to break both installer lines."""
    from quill.core.updater.apply_script import ps_single_quoted

    assert ps_single_quoted("C:/Users/O'Brien/Setup.exe") == "'C:/Users/O''Brien/Setup.exe'"
    folder = Path("C:/Users/O'Brien/AppData/Local/Quill")
    lines = health_lines(
        marker=Path("m.ok"),
        result_file=Path("r.json"),
        from_version="3.2.0",
        to_version="3.3.0",
        relaunch='start "" x',
        portable=False,
        install_dir=Path("app"),
        rollback_setup=folder / "rollback" / "Setup-3.2.0.exe",
    )
    undo = next(line for line in lines if "Start-Process" in line)
    assert f"-FilePath '{str(folder).replace(chr(39), chr(39) * 2)}" in undo
    assert "O'Brien" not in undo.replace("O''Brien", "")
    script = build_apply_update_script(
        pid=7,
        mode="installer",
        install_dir=folder,
        exe_path=folder / "QuillRadio.exe",
        log_path=folder / "apply.log",
        setup_exe=folder / "Setup-3.3.0.exe",
    )
    forward = next(line for line in script.splitlines() if "Start-Process" in line)
    assert "O'Brien" not in forward.replace("O''Brien", "")
    assert "O''Brien" in forward


@pytest.mark.parametrize("existing", [True, False])
def test_cast_restore_never_writes_a_shared_file_being_kept(tmp_path, monkeypatch, existing):
    from quill.core.podcasts import backup

    shared = tmp_path / "media_bookmarks.json"
    own = tmp_path / "podcasts_library.json"
    shared.write_bytes(b'{"version": 1}')
    own.write_bytes(b'{"shows":[]}')
    copy = take_snapshot("cast", "2.0.0", "joined-beta", data=tmp_path, now=NOW)
    if existing:
        shared.write_bytes(b'{"version": 2}')
    else:
        shared.unlink()
    write = backup.write_bytes_atomic
    seen = []

    def tracked(path, payload):
        seen.append(path)
        write(path, payload)

    monkeypatch.setattr(backup, "write_bytes_atomic", tracked)
    result = restore_snapshot(
        "cast",
        copy,
        version_now="2.1.0-beta.1",
        data=tmp_path,
        keep_shared=("shared.media_bookmarks",),
        now=NOW + timedelta(seconds=2),
    )
    assert seen == [own]
    assert result.restored == (own.name,)
    assert shared.exists() == existing
    if existing:
        assert shared.read_bytes() == b'{"version": 2}'


def test_sibling_save_during_cast_rollback_survives(tmp_path, monkeypatch):
    from quill.core.podcasts import backup

    shared = tmp_path / "media_bookmarks.json"
    shared.write_bytes(b"[]")
    (tmp_path / "podcasts_library.json").write_bytes(b'{"shows":[]}')
    copy = take_snapshot("cast", "2.0.0", "joined-beta", data=tmp_path, now=NOW)
    original = backup.restore_backup

    def sibling(*args, **kwargs):
        result = original(*args, **kwargs)
        shared.write_bytes(b'["new bookmark"]')
        return result

    monkeypatch.setattr(backup, "restore_backup", sibling)
    restore_snapshot(
        "cast",
        copy,
        version_now="2.1.0-beta.1",
        data=tmp_path,
        keep_shared=("shared.media_bookmarks",),
        now=NOW + timedelta(seconds=2),
    )
    assert shared.read_bytes() == b'["new bookmark"]'


def test_radio_rollback_from_an_older_full_copy_preserves_cast(tmp_path):
    from quill.core.radio.backup import create_backup

    library = tmp_path / "podcasts_library.json"
    favorites = tmp_path / "radio_favorites.json"
    library.write_bytes(b'{"shows":[]}')
    favorites.write_bytes(b'["old favorite"]')
    copy = create_backup(tmp_path, tmp_path / "earlier.qrbackup", include_recordings=False)
    library.write_bytes(b'{"shows":["new show"]}')
    favorites.write_bytes(b'["new favorite"]')
    result = restore_snapshot("radio", copy, version_now="3.1.0-beta.1", data=tmp_path, now=NOW)
    assert favorites.read_bytes() == b'["old favorite"]'
    assert library.read_bytes() == b'{"shows":["new show"]}'
    assert library.name not in result.restored


def test_rollback_does_not_lower_the_format_of_files_it_did_not_restore(tmp_path):
    from dataclasses import replace

    (tmp_path / "radio_favorites.json").write_bytes(b"[]")
    record(tmp_path, formats_for("radio"), "radio old")
    copy = take_snapshot("radio", "3.0.4", "joined-beta", data=tmp_path, now=NOW)
    shared = next(fmt for fmt in formats_for("radio") if fmt.id == "shared.listens")
    record(tmp_path, [replace(shared, current=shared.current + 1)], "cast newer")
    restore_snapshot("radio", copy, version_now="3.1.0-beta.1", data=tmp_path, now=NOW)
    assert read_ledger(tmp_path).high(shared.id) == shared.current + 1


def test_return_explains_a_target_restriction_without_offering_restore(tmp_path):
    from dataclasses import replace

    saved = tmp_path / "old.qrbackup"
    saved.write_bytes(b"copy")
    assessment = assess_return(
        "radio",
        "3.4.0-beta.1",
        replace(_feed({"radio.favorites": 1}), security_floor="3.3.0"),
        ChannelState(channel="beta", snapshot=str(saved)),
        [],
        {},
    )
    assert assessment.verdict and assessment.verdict.reason
    text = return_text(assessment, "QUILL Radio", "beta")
    assert "Wait for Stable" in text and "Use the copy" not in text
    with pytest.raises(UnsafeDowngradeError):
        authorize_downgrade(assessment, restored=True)


def test_radio_cannot_fix_newer_shared_bookmarks_by_restoring_its_own_settings(tmp_path):
    copy = tmp_path / "old.qrbackup"
    copy.write_bytes(b"settings")
    result = assess_return(
        "radio",
        "3.4.0-beta.1",
        _feed({"radio.favorites": 1, "shared.media_bookmarks": 1}),
        ChannelState(channel="beta", snapshot=str(copy)),
        [_ledger(shared_media_bookmarks=2)],
        {},
    )
    assert "Use the copy" not in return_text(result, "Radio", "beta")
    with pytest.raises(UnsafeDowngradeError, match="bookmarks"):
        authorize_downgrade(result, restored=True)


@pytest.mark.parametrize(
    "case", ["incomplete", "sibling_changed", "compatible", "write_error", "unreadable"]
)
def test_stable_flow_checks_the_restored_data_before_handling_the_installer(
    tmp_path, monkeypatch, case
):
    from types import SimpleNamespace
    from unittest.mock import Mock

    from quill.core import data_format_ledger
    from quill.core.updater import feed_fetch, snapshots
    from quill.core.updater.channels import ChannelsFile
    from quill.core.updater.switch import SwitchRequest, plan_switch
    from quill.ui.updates import going_back_flow as flow
    from quill.ui.updates import return_to_stable_dialog as dialog

    favorites = tmp_path / "radio_favorites.json"
    favorites.write_bytes(b'["earlier"]')
    saved = take_snapshot("radio", "3.2.0", "joined-beta", data=tmp_path, now=NOW)
    favorites.write_bytes(b'["newer"]')
    state = ChannelState(channel="beta", snapshot=str(saved))
    channels = ChannelsFile({"radio": state})
    plan = plan_switch(SwitchRequest("radio", "stable", "3.4.0-beta.1"), states=channels.apps)
    if case == "sibling_changed":
        changed = channels.with_state("cast", ChannelState(channel="beta"))
        monkeypatch.setattr(flow, "load_channels", Mock(side_effect=[channels, changed]))
    else:
        monkeypatch.setattr(flow, "load_channels", lambda: channels)
    write = Mock()
    install = Mock()
    told = Mock()
    monkeypatch.setattr(flow, "save_channels", write)
    monkeypatch.setattr(flow, "_tell", told)
    monkeypatch.setattr(flow, "_portable", lambda _app: False)
    monkeypatch.setattr(flow.history, "record", Mock())
    monkeypatch.setattr(feed_fetch, "cached_feed", lambda _key: _feed({"radio.favorites": 1}))
    monkeypatch.setattr(
        feed_fetch, "offers_from_feed", lambda *a, **k: [SimpleNamespace(version="3.2.0")]
    )
    monkeypatch.setattr(data_format_ledger, "ledger_folder", lambda _key: tmp_path)
    if case == "unreadable":
        (tmp_path / data_format_ledger.LEDGER_NAME).write_bytes(b"unavailable")
    elif case == "compatible":
        data_format_ledger.lower(tmp_path, {"radio.favorites": 2}, "old beta")
        saved.with_name(saved.name + ".ledger.json").unlink(missing_ok=True)
    else:
        monkeypatch.setattr(
            data_format_ledger, "read_ledger", lambda _folder: _ledger(radio_favorites=2)
        )
    if case == "write_error":
        from quill.core.radio import backup

        monkeypatch.setattr(backup, "write_bytes_atomic", Mock(side_effect=PermissionError()))
    monkeypatch.setattr(snapshots, "data_folder", lambda _key: tmp_path)
    box = Mock()
    box.answer.return_value = "restore"
    monkeypatch.setattr(dialog, "ReturnToStableDialog", Mock(return_value=box))
    result = flow.go_back(
        None, plan, show_modal=Mock(), announce=Mock(), install_release=install, wait=Mock()
    )
    assert result is not None
    if case == "compatible":
        assert result.changed
        write.assert_called_once()
        install.assert_called_once()
        assert read_ledger(tmp_path).high("radio.favorites") == 1
    else:
        assert result.cancelled
        write.assert_not_called()
        install.assert_not_called()
        if case == "unreadable":
            assert "history" in told.call_args.args[1]
        if case in ("sibling_changed", "unreadable"):
            assert favorites.read_bytes() == b'["newer"]'
            assert not list((tmp_path / "channel-snapshots").glob("*before-restore*"))
            return
        assert "before-restore" in told.call_args.args[1]
    expected = b'["newer"]' if case == "write_error" else b'["earlier"]'
    assert favorites.read_bytes() == expected
    before = next((tmp_path / "channel-snapshots").glob("*before-restore*.qrbackup"))
    with zipfile.ZipFile(before) as archive:
        assert archive.read("data/radio_favorites.json") == b'["newer"]'


@pytest.mark.parametrize("app", ["cast", "radio"])
def test_same_second_retry_keeps_previous_recovery_copy(tmp_path, monkeypatch, app):
    from quill.core.updater import snapshots

    def save():
        return take_snapshot(app, "3.0.4", "joined-beta", data=tmp_path, now=NOW)

    first = save()
    original = first.read_bytes()
    second = save()
    assert first != second

    def failed(source, dest, version):
        dest.write_bytes(b"partial")
        raise OSError("could not finish saving")

    monkeypatch.setitem(snapshots._ADAPTERS, app, failed)
    with pytest.raises(snapshots.SnapshotError, match="could not finish saving"):
        save()
    assert first.read_bytes() == original
    assert zipfile.is_zipfile(second)
    assert set(first.parent.glob(f"*{first.suffix}")) == {first, second}


@pytest.mark.parametrize(
    "data",
    [
        b"\xff",
        b'{"formats":',
        b"[]",
        b'{"formats":[]}',
        b'{"version":2,"formats":{}}',
        b'{"formats":{"radio.favorites":{"high":1},"other":{"high":null}}}',
    ],
)
def test_launch_and_return_preserve_unreadable_history(
    data: bytes,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.core import data_format_ledger as registry
    from quill.core.storage import StoreUnreadableError
    from quill.core.updater.snapshots import SnapshotError

    monkeypatch.setattr(registry, "ledger_folder", lambda _: tmp_path)
    path = tmp_path / registry.LEDGER_NAME
    path.write_bytes(data)
    registry.record_running_build("radio", "3.4.0-beta.1")
    assert path.read_bytes() == data
    with pytest.raises(StoreUnreadableError):
        registry.lower(tmp_path, {"radio.favorites": 1}, "restore")
    with pytest.raises(SnapshotError, match="history"):
        take_snapshot("radio", "3.4.0-beta.1", "before-update", data=tmp_path)
    assert path.read_bytes() == data
    assessment = assess_return(
        "radio",
        "3.4.0-beta.1",
        _feed({"radio.favorites": 1}),
        ChannelState(channel="beta"),
        [read_ledger(tmp_path)],
        {},
    )
    with pytest.raises(UnsafeDowngradeError, match="history"):
        authorize_downgrade(assessment, restored=True)


def test_simultaneous_radio_and_cast_launch_keep_both_versions(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from concurrent.futures import ThreadPoolExecutor

    from quill.core import data_format_ledger as registry

    monkeypatch.setattr(registry, "ledger_folder", lambda _: tmp_path)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda app: registry.record_running_build(app, "1.0"), ("radio", "cast")))
    result = read_ledger(tmp_path)
    for app in ("radio", "cast"):
        assert any(entry.by == app + " 1.0" for entry in result.formats.values())


def test_busy_history_is_distinct_from_first_launch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.core import data_format_ledger as registry

    monkeypatch.setattr(registry, "ledger_folder", lambda _: tmp_path)
    path = tmp_path / registry.LEDGER_NAME
    target = _release("3.2.0", {"radio.favorites": 1})
    assert downgrade_verdict(target, [read_ledger(tmp_path)]).safe
    original = b'{"formats":{"radio.favorites":{"high":2}}}'
    path.write_bytes(original)
    read = Path.read_text

    def busy(p: Path, *args, **kwargs):
        if p == path:
            raise PermissionError("busy")
        return read(p, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_text", busy)
        registry.record_running_build("cast", "2.0")
        assert not downgrade_verdict(target, [read_ledger(tmp_path)]).safe
    assert path.read_bytes() == original
    assert read_ledger(tmp_path).high("radio.favorites") == 2


@pytest.mark.parametrize(
    "data", [b'{"formats":', b'{"version":1,"formats":{"radio.favorites":null}}']
)
def test_present_but_unreadable_snapshot_history_never_uses_legacy_fallback(
    tmp_path: Path,
    data: bytes,
) -> None:
    from quill.core.updater.snapshots import SnapshotError

    favorites = tmp_path / "radio_favorites.json"
    favorites.write_bytes(b'{"original":true}')
    saved = take_snapshot("radio", "3.2.0", "joined-beta", data=tmp_path)
    favorites.write_bytes(b'{"newer":true}')
    saved.with_name(saved.name + ".ledger.json").write_bytes(data)
    with pytest.raises(SnapshotError, match="history"):
        restore_snapshot(
            "radio",
            saved,
            version_now="3.4.0-beta.1",
            data=tmp_path,
            fallback_formats={"radio.favorites": 1},
        )
    assert favorites.read_bytes() == b'{"newer":true}'


def test_failed_history_save_keeps_the_previous_recovery_point(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.core.updater import snapshots

    saved = take_snapshot("radio", "3.2.0", "joined-beta", data=tmp_path, now=NOW)
    files = {p: p.read_bytes() for p in saved.parent.iterdir()}

    def busy(*args):
        raise OSError("busy")

    monkeypatch.setattr(snapshots, "_write_ledger_sidecar", busy)
    with pytest.raises(snapshots.SnapshotError, match="busy"):
        take_snapshot("radio", "3.2.0", "joined-beta", data=tmp_path, now=NOW)
    assert {p: p.read_bytes() for p in saved.parent.iterdir()} == files
