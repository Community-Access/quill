"""Explicit installed local voice sample preview. No mic, provider or automatic audio."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Literal, Protocol

from quill.core import read_aloud
from quill.core.ai.agent_local_playback import (
    AgentLocalPlaybackController,
    local_audio_stack_available,
)
from quill.core.ai.agent_local_readback import choices_from
from quill.core.ai.agent_local_voice_runtime import installed_agent_voices, playback_arguments
from quill.core.ai.agent_voice_reply import LocalVoice, choose_local_voice
from quill.core.transcription_settings import EditorDictationSettings

PreviewState = Literal["playing", "finished", "unavailable", "failed"]
SystemEngine = Literal["sapi5", "macos"]


class SamplePreview(Protocol):
    def play(self, text: str, report: Callable[[PreviewState], None]) -> None: ...
    def stop(self) -> None: ...


class LocalVoiceSamplePreview:
    def __init__(
        self,
        resolve: Callable[[], LocalVoice | None],
        settings: EditorDictationSettings,
        *,
        controller_factory: Callable[
            [], read_aloud.ReadAloudController
        ] = AgentLocalPlaybackController,
    ) -> None:
        self._resolve = resolve
        self._settings = settings
        self._factory = controller_factory
        self._controller: read_aloud.ReadAloudController | None = None
        self._generation = 0

    def play(self, text: str, report: Callable[[PreviewState], None]) -> None:
        self.stop()
        generation = self._generation
        last: PreviewState | None = None

        def signal(state: PreviewState) -> None:
            nonlocal last
            if generation == self._generation and last != state:
                last = state
                report(state)

        def changed(state: str) -> None:
            if state in ("playing", "speaking"):
                signal("playing")
            elif state == "idle":
                signal("finished")
            elif state == "error":
                signal("failed")

        try:
            voice = self._resolve()
            if voice is None:
                signal("unavailable")
                return
            player = self._factory()
            self._controller = player
            signal("playing")
            player.start(
                text,
                0,
                voice.voice_id,
                on_state_change=changed,
                **playback_arguments(voice, self._settings),
            )
        except Exception:  # noqa: BLE001
            signal("failed")
            self.stop()

    def stop(self) -> None:
        self._generation += 1
        player, self._controller = self._controller, None
        if player is not None:
            try:
                player.stop()
            except Exception:  # noqa: BLE001
                pass


class SystemVoicePreview(LocalVoiceSamplePreview):
    """Compatibility preview for callers that explicitly want a system voice."""

    def __init__(
        self,
        engine: SystemEngine,
        catalog: Callable[[], Sequence[read_aloud.VoiceOption]],
        *,
        controller_factory: Callable[
            [], read_aloud.ReadAloudController
        ] = AgentLocalPlaybackController,
    ) -> None:
        if engine not in ("sapi5", "macos"):
            raise ValueError("Only installed local system voices can preview.")

        def resolve() -> LocalVoice | None:
            voices = tuple(row for row in catalog() if row.installed and row.id)
            voice = next((row for row in voices if row.language == "en"), None)
            if voice is None and voices:
                voice = voices[0]
            return LocalVoice(engine, voice.id) if voice is not None else None

        super().__init__(resolve, EditorDictationSettings(), controller_factory=controller_factory)


def available_agent_preview(
    settings: EditorDictationSettings,
    *,
    controller_factory: Callable[[], read_aloud.ReadAloudController] = AgentLocalPlaybackController,
) -> SamplePreview | None:
    """The same installed local voice policy as an agent reply; play only on demand."""
    if not installed_agent_voices(settings):
        return None

    def resolve() -> LocalVoice | None:
        return choose_local_voice(
            choices_from(settings), installed_agent_voices(settings), agent_engine="", role="agent"
        )

    return LocalVoiceSamplePreview(resolve, settings, controller_factory=controller_factory)


def available_system_preview() -> SamplePreview | None:
    if not local_audio_stack_available():
        return None
    if read_aloud.sapi5_available():
        return SystemVoicePreview("sapi5", read_aloud.list_voices)
    if read_aloud.macos_say_available():
        return SystemVoicePreview("macos", read_aloud.list_macos_voices)
    return None
