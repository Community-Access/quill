"""Send to Read Aloud starts the requested file instead of toggling old playback."""

from types import SimpleNamespace

from quill.ui.main_frame_read_aloud import ReadAloudMixin


class _Engine:
    def __init__(self, state: str = "playing") -> None:
        self.state = state
        self.cursor = 0
        self.starts: list[tuple[str, int]] = []
        self.stopped = 0
        self.paused = 0

    def stop(self) -> None:
        self.stopped += 1
        self.state = "idle"

    def pause(self) -> None:
        self.paused += 1
        self.state = "paused"

    def start(self, text: str, cursor: int, *_args, **_kwargs) -> None:
        self.starts.append((text, cursor))
        self.state = "playing"


class _Editor:
    def __init__(self, text: str, start: int) -> None:
        self.text = text
        self.start = start

    def GetValue(self) -> str:
        return self.text

    def GetSelection(self) -> tuple[int, int]:
        return self.start, self.start

    def GetInsertionPoint(self) -> int:
        return self.start


class _Host(ReadAloudMixin):
    def __init__(self, text: str, cursor: int, state: str = "playing") -> None:
        self.editor = _Editor(text, cursor)
        self._read_aloud = _Engine(state)
        self.settings = SimpleNamespace(
            read_aloud_engine="sapi5",
            read_aloud_voice="Default",
            read_aloud_rate=0,
            read_aloud_volume=100,
            read_aloud_pitch=0,
            read_aloud_dectalk_executable="",
            read_aloud_dectalk_voice="",
            read_aloud_dectalk_rate=0,
            read_aloud_dectalk_dictionary="",
            read_aloud_piper_model="",
            read_aloud_kokoro_voice="",
            read_aloud_kokoro_speed=1.0,
            read_aloud_phonon_voice="",
            read_aloud_phonon_speed=1.0,
            read_aloud_espeak_executable="",
            read_aloud_espeak_voice="",
            read_aloud_espeak_rate=0,
            read_aloud_macos_voice="",
            read_aloud_macos_rate=175,
            read_aloud_sentence_pause_ms=0,
            announce_punctuation_level="some",
        )
        self._wx = SimpleNamespace(CallAfter=lambda callback, *args: callback(*args))
        self.status: list[str] = []

    def _elevenlabs_read_aloud_params(self, _engine: str):
        return None, "", ""

    def _set_status(self, text: str) -> None:
        self.status.append(text)

    def _active_read_aloud_pronunciations(self, _engine: str):
        return []

    def _on_read_aloud_progress(self, *_args) -> None:
        pass

    def _on_read_aloud_state_change(self, *_args) -> None:
        pass

    def _on_read_aloud_error(self, *_args) -> None:
        pass


def test_force_start_stops_old_playback_and_starts_the_requested_text() -> None:
    host = _Host("new file text", 7, state="playing")
    host.toggle_read_aloud(force_start=True)
    assert host._read_aloud.stopped == 1
    assert host._read_aloud.paused == 0
    assert host._read_aloud.starts == [("new file text", 7)]


def test_normal_toggle_still_pauses_playing_speech() -> None:
    host = _Host("current file", 2, state="playing")
    host.toggle_read_aloud()
    assert host._read_aloud.paused == 1
    assert host._read_aloud.starts == []
