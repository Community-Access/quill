"""A review dialog that fails to build must still close its preview player (#3806)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.ui.media import chapter_preview
from quill.ui.podcasts import chapter_analysis, chapter_review_dialog


def test_a_failed_dialog_construction_closes_the_preview_player(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    closed: list[bool] = []

    class _Player:
        is_available = True

        def __init__(self, _path: Any) -> None:
            pass

        def play_range(self, *_a: Any) -> None:
            pass

        def stop(self) -> None:
            pass

        def close(self) -> None:
            closed.append(True)

    class _Boom:
        def __init__(self, *_a: Any, **_k: Any) -> None:
            raise RuntimeError("cannot build the dialog")

    monkeypatch.setattr(chapter_preview, "ChapterPreviewPlayer", _Player)
    monkeypatch.setattr(chapter_review_dialog, "ChapterReviewDialog", _Boom)
    monkeypatch.setattr(chapter_analysis, "local_audio_path", lambda *_a: "a.mp3")
    monkeypatch.setattr(chapter_analysis, "describe", lambda _a: "summary")
    host = SimpleNamespace(frame=None, _announce=lambda _t: None, _podcast_library=None)
    answer = SimpleNamespace(chapters=[object(), object()], source="x")
    with pytest.raises(RuntimeError):
        chapter_analysis._review(host, object(), SimpleNamespace(title="E"), "s", "g", 1000, answer)
    assert closed == [True]
