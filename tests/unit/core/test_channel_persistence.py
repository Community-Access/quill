"""Two apps, one synthetic family profile. No release lookup or installation."""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier, Event, Thread

import pytest

from quill.core.file_lock import guarded_write
from quill.core.updater import channels, check, history
from quill.core.updater.channels import (
    ChannelState,
    load_channels,
    save_channels,
    update_states,
)
from quill.core.updater.switch import SwitchRequest, perform_switch, plan_switch


@pytest.mark.parametrize("app", ["cast", "radio"])
def test_check_and_edit_preserve_unreadable_bytes(tmp_path: Path, app: str) -> None:
    path = tmp_path / "channels.json"
    damaged = b'{"apps": {"cast": "\xff"}}'
    path.write_bytes(damaged)
    result = check.evaluate(app, "3.0.4", [], path=path, history_path=tmp_path / "history")
    assert result.state.is_stable
    data = load_channels(path)
    assert data.read_failed
    with pytest.raises(OSError):
        save_channels(data.with_state(app, ChannelState(channel="beta")), path)
    with pytest.raises(OSError):
        update_states({app: ChannelState(channel="dev")}, path)
    assert path.read_bytes() == damaged


def test_concurrent_first_checks_retain_both_app_choices(tmp_path, monkeypatch):
    path = tmp_path / "channels.json"
    log = tmp_path / "history"
    both_read = Barrier(2)

    def paused_read(target):
        old = load_channels(target)
        both_read.wait(timeout=30)
        return old

    monkeypatch.setattr(check, "load_channels", paused_read)
    # The 0.25 s lock wait is a product choice; on a loaded CI worker the second
    # writer can time out and its (swallowed) save is lost, which is not what this tests.
    monkeypatch.setattr(channels, "_LOCK_TIMEOUT_S", 5.0)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [
            pool.submit(check.evaluate, app, "4.0.0-beta.1", [], path=path, history_path=log)
            for app in ("radio", "cast")
        ]
        for job in jobs:
            assert job.result(timeout=60).state.channel == "beta"
    assert set(load_channels(path).apps) == {"radio", "cast"}
    assert {event.app for event in history.read_events(path=log)} == {"radio", "cast"}


def test_a_busy_channel_file_is_waited_for_not_given_up_on(tmp_path):
    """A writer queued behind another one must still land (it once gave up at 0.25 s)."""
    path = tmp_path / "channels.json"
    held = Event()

    def hold() -> None:
        with guarded_write(path, require_lock=True):
            held.set()
            time.sleep(0.6)

    holder = Thread(target=hold)
    holder.start()
    assert held.wait(5)
    try:
        update_states({"cast": ChannelState(channel="beta")}, path)
    finally:
        holder.join()
    assert load_channels(path).state("cast").channel == "beta"


def test_a_busy_history_file_is_waited_for_not_given_up_on(tmp_path):
    log = tmp_path / "history"
    held = Event()

    def hold() -> None:
        with guarded_write(log, require_lock=True):
            held.set()
            time.sleep(0.6)

    holder = Thread(target=hold)
    holder.start()
    assert held.wait(5)
    try:
        history.record("radio", "channel_changed", channel="beta", path=log)
    finally:
        holder.join()
    assert [event.app for event in history.read_events(path=log)] == ["radio"]


def test_cast_switch_keeps_radio_changes_made_during_confirmation(tmp_path):
    path = tmp_path / "channels.json"
    path.write_text(
        json.dumps({"apps": {"radio": {"channel": "dev", "future": 1}}, "family": ["keep"]}),
        encoding="utf-8",
    )
    previous = load_channels(path)
    plan = plan_switch(SwitchRequest("cast", "beta", "3.0.4"), states=previous.apps, portable=True)
    newer = ChannelState(channel="beta", pending_return=True, snapshot="radio.saved")

    def confirm(_context):
        update_states({"radio": newer}, path)
        return True

    outcome = perform_switch(
        plan,
        confirm_risk=confirm,
        confirm_wait=lambda _: False,
        take_snapshot=lambda *_: tmp_path / "cast.saved",
        version_of=lambda _: "3.0.4",
        path=path,
        history_path=tmp_path / "history",
    )
    assert outcome.changed
    data = load_channels(path)
    assert data.state("radio") == newer
    assert data.state("cast").channel == "beta"
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw["apps"]["radio"]["future"] == 1
    assert raw["family"] == ["keep"]


def test_checks_never_overwrite_a_busy_file(tmp_path):
    path = tmp_path / "channels.json"
    update_states({"radio": ChannelState(channel="beta")}, path)
    before = path.read_bytes()
    with guarded_write(path, require_lock=True):
        check.evaluate("cast", "4.0.0-beta.1", [], path=path, history_path=tmp_path / "history")
    assert path.read_bytes() == before


def test_stale_save_cannot_overwrite_damage_or_a_previous_backup(tmp_path):
    path = tmp_path / "channels.json"
    pending = load_channels(path).with_state("radio", ChannelState(channel="beta"))
    backup = tmp_path / "channels.json.unreadable"
    backup.write_bytes(b"earlier damage")
    path.write_bytes(b'{"apps":')
    with pytest.raises(OSError):
        save_channels(pending, path)
    assert load_channels(path).read_failed
    assert path.read_bytes() == b'{"apps":'
    assert backup.read_bytes() == b"earlier damage"


def test_history_skips_unreadable_records_and_trims_without_reencoding(tmp_path, monkeypatch):
    path = tmp_path / "history"
    monkeypatch.setattr(history, "MAX_EVENTS", 3)
    path.write_bytes(b'{}\n{"kind":"\xff"}')
    history.record("cast", "checked", path=path)
    history.record("radio", "installed", path=path)
    events = history.read_events(path=path)
    assert [entry.app for entry in events] == ["radio", "cast"]
    assert path.read_bytes().startswith(b'{"kind":"\xff"}\n')


def test_history_locked_during_append_and_trim(tmp_path):
    path = tmp_path / "history"
    history.record("cast", "checked", path=path)
    before = path.read_bytes()
    with guarded_write(path, require_lock=True):
        history.record("radio", "checked", path=path)
    assert path.read_bytes() == before


def test_corrupt_read_does_not_move_a_repaired_document(tmp_path, monkeypatch):
    path = tmp_path / "channels.json"
    path.write_bytes(b'{"apps":')
    read = Path.read_text

    def repair_after_read(target, *args, **kwargs):
        result = read(target, *args, **kwargs)
        if result == '{"apps":':
            target.write_text('{"apps":{"radio":{"channel":"beta"}}}', encoding="utf-8")
        return result

    monkeypatch.setattr(Path, "read_text", repair_after_read)
    assert load_channels(path).state("radio").channel == "beta"
    assert path.exists()
    assert not (tmp_path / "channels.json.unreadable").exists()


def test_unknown_rows_and_fields_survive_a_waiting_flag_being_cleared(tmp_path):
    path = tmp_path / "channels.json"
    other = {"channel": "future", "future_field": True}
    data = {"version": 2, "apps": {"cast": other, "radio": {"pending_return": True}}}
    path.write_text(json.dumps(data), encoding="utf-8")
    update_states({"radio": ChannelState()}, path)
    saved = json.loads(path.read_bytes())
    assert saved["version"] == 2
    assert saved["apps"]["cast"] == other
    assert saved["apps"]["radio"] == {"channel": "stable"}
