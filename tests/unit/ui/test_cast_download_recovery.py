"""Cast's completed-download callback with disposable episodes and controlled audio."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.podcasts import subscriptions
from quill.ui.main_frame_podcasts import PodcastsMixin


@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), "Infinity", "-inf"])
def test_reopen_preserves_library_when_a_numeric_preference_is_unavailable(tmp_path, invalid):
    source = tmp_path / "podcasts_library.json"
    settings = {"retention_count": invalid, "normalize_loudness": True}
    show = {"id": "one", "title": "My show", "feed_url": "https://example.org/show"}
    source.write_text(json.dumps({"settings": settings, "shows": [show]}), encoding="utf-8")
    before = source.read_bytes()
    library = subscriptions.load_library(tmp_path, strict=True)
    assert source.read_bytes() == before
    assert (
        library.settings.retention_count == subscriptions.PodcastLibrary().settings.retention_count
    )
    assert library.settings.normalize_loudness
    assert library.find_show("one").title == "My show"


@pytest.mark.parametrize("trim", [True, False], ids=["trim", "normalize"])
@pytest.mark.parametrize("outcome", ["locked", "timeout", "empty", "replaced", "removed", "ok"])
def test_auto_processing_never_truncates_or_revives_a_download(
    tmp_path, monkeypatch, trim, outcome
):
    from quill.core.speech import ffmpeg, silence
    from quill.stability import safe_subprocess

    source = tmp_path / "episode.mp3"
    source.write_bytes(b"download")
    notices = []
    jobs = []
    settings = SimpleNamespace(auto_trim_silence=trim, normalize_loudness=not trim)
    host = SimpleNamespace(
        _podcast_library=SimpleNamespace(effective_settings=lambda show: settings),
        _task_manager=SimpleNamespace(submit=lambda *a, **kw: jobs.append((a, kw))),
        _announce=notices.append,
    )
    monkeypatch.setattr(ffmpeg, "find_ffmpeg", lambda: "ffmpeg")
    # Trim binds the finder on import. Another test may have already
    # imported it on a Windows worker with no installed media tools.
    monkeypatch.setattr(silence, "find_ffmpeg", lambda: "ffmpeg")
    staged = []

    def encode(args, **kwargs):
        if outcome == "timeout":
            raise subprocess.TimeoutExpired("ffmpeg", 1)
        if args[-1].endswith(".mp3"):
            out = Path(args[-1])
            assert out != source
            assert source.read_bytes() == b"download"
            staged.append(out)
            out.write_bytes(b"" if outcome == "empty" else b"processed")
            if outcome == "replaced":
                source.write_bytes(b"new download")
            elif outcome == "removed":
                source.unlink()
        if any("silencedetect" in str(arg) for arg in args):
            # Trim scans for silence first (#3386); it needs the duration.
            return SimpleNamespace(returncode=0, stdout="", stderr="  Duration: 00:00:10.00,")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(safe_subprocess, "run_subprocess_safely", encode)
    if outcome == "locked":
        replace = Path.replace

        def locked(path, target):
            if target == source:
                raise PermissionError("in use")
            return replace(path, target)

        monkeypatch.setattr(Path, "replace", locked)
    PodcastsMixin._maybe_process_downloaded_audio(
        host, object(), SimpleNamespace(destination=source)
    )
    assert source.read_bytes() == b"download"
    (task, work), callbacks = jobs.pop()
    callbacks["on_success"](task, work())
    assert bool(notices) is (outcome == "ok")
    if outcome == "removed":
        assert not source.exists()
    else:
        expected = {"ok": b"processed", "replaced": b"new download"}
        assert source.read_bytes() == expected.get(outcome, b"download")
    if outcome != "timeout":
        assert len(staged) == 1
        assert staged[0].parent.parent == tmp_path
        assert not staged[0].parent.exists()
