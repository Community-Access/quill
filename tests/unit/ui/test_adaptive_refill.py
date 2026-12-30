"""Synthetic playback-cache conditions; no media URL is contacted."""

from __future__ import annotations

from quill.ui.audio.adaptive_refill import AdaptiveRefill


class Client:
    paused = False
    stalled = False
    refusal = False

    def __init__(self) -> None:
        self.targets: list[str] = []

    def get_flag(self, name: str) -> bool:
        return self.paused if name == "pause" else self.stalled

    def set_str(self, name: str, value: str) -> int:
        assert name == "cache-pause-wait"
        self.targets.append(value)
        return -1 if self.refusal else 0


def test_open_seek_and_pause_do_not_inflate_refill():
    client = Client()
    refill = AdaptiveRefill(client)
    refill.open("https://example.invalid/audio.mp3")
    client.stalled = True
    refill.poll()
    assert refill.status() == "Buffering: 1-second refill target."
    client.stalled = False
    refill.poll()
    client.stalled = True
    refill.poll()
    assert client.targets == ["1.0", "3.0"]
    refill.poll()
    assert client.targets == ["1.0", "3.0"]
    refill.interrupt()
    refill.poll()
    assert client.targets == ["1.0", "3.0"]
    client.paused = True
    refill.poll()
    assert "Buffering" not in refill.status()


def test_repeated_underruns_reset_only_after_clean_playback_or_switch():
    client = Client()
    now = 0.0
    refill = AdaptiveRefill(client, clock=lambda: now)
    refill.open("https://example.invalid/radio.m3u8")
    refill.poll()
    for _ in range(4):
        client.stalled = True
        refill.poll()
        client.stalled = False
        refill.poll()
    assert client.targets == ["1.0", "3.0", "9.0", "15.0"]
    now += 59
    refill.poll()
    client.paused = True
    now += 100
    refill.poll()
    client.paused = False
    refill.poll()
    now += 59
    refill.poll()
    assert client.targets[-1] == "15.0"
    now += 1
    refill.poll()
    assert client.targets[-1] == "1.0"
    refill.open("local.mp3")
    client.stalled = True
    refill.poll()
    assert refill.status() == ""
    assert client.targets[-1] == "1.0"


def test_refused_target_not_claimed_as_applied():
    client = Client()
    client.refusal = True
    refill = AdaptiveRefill(client)
    refill.open("https://example.invalid/audio.aac")
    client.stalled = True
    refill.poll()
    assert refill.status() == "Buffering (refill target unavailable)."


def test_engine_poll_uses_refill_for_stream_without_changing_transport():
    from types import SimpleNamespace

    from quill.ui.audio.mpv_engine import MpvAudioEngine

    class FakeMpv(Client):
        def get_flag(self, name: str) -> bool:
            if name == "eof-reached":
                return False
            return super().get_flag(name)

        def command(self, *args: str) -> None:
            self.commands.append(args)

        def set_str(self, name: str, value: str) -> int:
            if name == "pause":
                self.paused = value == "yes"
                return 0
            return super().set_str(name, value)

    client = FakeMpv()
    client.commands = []
    player = MpvAudioEngine.__new__(MpvAudioEngine)
    player._mpv = client
    player._refill = AdaptiveRefill(client)
    player._terminated = False
    player._timer = SimpleNamespace(Start=lambda _interval: None)
    player._on_error = lambda _message: None
    assert player.load("https://example.invalid/podcast.mp3")
    player._loaded = True
    player.play()
    player._on_poll(None)
    client.stalled = True
    player._on_poll(None)
    assert player.refill_status() == "Buffering: 3-second refill target."
    assert client.commands == [("loadfile", "https://example.invalid/podcast.mp3", "replace")]
    player.pause()
    assert player.refill_status() == ""
    assert player.load("downloaded.mp3")
    assert player.refill_status() == ""
    assert client.targets == ["1.0", "3.0", "1.0"]


def test_local_sound_enhancements_relay_is_not_a_network_underrun():
    client = Client()
    refill = AdaptiveRefill(client)
    refill.open("http://127.0.0.1:45671/token/enhanced.mp3")
    refill.poll()
    client.stalled = True
    refill.poll()
    assert client.targets == []
    assert refill.status() == ""
