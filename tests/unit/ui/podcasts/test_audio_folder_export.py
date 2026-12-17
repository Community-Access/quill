"""Exercise the chapter and clip Save commands against a real disposable folder."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.core.podcasts import chapter_audio as audio
from quill.core.podcasts.clips import Clip
from quill.ui.podcasts import chapter_list_actions as actions
from quill.ui.podcasts.clips_window import ClipsWindow


@pytest.fixture
def commands(tmp_path, monkeypatch):
    source = tmp_path / "input.mp3"
    source.write_bytes(b"episode")
    out = tmp_path / "out"
    out.mkdir()
    monkeypatch.setattr(actions, "_ask_folder", lambda *_: out)
    monkeypatch.setattr(actions, "_ask_file", lambda *_: out / "joined.mp3")
    monkeypatch.setattr(actions, "_say_later", lambda *_: None)
    outputs = []
    monkeypatch.setattr(
        actions, "_spawn", lambda _w, _n, work, _d: outputs.append(work(actions.Job()))
    )
    monkeypatch.setattr(audio, "_find_ffmpeg", lambda: "ffmpeg")

    def run(args, **kwargs):
        Path(args[-1]).write_bytes(b"encoded")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(audio, "_default_runner", lambda: run)
    host = SimpleNamespace(
        _source=SimpleNamespace(
            audio_path=lambda: source,
            podcast_title="Show",
            episode_title="Episode",
            file_pattern=lambda: "{chapter}",
        ),
    )
    rows = [
        SimpleNamespace(index=i, count=2, title="Part", start_ms=i * 1000, end_ms=i * 1000 + 900)
        for i in range(2)
    ]
    return out, host, rows, outputs


def test_batch_chapter_save_preserves_existing_and_duplicate_titles(commands):
    out, host, rows, outputs = commands
    first = out / "Part.mp3"
    first.write_bytes(b"keep")
    actions.save_chapters(host, rows, fmt=audio.FORMAT_MP3)
    assert first.read_bytes() == b"keep"
    assert [p.name for p in outputs[0]] == ["Part (2).mp3", "Part (3).mp3"]
    assert all(p.read_bytes() == b"encoded" for p in outputs[0])


def test_join_never_removes_an_existing_scratch_name(commands):
    out, host, rows, outputs = commands
    existing = out / ".quill-part-1.mp3"
    existing.write_bytes(b"keep")
    actions.save_chapters(host, rows, fmt=audio.FORMAT_MP3, join=True)
    assert existing.read_bytes() == b"keep"
    assert outputs[0].read_bytes() == b"encoded"
    assert set(out.iterdir()) == {existing, outputs[0]}


def test_clips_use_each_source_format_and_keep_competing_file(commands, monkeypatch):
    out, _, _, outputs = commands
    chosen = [Clip(str(i), "show", str(i), "Take", 0, 2000) for i in range(3)]
    window = ClipsWindow.__new__(ClipsWindow)
    window.frame = Mock()
    pairs = {}
    for clip, ext in zip(chosen, ("wav", "mp3", "wav"), strict=True):
        path = out.parent / f"{clip.id}.{ext}"
        path.write_bytes(b"source")
        pairs[clip.id] = (
            SimpleNamespace(title="Show"),
            SimpleNamespace(title="Episode", downloaded_path=path, duration_seconds=3),
        )
    monkeypatch.setattr(window, "selected", lambda: chosen)
    monkeypatch.setattr(window, "_resolve", lambda clip: pairs[clip.id])
    monkeypatch.setattr(wx, "DirDialog", lambda *_: Mock(GetPath=lambda: str(out)))
    monkeypatch.setattr("quill.ui.dialog_contract.show_modal_dialog", lambda *_: wx.ID_OK)
    existing = out / "Show - Episode - Take.wav"

    def cut(args, **kwargs):
        if not existing.exists():
            existing.write_bytes(b"competing")
        Path(args[-1]).write_bytes(b"encoded")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(audio, "_default_runner", lambda: cut)
    window.save(audio.FORMAT_ORIGINAL)
    assert existing.read_bytes() == b"competing"
    assert [p.suffix for p in outputs[0]] == [".wav", ".mp3", ".wav"]
    assert len(set(outputs[0])) == 3
    assert all(p.read_bytes() == b"encoded" for p in outputs[0])


def test_partial_encode_leaves_no_output(commands, monkeypatch):
    out, host, rows, _ = commands

    def fail(args, **kwargs):
        Path(args[-1]).write_bytes(b"partial")
        return SimpleNamespace(returncode=1, stderr="failed")

    monkeypatch.setattr(audio, "_default_runner", lambda: fail)
    with pytest.raises(audio.ChapterAudioError):
        actions.save_chapters(host, rows, fmt=audio.FORMAT_MP3)
    assert not list(out.iterdir())


def test_single_save_keeps_original_episode_and_allows_confirmed_replacement(commands, monkeypatch):
    out, host, rows, outputs = commands
    original = host._source.audio_path()
    monkeypatch.setattr(actions, "_ask_file", lambda *_: original)
    with pytest.raises(audio.ChapterAudioError, match="original episode"):
        actions.save_chapters(host, rows[:1], fmt=audio.FORMAT_MP3)
    assert original.read_bytes() == b"episode"
    approved = out / "approved.mp3"
    approved.write_bytes(b"replace this")
    monkeypatch.setattr(actions, "_ask_file", lambda *_: approved)
    actions.save_chapters(host, rows[:1], fmt=audio.FORMAT_MP3)
    assert outputs == [[approved]]
    assert approved.read_bytes() == b"encoded"


def test_file_appearing_after_name_selection_is_preserved(tmp_path, monkeypatch):
    from quill.core import safe_paths

    staged = tmp_path / "finished.mp3"
    staged.write_bytes(b"encoded")
    target = tmp_path / "Take.mp3"
    choose = safe_paths.unique_path

    def competing_writer(folder, name):
        candidate = choose(folder, name)
        if candidate == target:
            target.write_bytes(b"concurrent")
        return candidate

    monkeypatch.setattr(safe_paths, "unique_path", competing_writer)
    saved = audio.publish_audio(staged, target, replace=False)
    assert saved.name == "Take (2).mp3"
    assert saved.read_bytes() == b"encoded"
    assert target.read_bytes() == b"concurrent"
