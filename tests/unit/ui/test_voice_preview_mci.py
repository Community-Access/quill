"""Fake MCI devices; never open the system audio output."""

import pytest

from quill.core.read_aloud import ReadAloudUnavailableError
from quill.ui.voice_preview_playback import play_mci_preview


@pytest.mark.parametrize("failure", ["open", "play", "status"])
def test_mci_preview_reports_failing_step_and_closes_only_what_opened(tmp_path, failure):
    commands = []

    def send(command):
        commands.append(command)
        if command.startswith(failure + " "):
            return 42, ""
        return 0, "playing"

    with pytest.raises(ReadAloudUnavailableError, match="MCI 42"):
        play_mci_preview(tmp_path / "voice.mp3", lambda: True, send=send)
    assert sum(c.startswith("close ") for c in commands) == int(failure != "open")
    if failure != "open":
        assert commands[-1] == "close " + commands[0].rsplit(" ", 1)[1]


def test_superseded_preview_closes_its_own_alias_after_new_preview(tmp_path):
    commands = []
    old = True

    def send(command):
        commands.append(command)
        state = "playing" if "status" in command and old else "stopped"
        return 0, state

    def switch(_seconds):
        nonlocal old
        old = False
        play_mci_preview(tmp_path / "new.wav", lambda: True, send=send)

    play_mci_preview(tmp_path / "old.mp3", lambda: old, send=send, sleep=switch)
    opens = [c for c in commands if c.startswith("open ")]
    old_alias, new_alias = [c.rsplit(" ", 1)[1] for c in opens]
    assert "type mpegvideo" in opens[0] and "type waveaudio" in opens[1]
    assert old_alias != new_alias
    assert [c for c in commands if c.startswith("close ")] == [
        f"close {new_alias}",
        f"close {old_alias}",
    ]


def test_superseded_preview_does_not_open_a_device(tmp_path):
    def send(_command):
        pytest.fail("The superseded preview must not touch MCI")

    play_mci_preview(tmp_path / "old.wav", lambda: False, send=send)
