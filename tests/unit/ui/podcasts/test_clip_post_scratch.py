"""A clip post whose cut fails or is cancelled must not leave its scratch folder (#3806)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.podcasts import chapter_audio as ca
from quill.ui.podcasts import chapter_list_actions as act
from quill.ui.podcasts import clip_host, clip_post_flow


@pytest.mark.parametrize("error", [ca.ChapterAudioError("Cancelled."), RuntimeError("ffmpeg died")])
def test_a_failed_cut_removes_the_scratch_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    monkeypatch.setattr(clip_post_flow.tempfile, "mkdtemp", lambda prefix="": str(scratch))
    render = SimpleNamespace(start_ms=0, end_ms=1000, audio_filter=lambda: "")
    monkeypatch.setattr(clip_host, "render_for", lambda _clip, _ms: render)
    monkeypatch.setattr(act, "_say_later", lambda *_a, **_k: None)

    def _raise(*_a: Any, **_k: Any) -> Path:
        (scratch / "partial.mp3").write_bytes(b"x")
        raise error

    monkeypatch.setattr(ca, "cut_chapter", _raise)
    ran: list[bool] = []

    def spawn(_window: Any, _name: str, work: Any, _done: Any) -> None:
        with pytest.raises(type(error)):
            work(None)
        ran.append(True)

    monkeypatch.setattr(act, "_spawn", spawn)
    clip = SimpleNamespace(title="Clip", start_ms=0, end_ms=1000)
    show = SimpleNamespace(title="Show")
    episode = SimpleNamespace(title="Ep", duration_seconds=10)
    clip_post_flow._cut_then_compose(object(), clip, show, episode, tmp_path / "a.mp3", None, None)
    assert ran == [True]
    assert not scratch.exists()
