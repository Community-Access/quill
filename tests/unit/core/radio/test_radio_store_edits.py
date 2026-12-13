"""Edits from Radio's browser and delayed callbacks share the same profile."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest

from quill.core.file_lock import guarded_write
from quill.core.radio.my_servers import ServerStore
from quill.core.radio.youtube_channel_alerts import AlertStore
from quill.core.radio.youtube_saved import VIDEO, SavedStore, YouTubeStoreWriteError

LINK = "https://www.youtube.com/watch?v=iG9CE55wbtY"
CHANNEL = "https://www.youtube.com/@example"


def test_delayed_title_cannot_replace_a_removal(tmp_path):
    browser, worker = SavedStore(tmp_path), SavedStore(tmp_path)
    old = browser.add(VIDEO, LINK)
    assert old
    updated = replace(old, name="Title")
    with (
        ThreadPoolExecutor(max_workers=1) as pool,
        guarded_write(browser._path(), require_lock=True),
    ):
        pending = pool.submit(worker.describe, updated, expected=old)
        with pytest.raises(YouTubeStoreWriteError):
            pending.result(timeout=5)
    assert browser.all() == [old]
    browser.remove(old.url)
    assert worker.describe(updated, expected=old) is None
    assert browser.all() == []


def test_alert_check_cannot_replace_the_listeners_bell_change(tmp_path):
    browser, worker = AlertStore(tmp_path), AlertStore(tmp_path)
    assert browser.set_notifying(CHANNEL, True)
    with (
        ThreadPoolExecutor(max_workers=1) as pool,
        guarded_write(browser._path(), require_lock=True),
    ):
        pool.submit(worker.remember, CHANNEL, ["older"]).result(timeout=5)
        pool.submit(worker.stamp, 30).result(timeout=5)
        assert not browser.set_notifying(CHANNEL, False)
    assert browser.is_notifying(CHANNEL)
    assert browser.seen(CHANNEL) is None and browser.last_check() == 0
    assert browser.set_notifying(CHANNEL, False)
    worker.remember(CHANNEL, ["older"])
    worker.stamp(31)
    assert not browser.is_notifying(CHANNEL)
    browser.forget(CHANNEL)
    worker.remember(CHANNEL, ["late"])
    assert browser.seen(CHANNEL) is None
    assert browser.last_check() == 31


@pytest.mark.parametrize("broken", [b"{", b"null", b"42"])
def test_unreadable_profiles_survive_edits(tmp_path, broken):
    links, alerts = SavedStore(tmp_path), AlertStore(tmp_path)
    for store in links, alerts:
        store._path().write_bytes(broken)
    with pytest.raises(YouTubeStoreWriteError):
        links.add(VIDEO, LINK)
    assert not alerts.set_notifying(CHANNEL, True)
    alerts.stamp(123)
    assert links._path().read_bytes() == alerts._path().read_bytes() == broken


def test_busy_server_store_preserves_the_preceding_rename(tmp_path):
    first, second = ServerStore(tmp_path), ServerStore(tmp_path)
    server = first.add("https://radio.example", "One")
    assert server
    first.rename(server.root, "Two")
    with guarded_write(first._path(), require_lock=True):
        second.remove(server.root)
    assert second.all()[0].name == "Two"


def test_late_save_keeps_future_fields_and_unrelated_rows(tmp_path):
    import json

    store = SavedStore(tmp_path)
    original = {"kind": VIDEO, "url": LINK, "future": 1}
    another = {"kind": "other", "url": LINK}
    store._path().write_text(json.dumps([original, another]), encoding="utf-8")
    (old,) = store.all()
    store.describe(replace(old, name="Title"), expected=old)
    assert json.loads(store._path().read_text(encoding="utf-8"))[0]["future"] == 1
    store.remove(LINK)
    assert json.loads(store._path().read_text(encoding="utf-8")) == [another]
