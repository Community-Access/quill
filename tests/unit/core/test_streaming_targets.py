"""Across servers (quill.core.streaming_targets): targets, the check, titles, copies."""

from __future__ import annotations

from datetime import datetime

from quill.core.streaming import (
    StreamDestination,
    StreamSettings,
    StreamSource,
    credential_name,
)
from quill.core.streaming_targets import (
    archive_name,
    clean_title,
    describe_target,
    preflight_targets,
    read_title_file,
    summary_targets,
    target_for,
    targets,
    title_log_line,
    title_problem,
)

MIC = (StreamSource("microphone", "Microphone", on=True),)


def _keys(settings, main="pw", **others):
    found = {credential_name(targets(settings)[0]): main}
    for destination in settings.destinations:
        if destination.label in others:
            found[credential_name(target_for(settings, destination))] = others[destination.label]
    return found


def test_opus_is_always_sent_at_a_rate_it_takes():
    settings = StreamSettings(quality="custom", format="opus", sample_rate=44100)
    assert settings.effective.sample_rate == 48000
    assert StreamSettings(quality="custom", format="mp3").effective.sample_rate == 44100


def test_a_destination_keeps_the_show_and_takes_its_own_server_and_sound():
    settings = StreamSettings(host="a", title="The Show", quality="music", sources=MIC)
    same = target_for(settings, StreamDestination(host="b", mount="/b"))
    assert (same.host, same.mount, same.title, same.quality) == ("b", "/b", "The Show", "music")
    own = target_for(settings, StreamDestination(host="c", quality="speech"))
    assert own.effective.bitrate == 64 and own.effective.channels == 1
    assert own.destinations == ()


def test_targets_skip_servers_that_are_turned_off():
    settings = StreamSettings(
        host="a",
        destinations=(StreamDestination(host="b"), StreamDestination(host="c", on=False)),
    )
    assert [t.host for t in targets(settings)] == ["a", "b"]


def test_servers_are_named_by_label_then_address():
    assert describe_target(StreamSettings(host="a", label=" Backup ")) == "Backup"
    assert describe_target(StreamSettings(host="a", mount="/x")) == "a /x"
    assert describe_target(StreamSettings(host="a", kind="shoutcast")) == "a stream 1"
    assert describe_target(StreamSettings(), 2) == "server 3"


def test_the_check_stops_a_missing_password_and_a_doubled_mount():
    settings = StreamSettings(
        host="a",
        mount="/live",
        sources=MIC,
        destinations=(
            StreamDestination(label="Twin", host="A", mount="/LIVE"),
            StreamDestination(label="Empty", host="b"),
        ),
    )
    texts = [f"{f.severity}: {f.text}" for f in preflight_targets(settings, _keys(settings))]
    assert any("Empty: no password is stored" in t for t in texts)
    assert any(t.startswith("Stop: Twin is the same server and mount as") for t in texts)


def test_the_check_warns_about_titles_and_a_big_upload():
    settings = StreamSettings(
        host="a",
        sources=MIC,
        quality="custom",
        format="vorbis",
        bitrate=320,
        title_file="Z:/missing/now.txt",
        destinations=tuple(
            StreamDestination(label=f"S{n}", host=f"h{n}", quality="custom", bitrate=320)
            for n in range(3)
        ),
    )
    passwords = _keys(settings, S0="x", S1="x", S2="x")
    texts = [f.text for f in preflight_targets(settings, passwords) if f.severity == "Warn"]
    assert any("MP3 and AAC" in t for t in texts)
    assert any(t.startswith("All 4 servers together send about") for t in texts)
    assert any("now-playing file does not exist" in t for t in texts)
    measured = preflight_targets(settings, passwords, measured_kbps=500)
    assert any("the connection measured about 500" in f.text for f in measured)


def test_one_server_summary_is_unchanged_and_several_are_listed():
    from quill.core.streaming import preflight, summary

    one = StreamSettings(host="a", sources=MIC)
    assert summary_targets(one, []) == summary(one, preflight(one, password="pw")[:0])
    several = StreamSettings(
        host="a",
        sources=MIC,
        archive=True,
        archive_format="mp3",
        archive_split_minutes=60,
        destinations=(
            StreamDestination(label="Backup", host="b", secure=True, port=8443),
            StreamDestination(label="Spare", host="c", on=False),
        ),
    )
    text = summary_targets(several, [])
    lines = text.splitlines()
    assert (
        lines[1]
        == "Also live on Backup: Icecast at b:8443/live, secure, MP3 at 128 kilobits a second."
    )
    assert "Turned off for this show: Spare." in lines
    assert "Saved copy as MP3, a new file every 60 minutes." in lines


def test_titles_are_cleaned_and_read_from_the_first_line(tmp_path):
    assert clean_title("  Song\tone\x00  ") == "Song one"
    assert len(clean_title("word " * 100)) <= 203
    path = tmp_path / "now.txt"
    path.write_bytes("\r\n\ufeffArtist \u2013 Song\r\nnext".encode("utf-8"))
    assert read_title_file(path) == "Artist \u2013 Song"
    path.write_bytes("Caf\xe9".encode("cp1252"))
    assert read_title_file(path) == "Caf\xe9"
    assert read_title_file(tmp_path / "missing.txt") == ""
    assert title_log_line(3725.9, "Song") == "01:02:05  Song"


def test_title_problems_are_for_icecast_ogg_only():
    assert title_problem(StreamSettings(quality="custom", format="opus"))
    assert not title_problem(StreamSettings(quality="custom", format="aac"))
    assert not title_problem(StreamSettings(kind="shoutcast", quality="custom", format="mp3"))


def test_saved_copy_names():
    when = datetime(2026, 12, 10, 21, 5, 9)
    settings = StreamSettings(title='Late: "Night"', archive_format="wav")
    assert archive_name(settings, when) == "Show - Late Night - 2026-12-10 210509.wav"
    parts = StreamSettings(title="A", archive_split_minutes=15)
    assert archive_name(parts, when) == "Show - A - 2026-12-10 210509 part %03d.flac"
