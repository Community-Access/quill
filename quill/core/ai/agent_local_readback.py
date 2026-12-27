"""Actual installed local system readback and single announcement delivery."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from threading import Thread

from quill.core import read_aloud
from quill.core.ai.agent_local_playback import AgentLocalPlaybackController
from quill.core.ai.agent_local_voice_runtime import (
    installed_agent_voices,
    playback_arguments,
)
from quill.core.ai.agent_local_voice_runtime import (
    installed_system_voices as installed_system_voices,
)
from quill.core.ai.agent_preferences import read_local_voices
from quill.core.ai.agent_voice_reply import AgentVoiceChoices, LocalVoice, plan_agent_reply
from quill.core.announce.service import AnnouncementService
from quill.core.settings import Settings
from quill.core.transcription_settings import EditorDictationSettings
from quill.core.windows_dictation.local_recognizer import Poster


def choices_from(settings: EditorDictationSettings) -> AgentVoiceChoices:
    raw = read_local_voices(settings.agent_local_voice_choices)
    default = raw.get("default")
    return AgentVoiceChoices(
        enabled=settings.agent_voice_output_enabled,
        default=LocalVoice(**default) if default is not None else None,
        by_engine={key: LocalVoice(**value) for key, value in raw.get("by_engine", {}).items()},
        by_role={key: LocalVoice(**value) for key, value in raw.get("by_role", {}).items()},
    )


class AgentLocalReadback:
    def __init__(
        self,
        *,
        announcements: AnnouncementService,
        post: Poster,
        status: Callable[[str], None],
        catalog: Callable[[], Mapping[str, Sequence[read_aloud.VoiceOption]]] | None = None,
        factory: Callable[[], read_aloud.ReadAloudController] = AgentLocalPlaybackController,
    ) -> None:
        self._announcements = announcements
        self._post = post
        self._status = status
        self._catalog = catalog
        self._factory = factory
        self._controller: read_aloud.ReadAloudController | None = None
        self._generation = 0
        self._reason = ""
        self._draining: list[Thread] = []
        self.output_allowed: Callable[[], bool] = lambda: True

    def _allowed(self) -> bool:
        try:
            return self.output_allowed()
        except Exception:  # noqa: BLE001 - a stale or failed privacy guard is closed
            return False

    def _notice(self, reason: str) -> None:
        if reason and reason != self._reason:
            self._status(reason)
        self._reason = reason

    def deliver(
        self,
        text: str,
        settings: EditorDictationSettings,
        *,
        agent_engine: str,
        role: str = "",
        conversation_mode: bool = False,
        announce_default: bool = True,
        fallback_announce: Callable[[str], None] | None = None,
        fallback_text: str = "",
        on_complete: Callable[[bool], None] | None = None,
    ) -> bool:
        self.stop()
        if not self._allowed():
            return False
        choices = choices_from(settings)
        if not self.ready_to_listen():
            self._notice(
                "Previous local readback is still finishing. Review the answer in the conversation."
            )
            return False
        available: Mapping[str, Sequence[read_aloud.VoiceOption]] = {}
        if choices.enabled or conversation_mode:
            try:
                available = (
                    self._catalog()
                    if self._catalog is not None
                    else installed_agent_voices(settings)
                )
            except Exception:  # noqa: BLE001
                pass
        if not self._allowed():
            return False
        plan = plan_agent_reply(
            text,
            Settings(),
            choices,
            available,
            agent_engine=agent_engine,
            role=role,
            conversation_mode=conversation_mode,
            announce_default=announce_default,
        )
        reason = plan.reply.fallback_reason
        preferred = (
            choices.by_role.get(role) or choices.by_engine.get(agent_engine) or choices.default
        )
        if plan.voice is not None and preferred is not None and plan.voice != preferred:
            self._notice(
                "The preferred local voice is unavailable; using an installed local voice."
            )

        self._notice(reason)

        def fallback_read(message: str) -> None:
            if fallback_announce is not None and self._allowed():
                fallback_announce(fallback_text or message)

        if not self._allowed():
            return False
        if plan.voice is None:
            if announce_default and plan.announcement is not None:
                if fallback_announce is None:
                    self._announcements.announce(plan.announcement)
                else:
                    fallback_read(plan.announcement.text)
            return False
        generation = self._generation

        def failed() -> None:
            if generation == self._generation:
                self._notice(
                    "Local readback failed. Review the complete answer in the conversation."
                )

        terminal_error = False

        def settled(success: bool) -> None:
            if (
                generation != self._generation
                or self._controller is not controller
                or not self._allowed()
            ):
                return
            success = success and not terminal_error
            if not success:
                failed()
            self._controller = None
            if on_complete is not None:
                on_complete(success)

        def changed(state: str) -> None:
            nonlocal terminal_error
            terminal_error = terminal_error or state == "error"
            if state not in ("idle", "error"):
                return
            if on_complete is None:
                if state == "error":
                    self._post(failed)
                return
            worker = getattr(controller, "_thread", None)

            def drained() -> None:
                if isinstance(worker, Thread) and worker.is_alive():
                    worker.join()
                self._post(settled, state == "idle")

            # The callback can occur inside the actual playback worker. Re-arm
            # only after that worker has exited, never merely on its idle event.
            Thread(target=drained, daemon=True, name="quill-voice-drain").start()

        controller: read_aloud.ReadAloudController | None = None
        try:
            controller = self._factory()
            arguments = playback_arguments(plan.voice, settings)
            if not self._allowed():
                self._stop_controller(controller)
                return False
            self._controller = controller
            controller.start(
                plan.reply.spoken_text,
                0,
                plan.voice.voice_id,
                on_state_change=changed,
                **arguments,
            )
            if not self._allowed():
                # A transition may have stopped/cleared this controller
                # reentrantly during start, before its worker was created.
                if self._controller is controller:
                    self.stop()
                else:
                    self._stop_controller(controller)
                return False
        except Exception:  # noqa: BLE001
            if controller is not None and self._controller is not controller:
                self._stop_controller(controller)
            self.stop()
            if not self._allowed():
                return False
            self._notice("Local readback is unavailable; using the screen reader.")
            fallback = plan_agent_reply(
                text,
                Settings(),
                AgentVoiceChoices(),
                {},
                agent_engine=agent_engine,
                announce_default=announce_default,
            )
            if fallback.announcement is not None and self._allowed():
                if fallback_announce is None:
                    self._announcements.announce(fallback.announcement)
                else:
                    fallback_read(fallback.announcement.text)
            return False
        if plan.announcement is not None and self._allowed():
            self._announcements.announce(plan.announcement)
        return self._allowed()

    def stop(self) -> None:
        self._generation += 1
        controller, self._controller = self._controller, None
        if controller is not None:
            self._stop_controller(controller)

    def _stop_controller(self, controller: read_aloud.ReadAloudController) -> None:
        worker = getattr(controller, "_thread", None)
        try:
            controller.stop()
        finally:
            if isinstance(worker, Thread) and worker.is_alive() and worker not in self._draining:
                self._draining.append(worker)

    def ready_to_listen(self) -> bool:
        self._draining = [worker for worker in self._draining if worker.is_alive()]
        return self._controller is None and not self._draining
