"""Clear This Computer clears episode notes and the playback cache too (#3835 row 15).

After three confirmations saying all podcast data on this computer goes, the
episode notes file and the playback cache were left on disk.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.podcasts.history import PodcastHistory


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    return tmp_path


def _host() -> SimpleNamespace:
    library = SimpleNamespace(
        shows=[SimpleNamespace(id="show-1", episodes=[])],
        playlists=[],
        folders=[],
        queue=[],
        inbox_folders=[],
        inbox_assignments={},
        recently_expired=[],
    )
    host = SimpleNamespace(
        _wx=SimpleNamespace(YES=1, NO=2, YES_NO=3, NO_DEFAULT=4, ICON_WARNING=5, ICON_QUESTION=6),
        frame=object(),
        _podcast_library=library,
        _podcast_history=PodcastHistory(),
        announced=[],
    )
    host._announce = lambda message, **_k: host.announced.append(message)
    host._save_podcast_library = lambda: None
    return host


def test_clear_this_computer_removes_notes_and_cached_audio(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.ui.dialog_contract as dialog_contract
    from quill.core.podcasts import feed_auth, playback_cache
    from quill.core.podcasts.episode_notes import (
        EpisodeNote,
        load_episode_notes,
        save_episode_notes,
    )
    from quill.ui.main_frame_podcast_session import PodcastSessionMixin

    save_episode_notes([EpisodeNote("n1", "show-1", "ep-1", 1000, "a note", "2026-12-01")])
    cache = playback_cache.cache_root()
    cache.mkdir(parents=True, exist_ok=True)
    (cache / "show-1-ep-1.mp3").write_bytes(b"ID3 audio")
    monkeypatch.setattr(dialog_contract, "show_message_box", lambda *_a, **_k: 1)
    monkeypatch.setattr(feed_auth, "delete_feed_password", lambda _id: None)

    host = _host()
    PodcastSessionMixin.podcast_delete_all_data(host)  # type: ignore[arg-type]

    assert load_episode_notes() == []
    assert playback_cache.entries() == []
    assert host.announced[-1].startswith("Cleared all podcast data")
