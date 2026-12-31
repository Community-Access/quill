"""Explorer playlist creation is local, bounded, and never overwrites."""

from pathlib import Path

import pytest

from quill.core.media import explorer_playlist_export as export
from quill.core.media import player_explorer as model
from quill.core.media.player_playlist import item_path, track_item


def audio(folder: Path, name: str) -> Path:
    path = folder / name
    path.write_bytes(b"synthetic audio")
    return path


def test_template_preserves_original_and_order_in_exclusive_copy(tmp_path):
    a = audio(tmp_path, "one song.mp3")
    b = audio(tmp_path, "second.flac")
    template = tmp_path / "original.m3u8"
    original = b"#EXTM3U\nsecond.flac\none song.mp3\nsecond.flac\n"
    template.write_bytes(original)
    combined = export.prepare([track_item(a)], template, lambda: False)
    target = export.create(tmp_path / "new copy.m3u8", combined)
    assert target != template
    assert template.read_bytes() == original
    copied, skipped = model.playlist(target, lambda: False)
    assert not skipped
    assert [item_path(row) for row in copied] == [str(b), str(a), str(b), str(a)]
    assert a.read_bytes() == b"synthetic audio"
    with pytest.raises(FileExistsError):
        export.create(target, [track_item(b)])
    assert model.playlist(target, lambda: False)[0] == copied
    with pytest.raises(FileExistsError):
        export.create(template, combined)
    assert template.read_bytes() == original


def test_bad_template_refuses_entire_export_not_silent_omission(tmp_path):
    a = audio(tmp_path, "good.mp3")
    original = tmp_path / "unsafe.m3u"
    original.write_text("good.mp3\nhttps://private.invalid/audio.mp3\n", encoding="utf-8")
    with pytest.raises(ValueError, match="unsafe"):
        export.prepare([track_item(a)], original, lambda: False)
    assert "https://private.invalid" in original.read_text()


def test_new_playlist_no_template_and_cancellation(tmp_path):
    song = audio(tmp_path, "new.mp3")
    with pytest.raises(InterruptedError):
        export.prepare([track_item(song)], None, lambda: True)
    rows = export.prepare([track_item(song)], None, lambda: False)
    assert export.create(tmp_path / "new", rows) == tmp_path / "new.m3u8"
    assert not list(tmp_path.glob(".quill-playlist-*"))


def test_export_refuses_stale_file_and_unsafe_destination(tmp_path):
    song = audio(tmp_path, "new.mp3")
    row = track_item(song)
    with pytest.raises(ValueError):
        export.create(tmp_path / "new.txt", [row])
    song.unlink()
    with pytest.raises(ValueError, match="no longer available"):
        export.create(tmp_path / "new.m3u8", [row])
    assert not (tmp_path / "new.m3u8").exists()


def test_combined_item_and_byte_bounds(tmp_path, monkeypatch):
    song = audio(tmp_path, "new.mp3")
    row = track_item(song)
    monkeypatch.setattr(model, "MAX_ROWS", 1)
    with pytest.raises(model.SelectionLimitError, match="item limit"):
        export.prepare([row, row], None, lambda: False)
    monkeypatch.setattr(model, "MAX_PLAYLIST_BYTES", 5)
    with pytest.raises(model.SelectionLimitError, match="byte limit"):
        export.create(tmp_path / "new.m3u8", [row])
    assert not (tmp_path / "new.m3u8").exists()


def test_destination_symlink_refuses_without_editing_original(tmp_path):
    song = audio(tmp_path, "new.mp3")
    original = tmp_path / "original.m3u8"
    original.write_bytes(b"original")
    linked = tmp_path / "alias.m3u8"
    try:
        linked.symlink_to(original)
    except OSError:
        pytest.skip("symlink creation unavailable")
    with pytest.raises(FileExistsError):
        export.create(linked, [track_item(song)])
    assert linked.is_symlink() and original.read_bytes() == b"original"


def test_cli_playlist_mode_exact_roundtrip(tmp_path):
    request = model.parse_args([model.FLAG, "playlist", "--", str(tmp_path / "song.mp3")])
    assert request is not None and request.action == "playlist"
    assert model.decode(model.encode(request)) == request


def test_explorer_playlist_request_dispatches_without_playing(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from quill.apps import player_explorer as ui
    from quill.apps import player_explorer_playlist as picker

    song = audio(tmp_path, "new.mp3")
    heard = []
    called = []
    host = SimpleNamespace(_announce=heard.append, _playlist=["unchanged"])
    monkeypatch.setattr(
        ui, "_scan_task", lambda _host, work, done, _fail: done(work(lambda: False))
    )

    def save(h, selected, skipped, complete):
        called.append((h, selected, skipped))
        complete(h)

    monkeypatch.setattr(picker, "save_selection", save)
    ui.accept(host, model.Request("playlist", (str(song),)))
    assert called == [(host, [track_item(song)], 0)]
    assert host._playlist == ["unchanged"] and not host._explorer_busy


def test_playlist_ui_workflow_creates_only_new_destination(tmp_path, monkeypatch):
    from types import SimpleNamespace

    import wx

    from quill.apps import player_explorer
    from quill.apps.player_explorer_playlist import save_selection

    selected = audio(tmp_path, "selected.mp3")
    original = audio(tmp_path, "original.mp3")
    template = tmp_path / "template.m3u8"
    template.write_text("original.mp3\n", encoding="utf-8")
    dest = tmp_path / "new.m3u8"
    paths = iter([str(template), str(dest)])

    class Dialog:
        def __init__(self, *_args, **_kwargs):
            self.path = None

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def SetHelpText(self, _text):
            pass

        def ShowModal(self):
            return wx.ID_OK

        def GetSelection(self):
            return 1

        def GetPath(self):
            return next(paths)

    monkeypatch.setattr(wx, "SingleChoiceDialog", Dialog)
    monkeypatch.setattr(wx, "FileDialog", Dialog)
    monkeypatch.setattr("quill.ui.dialog_contract._install_context_help", lambda _dialog: None)
    monkeypatch.setattr(
        player_explorer, "_scan_task", lambda _host, work, done, _fail: done(work(lambda: False))
    )

    class Tasks:
        def submit(self, name, work, *, on_success, on_failure, safe_to_cancel):
            assert not safe_to_cancel
            try:
                on_success(name, work())
            except OSError as error:
                on_failure(name, error)

    messages = []
    completed = []
    host = SimpleNamespace(
        frame=None, _task_manager=Tasks(), _announce=messages.append, _playlist=["unchanged"]
    )
    save_selection(host, [track_item(selected)], 0, completed.append)
    assert completed == [host] and host._playlist == ["unchanged"]
    assert template.read_text() == "original.mp3\n"
    items, skipped = model.playlist(dest, lambda: False)
    assert not skipped and [item_path(x) for x in items] == [str(original), str(selected)]
    assert "Created new.m3u8" in messages[-1]
