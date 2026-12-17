"""Refresh all podcasts automatically (a view over the schedule) and episode files.

``auto_refresh`` is not a setting of its own: it reads and writes the shared
schedule, Check when Cast opens and the app's switch and heartbeat, so these
tests hold the round trip. ``episode_files`` is the wx-free half of Copy
Files: which files, each once, and the sentence that never hides a skip.
"""

from __future__ import annotations

from pathlib import Path

from quill.core.podcasts import auto_refresh, episode_files, refresh_schedule
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.schedule_policy import schedule_for, set_schedule
from quill.core.podcasts.subscriptions import PodcastLibrary

# -- Refresh all podcasts automatically ------------------------------------------


def test_a_new_library_is_off_and_every_choice_reads_back_as_itself() -> None:
    library = PodcastLibrary()
    assert auto_refresh.current(library, checks_enabled=False) == auto_refresh.OFF
    for choice, _label in auto_refresh.options(auto_refresh.OFF):
        applied = auto_refresh.apply(library, choice, heartbeat_minutes=60)
        assert applied is not None
        assert auto_refresh.current(library, checks_enabled=applied.checks_enabled) == choice


def test_every_hour_turns_checking_on_with_a_heartbeat_that_can_keep_up() -> None:
    library = PodcastLibrary()
    applied = auto_refresh.apply(library, "60", heartbeat_minutes=60)
    assert applied is not None
    assert applied.checks_enabled and applied.heartbeat_minutes == 15
    assert schedule_for(library, None) == refresh_schedule.Schedule(
        kind=refresh_schedule.INTERVAL, minutes=60
    )
    assert applied.sentence == "Every podcast is refreshed every hour, in the background."
    # A heartbeat already brisk enough is the listener's and is kept.
    kept = auto_refresh.apply(library, "1440", heartbeat_minutes=30)
    assert kept is not None and kept.heartbeat_minutes == 30


def test_a_schedule_the_choice_cannot_name_reads_as_your_own_and_is_left_alone() -> None:
    library = PodcastLibrary()
    set_schedule(
        library, None, refresh_schedule.Schedule(kind=refresh_schedule.TIMES, times=("07:00",))
    )
    assert auto_refresh.current(library, checks_enabled=True) == auto_refresh.CUSTOM
    assert auto_refresh.CUSTOM in dict(auto_refresh.options(auto_refresh.CUSTOM))
    assert auto_refresh.CUSTOM not in dict(auto_refresh.options(auto_refresh.OFF))
    assert auto_refresh.apply(library, auto_refresh.CUSTOM, heartbeat_minutes=60) is None
    assert schedule_for(library, None).kind == refresh_schedule.TIMES


def test_off_with_the_switch_off_is_off_whatever_the_schedule_says() -> None:
    library = PodcastLibrary()
    auto_refresh.apply(library, "120", heartbeat_minutes=60)
    assert auto_refresh.current(library, checks_enabled=False) == auto_refresh.OFF


# -- episode files ---------------------------------------------------------------------


def _show(tmp_path: Path) -> PodcastShow:
    one = tmp_path / "one.mp3"
    one.write_bytes(b"x" * 1000)
    two = tmp_path / "two.mp3"
    two.write_bytes(b"y" * 3000)
    return PodcastShow(
        id="s1",
        title="A Show",
        feed_url="https://example.test/feed.xml",
        episodes=[
            PodcastEpisode(guid="1", title="One", audio_url="u1", downloaded_path=str(one)),
            PodcastEpisode(guid="2", title="Two", audio_url="u2", downloaded_path=str(two)),
            PodcastEpisode(guid="3", title="Three", audio_url="u3"),
            PodcastEpisode(
                guid="4", title="Gone", audio_url="u4", downloaded_path=str(tmp_path / "x.mp3")
            ),
        ],
    )


def test_a_podcast_copies_its_files_once_and_counts_a_missing_one(tmp_path: Path) -> None:
    show = _show(tmp_path)
    pairs = episode_files.show_pairs([show])
    gathered = episode_files.gather(pairs + pairs, downloaded_only=True)
    assert sorted(path.name for path in gathered.paths) == ["one.mp3", "two.mp3"]
    assert gathered.not_downloaded == 0  # a whole podcast: never-downloaded is not a miss
    assert gathered.missing == 1
    assert episode_files.copied_sentence(gathered) == (
        "2 episode files copied, 3.9 KB. 1 file is missing from disk."
    )


def test_a_hidden_episode_is_out_of_its_podcasts_files(tmp_path: Path) -> None:
    show = _show(tmp_path)
    show.episodes[0].hidden = True
    gathered = episode_files.gather(episode_files.show_pairs([show]), downloaded_only=True)
    assert [path.name for path in gathered.paths] == ["two.mp3"]


def test_one_episode_not_downloaded_says_so_and_what_to_do(tmp_path: Path) -> None:
    show = _show(tmp_path)
    gathered = episode_files.gather([(show, show.episodes[2])])
    assert not gathered.paths
    assert episode_files.nothing_sentence(gathered, "this episode") == (
        "Three is not downloaded, so there is no file to copy. Download it first."
    )
    empty = episode_files.gather([], downloaded_only=True)
    assert episode_files.nothing_sentence(empty, "A Show") == (
        "Nothing to copy: A Show has no downloaded episodes."
    )


def test_copy_into_skips_the_same_file_and_numbers_a_different_one(tmp_path: Path) -> None:
    show = _show(tmp_path)
    paths = list(episode_files.gather(episode_files.show_pairs([show])).paths)
    target = tmp_path / "stick"
    first = episode_files.copy_into(paths, target)
    assert first.copied == 2 and first.already_there == 0
    again = episode_files.copy_into(paths, target)
    assert again.copied == 0 and again.already_there == 2
    (target / "one.mp3").write_bytes(b"different")
    third = episode_files.copy_into(paths[:1], target)
    assert third.copied == 1 and (target / "one (2).mp3").is_file()
    assert episode_files.folder_sentence(again, target) == (
        "0 episode files copied to stick, 0 bytes. 2 files were already there."
    )


def test_a_cancelled_copy_stops_and_says_so(tmp_path: Path) -> None:
    show = _show(tmp_path)
    paths = list(episode_files.gather(episode_files.show_pairs([show])).paths)
    result = episode_files.copy_into(paths, tmp_path / "out", cancelled=lambda: True)
    assert result.stopped and result.copied == 0
    assert episode_files.folder_sentence(result, tmp_path / "out").startswith("Stopped.")
