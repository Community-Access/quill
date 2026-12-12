"""Offline import through the Station menu with a temporary CSV and profile."""

from queue import Queue
from threading import Event, get_ident
from types import SimpleNamespace

import pytest

from quill.core.radio import youtube_channels as channels
from quill.core.radio import youtube_takeout
from quill.stability import task_manager
from quill.ui.radio import youtube_takeout_ui as command


@pytest.fixture
def takeout(tmp_path, monkeypatch):
    callbacks = Queue()
    manager = task_manager.TaskManager(max_workers=1)
    monkeypatch.setattr(task_manager, "call_ui_safely", callbacks.put)
    monkeypatch.setattr(channels, "app_data_dir", lambda: tmp_path)
    path = tmp_path / "subscriptions.csv"
    path.write_text(
        "Channel URL,Channel title\n"
        + "".join(f"https://www.youtube.com/@channel{i},Title {i}\n" for i in range(100)),
        encoding="utf-8-sig",
    )
    picker = SimpleNamespace(Destroy=lambda: None, GetPath=lambda: str(path))
    wx = SimpleNamespace(
        OK=1,
        CANCEL=2,
        ICON_INFORMATION=4,
        FD_OPEN=8,
        FD_FILE_MUST_EXIST=16,
        ID_OK=1,
        MessageDialog=lambda *_a: picker,
        FileDialog=lambda *_a, **_kw: picker,
    )
    r = SimpleNamespace(
        said=[],
        refreshes=[],
        writes=[],
        entered=Event(),
        resume=Event(),
        store=channels.ChannelStore(tmp_path),
        path=path,
        file=tmp_path / "radio-youtube-channels.json",
    )
    host = SimpleNamespace(
        _wx=wx,
        frame=None,
        _task_manager=manager,
        _show_modal_dialog=lambda *_a: wx.ID_OK,
        _announce=r.said.append,
        _refresh_youtube_channels=lambda: r.refreshes.append(get_ident()),
    )
    r.host = host
    r.start = lambda: command.import_subscriptions(host)
    r.deliver = lambda: callbacks.get(timeout=4)()
    write = channels.write_json_atomic

    def tracked(*args):
        r.writes.append(get_ident())
        write(*args)

    monkeypatch.setattr(channels, "write_json_atomic", tracked)
    try:
        yield r
    finally:
        r.resume.set()
        manager.shutdown()


def test_import_reads_off_thread_and_merges_followed_channels_in_one_save(takeout, monkeypatch):
    r = takeout
    ui = get_ident()
    parse = youtube_takeout.parse_subscriptions

    def delayed(text):
        r.entered.set()
        if get_ident() != ui:
            assert r.resume.wait(timeout=5)
        return parse(text)

    monkeypatch.setattr(youtube_takeout, "parse_subscriptions", delayed)
    r.start()
    assert r.entered.wait(timeout=2)
    assert not r.writes and not r.refreshes
    r.store.add("@channel1", "My name")
    r.writes.clear()
    r.resume.set()
    r.deliver()
    assert len(r.writes) == 1 and r.writes[0] != ui
    assert len(r.store.all()) == 100 and r.store.all()[0].name == "My name"
    assert "Imported 99 channels" in r.said[-1] and r.refreshes == [ui]
    r.start()
    r.deliver()
    assert len(r.writes) == 1 and "Nothing new" in r.said[-1]


def test_unreadable_profile_cannot_be_overwritten(takeout):
    r = takeout
    r.file.write_bytes(b"[broken")
    r.start()
    assert not r.writes
    r.deliver()
    assert r.file.read_bytes() == b"[broken"
    assert not r.refreshes and "could not be saved" in r.said[-1]


def test_failed_import_never_counts_unsaved_entries(takeout, monkeypatch):
    r = takeout
    r.store.add("@existing", "Existing")
    before = r.file.read_bytes()

    def fail(*args):
        raise OSError

    monkeypatch.setattr(channels, "write_json_atomic", fail)
    r.start()
    r.deliver()
    assert r.file.read_bytes() == before and not r.refreshes
    assert "could not be saved" in r.said[-1]


def test_repeated_command_and_replaced_frame_do_not_replay_completion(takeout):
    r = takeout
    r.start()
    r.start()
    assert "already being imported" in r.said[-1]
    r.host.frame = object()
    r.deliver()
    assert len(r.writes) == 1
    assert len(r.store.all()) == 100
    assert not r.refreshes and "already being imported" in r.said[-1]
