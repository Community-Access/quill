"""Podcast parsing fixes from family #3865 (#3022, #3198)."""

from __future__ import annotations

from quill.core.podcasts.chapter_inference import parse_timed_cues
from quill.core.podcasts.feed_reader import _episode_extra_tags


def test_webvtt_cues_without_an_hours_field_are_kept() -> None:
    """#3022: ``mm:ss.mmm`` is valid WebVTT; the cues were all dropped."""
    vtt = "WEBVTT\n\n00:01.500 --> 00:04.000\nHello there\n\n12:30.250 --> 12:35.000\nA new topic\n"
    cues = parse_timed_cues(vtt)
    assert [(c.start_ms, c.text) for c in cues] == [(1500, "Hello there"), (750_250, "A new topic")]


def test_webvtt_cues_with_hours_still_parse() -> None:
    vtt = "WEBVTT\n\n01:02:03.004 --> 01:02:05.000\nLate\n"
    assert parse_timed_cues(vtt)[0].start_ms == 3_723_004


def test_transcript_type_before_url_is_read() -> None:
    """#3198: attribute order is the publisher's choice."""
    xml = '<item><podcast:transcript type="text/vtt" url="https://x.example/t.vtt"/></item>'
    _chapters, url, kind = _episode_extra_tags(xml)
    assert (url, kind) == ("https://x.example/t.vtt", "text/vtt")


def test_transcript_single_quotes_are_read() -> None:
    xml = (
        "<item><podcast:transcript url='https://x.example/t.srt' "
        "type='application/x-subrip'/></item>"
    )
    _chapters, url, kind = _episode_extra_tags(xml)
    assert (url, kind) == ("https://x.example/t.srt", "application/x-subrip")


def test_transcript_with_no_url_is_ignored() -> None:
    xml = '<item><podcast:transcript type="text/vtt"/></item>'
    assert _episode_extra_tags(xml)[1:] == ("", "")


def test_cast_does_not_replay_its_own_listening_record(tmp_path) -> None:
    """#3529: a finished record Cast wrote itself must not undo "Mark unplayed" later."""
    from quill.core.podcasts.models import PodcastEpisode, PodcastShow
    from quill.core.podcasts.radio_listens import _read, merge_radio_listens, record_listen
    from quill.core.podcasts.subscriptions import PodcastLibrary

    episode = PodcastEpisode(guid="g1", title="One", audio_url="https://a.example/1.mp3")
    library = PodcastLibrary()
    library.shows.append(
        PodcastShow(id="s1", title="Show", feed_url="https://a.example/feed", episodes=[episode])
    )
    record_listen(
        tmp_path,
        feed_url="https://a.example/feed",
        audio_url="https://a.example/1.mp3",
        position_ms=3_600_000,
        finished=True,
        app="cast",
    )
    assert merge_radio_listens(tmp_path, library) == (0, 0)
    assert not episode.played
    assert len(_read(tmp_path)) == 1  # Radio still reads Cast's place from it
