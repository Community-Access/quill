"""One show, several servers (2026-12-10): each its own connection, said by name.

Fake encoders and a fake title sender only: nothing is spawned and nothing
leaves the machine. With one server everything must sound exactly as before
(test_live_stream_queues.py holds that); these are the several-server rules.
"""

from __future__ import annotations

import queue
import time

import pytest

from quill.core.streaming import StreamDestination, StreamSettings, credential_name
from quill.core.streaming_targets import target_for
from quill.platform.windows import live_stream_connection as connection_module
from quill.platform.windows.live_stream import LiveStream
from quill.platform.windows.live_stream_air import ON_AIR
from tests.live_stream_fakes import PipeOut, use_fake_login

np = pytest.importorskip("numpy")  # the mixer's extra
pytestmark = pytest.mark.timeout(60)


def _until(condition, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.01)
    return condition()


class _Lines:
    def __init__(self) -> None:
        self._q: queue.Queue[bytes] = queue.Queue()

    def readline(self) -> bytes:
        return self._q.get()

    def say(self, *lines: str) -> None:
        for line in lines:
            self._q.put(line.encode() + b"\n")

    def end(self) -> None:
        self._q.put(b"")


class _Sink:
    def __init__(self) -> None:
        self.data = bytearray()

    def write(self, block: bytes) -> None:
        self.data += block

    def flush(self) -> None:
        return None

    def close(self) -> None:
        return None


class _Proc:
    def __init__(self, command) -> None:
        self.command = command
        self.stdin = _Sink()
        self.stdout = PipeOut()  # the encoded stream, relayed by Studio's own client
        self.stderr = _Lines()
        self.code: int | None = None

    def poll(self):
        return self.code

    def exit(self, code: int = 1, *last_words: str) -> None:
        self.stderr.say(*last_words)
        self.code = code
        self.stdout.end()
        self.stderr.end()

    def kill(self) -> None:
        if self.code is None:
            self.exit(-9)

    def wait(self, timeout=None):
        if self.code is None:
            self.exit(0)
        return self.code


def _on_air(proc: _Proc) -> None:
    proc.stderr.say("total_size=1000", "out_time_us=3000000", "progress=continue")


BACKUP = StreamDestination(label="Backup", host="b.example", mount="/b")
PHONE = StreamDestination(label="Phone", host="c.example", mount="/c", quality="speech")
OFF = StreamDestination(label="Spare", host="d.example", mount="/d", on=False)


def _key(settings, destination):
    return credential_name(target_for(settings, destination))


class _Show:
    def __init__(self, monkeypatch, tmp_path=None, *, archive="", **kw):
        monkeypatch.setattr(LiveStream, "_first_wait", 0.05)
        monkeypatch.setattr(LiveStream, "_tick", 0.02)
        self.events: list[tuple[str, bool]] = []
        self.encoders: list[_Proc] = []
        self.settings = StreamSettings(
            host="a.example", mount="/a", destinations=(BACKUP, PHONE, OFF), **kw
        )
        self.stream = LiveStream(
            self.settings,
            "main-pw",
            ffmpeg="ffmpeg",
            sources=[],
            on_event=lambda text, failure: self.events.append((text, failure)),
            archive_path=archive,
            passwords={
                _key(self.settings, BACKUP): "backup-pw",
                _key(self.settings, PHONE): "phone-pw",
            },
        )
        monkeypatch.setattr(self.stream, "_popen", self._popen)
        self.sockets = use_fake_login(monkeypatch, self.stream)

    def _popen(self, command, *, stdout, stderr=True):
        proc = _Proc(command)
        if stderr:  # encoders report progress; the saved copy does not
            self.encoders.append(proc)
        return proc

    def said(self, text: str) -> list[tuple[str, bool]]:
        return [event for event in self.events if text in event[0]]


def test_every_turned_on_server_gets_its_own_encoder_password_and_quality(monkeypatch):
    show = _Show(monkeypatch)
    names = [c.name for c in show.stream.connections]
    assert names == ["a.example /a", "Backup", "Phone"]  # Spare is off
    show.stream.start()
    try:
        assert len(show.encoders) == 3
        urls = [" ".join(proc.command) for proc in show.encoders]
        for url, password in zip(urls, ("main-pw", "backup-pw", "phone-pw"), strict=True):
            # The password is on no encoder's command line: Studio's client sends it.
            assert password not in url and "-password" not in url and "icecast://" not in url
        assert "64k" in urls[2] and "-ac 1" in urls[2]  # Phone's own Speech quality
    finally:
        show.stream.stop()


def test_each_server_says_on_air_by_name_and_the_status_counts_them(monkeypatch):
    show = _Show(monkeypatch)
    show.stream.start()
    try:
        _on_air(show.encoders[1])
        assert _until(lambda: show.said(f"Backup: {ON_AIR}"))
        assert show.stream.on_air
        status = show.stream.status_line()
        assert status.startswith("On air on 1 of 3 servers")
        assert "Backup: On air" in status and "Phone: Connecting" in status
    finally:
        show.stream.stop()


def test_a_refused_server_stops_alone_and_the_others_continue(monkeypatch):
    show = _Show(monkeypatch)
    show.stream.start()
    try:
        _on_air(show.encoders[0])
        show.encoders[2].exit(1, "Server returned 401 Unauthorized")
        assert _until(lambda: show.said("Phone: The server refused"))
        sentence, failure = show.said("Phone: The server refused")[0]
        assert failure and "The other servers continue." in sentence
        assert show.stream.connections[2].ended and not show.stream.ended
        assert show.stream.on_air
    finally:
        show.stream.stop()


def test_a_server_that_cannot_be_reached_at_the_start_is_left_out_not_fatal(monkeypatch):
    show = _Show(monkeypatch, kind="shoutcast", port=8000)
    from quill.core.streaming import StreamingError

    def refuse():
        raise StreamingError("The SHOUTcast server could not be reached: refused")

    monkeypatch.setattr(show.stream, "_shoutcast_login", refuse)
    show.stream.start()
    try:
        assert show.said("could not be reached")
        assert "The other servers continue." in show.said("could not be reached")[0][0]
        assert show.stream.connections[0].ended and len(show.encoders) == 2
    finally:
        show.stream.stop()


def test_titles_go_to_every_server_and_say_which_could_not_take_one(monkeypatch, tmp_path):
    sent: list[str] = []

    def update(self, title):
        sent.append(self.name)
        return "it timed out" if self.name == "Phone" else ""

    monkeypatch.setattr(connection_module.StreamConnection, "update_title", update)
    show = _Show(monkeypatch, archive=str(tmp_path / "show.flac"))
    problem = show.stream.update_title("Song two")
    assert sent == ["a.example /a", "Backup", "Phone"]
    assert problem == "Phone: it timed out"
    assert "now playing Song two" in show.stream.status_line()
    log = (tmp_path / "show titles.txt").read_text(encoding="utf-8")
    assert log.endswith("Song two\n") and log.startswith("00:00:")


def test_ogg_servers_are_told_plainly_rather_than_reported_updated():
    from quill.platform.windows.live_stream_connection import StreamConnection

    ogg = StreamSettings(host="x", quality="custom", format="vorbis")
    assert "MP3 and AAC" in StreamConnection(None, ogg, "pw").update_title("Hi")


def test_the_now_playing_file_sends_each_new_title_once(monkeypatch, tmp_path):
    titles: list[str] = []
    monkeypatch.setattr(LiveStream, "_title_poll_seconds", 0.02)
    monkeypatch.setattr(LiveStream, "update_title", lambda self, title: titles.append(title) or "")
    now = tmp_path / "now.txt"
    now.write_text("\ufeffFirst song\n", encoding="utf-8")
    show = _Show(monkeypatch, title_file=str(now))
    show.stream.start()
    try:
        assert _until(lambda: titles == ["First song"])
        time.sleep(0.1)
        assert titles == ["First song"]  # unchanged file: nothing sent again
        now.write_text("Second song\nignored line\n", encoding="utf-8")
        assert _until(lambda: titles == ["First song", "Second song"])
        assert show.said("Now playing: Second song")[0][1] is False  # status, not alarm
    finally:
        show.stream.stop()


def test_a_split_saved_copy_uses_ffmpegs_segments(monkeypatch, tmp_path):
    archive = str(tmp_path / "Show part %03d.flac")
    show = _Show(monkeypatch, archive=archive, archive_split_minutes=30)
    command = show.stream._archive_command()
    assert command[-1] == archive
    at = command.index("segment")
    assert command[at - 1 : at + 3] == ["-f", "segment", "-segment_time", "1800"]
    assert show.stream.title_log_path() == str(tmp_path / "Show titles.txt")
    (tmp_path / "Show part 000.flac").write_bytes(b"x")
    (tmp_path / "Show part 001.flac").write_bytes(b"x")
    assert [p.rsplit("\\", 1)[-1].rsplit("/", 1)[-1] for p in show.stream.saved_files()] == [
        "Show part 000.flac",
        "Show part 001.flac",
    ]


def test_mp3_and_wav_saved_copies_pick_their_codec(monkeypatch, tmp_path):
    for name, codec in (("show.mp3", "libmp3lame"), ("show.wav", "pcm_s16le")):
        show = _Show(monkeypatch, archive=str(tmp_path / name))
        assert codec in show.stream._archive_command()


def test_one_server_keeps_the_old_words(monkeypatch):
    monkeypatch.setattr(LiveStream, "_first_wait", 0.05)
    stream = LiveStream(
        StreamSettings(host="a.example"), "pw", ffmpeg="f", sources=[], on_event=lambda *a: None
    )
    assert [c.name for c in stream.connections] == [""]
    assert stream.status_line().startswith("Connecting, ")
    assert stream.copy_note("Gone.", stream.connections[0]) == "Gone."
