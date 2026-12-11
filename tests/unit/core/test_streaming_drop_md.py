"""Broadcast fixes from drop.md (2026-12-11): the check's screen-reader line (G8),
the microphone named in it (B3), the saved copy's loudness, and Who is listening
(G10). Pure functions only: no network, no wx.
"""

from __future__ import annotations

import json

from quill.core.streaming import StreamSettings, StreamSource, encode_args, loudness_filter
from quill.core.streaming_listeners import (
    ListenerCount,
    listeners_sentence,
    listeners_url,
    parse_icecast_status,
    parse_shoutcast_seven,
)
from quill.core.streaming_targets import reader_state, summary_targets

MIC = StreamSource("microphone", "Microphone", on=True)
SYSTEM = StreamSource("system", "System sound, without the screen reader", on=True)
READER = StreamSource("screen_reader", "Screen reader speech", on=True, is_screen_reader=True)


def _settings(*sources, **kw):
    return StreamSettings(host="a.example", sources=tuple(sources), **kw)


# -- G8: whether listeners can hear a screen reader, state first -----------------------


def test_one_reader_left_out_of_system_sound_is_said_by_name():
    assert reader_state(_settings(MIC, SYSTEM), ["nvda.exe"]) == (
        "Screen reader: kept out; system sound leaves out NVDA."
    )


def test_a_second_reader_is_said_with_system_sound_silent_while_it_runs():
    line = reader_state(_settings(SYSTEM), ["jfw.exe", "narrator.exe"])
    assert line.startswith("Screen reader: kept out;")
    assert "leaves out JAWS" in line and "silent for listeners while Narrator also runs" in line


def test_the_reader_put_in_on_purpose_is_said_first():
    assert reader_state(_settings(MIC, READER), ["nvda.exe"]).startswith(
        "Screen reader: in the stream"
    )


def test_no_reader_running_promises_a_later_one_is_kept_out_too():
    assert "one that starts later is kept out too" in reader_state(_settings(MIC), [])


def test_without_system_sound_the_reader_is_simply_kept_out():
    assert reader_state(_settings(MIC), ["nvda.exe", "narrator.exe"]) == "Screen reader: kept out."


def test_the_check_puts_the_reader_line_after_where_and_names_the_microphone():
    settings = _settings(MIC, SYSTEM, microphone="Headset (USB)")
    text = summary_targets(settings, [], readers=["nvda.exe"])
    lines = text.splitlines()
    assert lines[0].startswith("Going live on Icecast")
    assert lines[1] == "Screen reader: kept out; system sound leaves out NVDA."
    assert "In the stream: Microphone, Headset (USB) (+0 dB)" in text


def test_without_readers_given_the_old_wording_is_unchanged():
    settings = _settings(MIC)
    assert "Screen reader:" not in summary_targets(settings, [])


# -- the saved copy's loudness matches the streams -------------------------------------


def test_loudness_is_one_filter_shared_by_the_streams():
    talk = _settings(MIC, loudness="talk")
    assert loudness_filter(talk) == ["-af", "loudnorm=I=-16.0:TP=-1.5:LRA=11,alimiter=limit=0.97"]
    assert encode_args(talk)[:2] == loudness_filter(talk)
    assert loudness_filter(_settings(MIC)) == []


# -- G10: who is listening ---------------------------------------------------------------


def test_the_statistics_pages_are_public_and_carry_no_password():
    ice = StreamSettings(host="r.example", port=8443, secure=True, mount="/live")
    assert listeners_url(ice) == "https://r.example:8443/status-json.xsl"
    shout = StreamSettings(kind="shoutcast", host="s.example", port=8000, stream_id=2)
    assert listeners_url(shout) == "http://s.example:8000/7.html?sid=2"
    for url in (listeners_url(ice), listeners_url(shout)):
        assert "pass" not in url and "@" not in url


def test_icecast_status_finds_the_mount_among_several_or_one():
    several = {
        "icestats": {
            "source": [
                {"listenurl": "http://r.example:8000/other", "listeners": 9},
                {"listenurl": "http://r.example:8000/live", "listeners": 3},
            ]
        }
    }
    assert parse_icecast_status(json.dumps(several), "/live") == 3
    one = {"icestats": {"source": {"listenurl": "http://r.example:8000/live", "listeners": 0}}}
    assert parse_icecast_status(json.dumps(one), "/live") == 0
    assert parse_icecast_status(json.dumps(one), "/missing") is None
    assert parse_icecast_status("not json", "/live") is None


def test_shoutcast_seven_reads_the_first_number():
    assert parse_shoutcast_seven("<html><body>4,1,10,100,3,128,Song</body></html>") == 4
    assert parse_shoutcast_seven("<html>Unauthorized</html>") is None


def test_the_sentence_says_the_total_first_then_each_server():
    assert listeners_sentence([ListenerCount("Main", 1)]) == "1 listener."
    assert listeners_sentence([ListenerCount("Main", 3), ListenerCount("Backup", 2)]) == (
        "5 listeners in all: Main 3; Backup 2."
    )
    partial = listeners_sentence([ListenerCount("Main", 3), ListenerCount("Backup", None, "x.")])
    assert partial.startswith("At least 3 listeners: Main 3; Backup did not say: x.")
    assert listeners_sentence([ListenerCount("Main", None, "no page.")]) == (
        "The server did not say how many are listening: no page."
    )
