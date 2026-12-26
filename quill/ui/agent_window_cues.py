"""The sounds a task window makes: nine named events, through one gate (#2587).

Mixed into :class:`~quill.ui.agent_window.AgentWindow`, and so into every
document, app and project task window. A window does not choose a sound: it
posts a named event (:mod:`quill.core.ai.agent_cues`) at the moment it records
that event in its outline, and this mixin

* asks the flood gate (:class:`quill.core.sound_flood.CueGate`) whether it
  plays now, waits or is dropped: at most one cue each 0.2 seconds, no event
  twice within a second, and a cue that needs the person first;
* plays the clip of the sound-scheme event it borrows, through the app's own
  cue player, so the person's sound settings, volume and per-event switches
  all apply.

A cue never replaces words: what a cue marks is also in the outline, and a
failure is still spoken and brailled by the announcement path. Nothing loops
while a task thinks.
"""

from __future__ import annotations

from typing import Any

from quill.core.ai import agent_cues
from quill.core.sound_flood import CueGate

__all__ = ["AgentWindowCuesMixin"]

#: Extra milliseconds on the release timer, so the gap has passed when it fires.
_SLACK_MS = 20


class AgentWindowCuesMixin:
    """Posting an agent event, and releasing the cues that had to wait."""

    _hooks: Any

    def _cue_gate(self) -> CueGate:
        gate = self.__dict__.get("_agent_cue_gate")
        if gate is None:
            gate = self.__dict__["_agent_cue_gate"] = CueGate(agent_cues.PRIORITY)
        return gate

    def _cue_player(self) -> Any:
        """The app's cue player: a project's hook, else the app half's."""
        play = getattr(getattr(self, "_project_hooks", None), "cue", None)
        if not callable(play):
            play = getattr(getattr(self._hooks, "insight", None), "cue", None)
        return play if callable(play) else None

    def _agent_cue(self, event: str) -> None:
        """Post *event*: it plays now, waits its turn, or is dropped as a repeat."""
        if not agent_cues.clip_for(event) or self._cue_player() is None:
            return  # an event with no clip, or no player, takes no place in the queue
        gate = self._cue_gate()
        self._play_agent_cue(gate.offer(event))
        self._schedule_cues()

    def _play_agent_cue(self, event: str | None) -> None:
        settings = getattr(getattr(self._hooks, "voice", None), "settings", None)
        if getattr(settings, "agent_signal_mode", "inherit") in ("speech", "silent"):
            return  # words and required warnings still travel through the normal path
        clip = agent_cues.clip_for(event) if event else ""
        cue = self._cue_player()
        if not clip or cue is None:
            return
        try:
            cue(clip)
        except Exception:  # noqa: BLE001 - a missing sound is never worth a failure
            pass

    def _schedule_cues(self) -> None:
        wait = self._cue_gate().wait_seconds()
        if wait is None or self.__dict__.get("_agent_cue_timer"):
            return
        import wx

        self.__dict__["_agent_cue_timer"] = True
        wx.CallLater(int(wait * 1000) + _SLACK_MS, self._release_cues)

    def _release_cues(self) -> None:
        self.__dict__["_agent_cue_timer"] = False
        if not self:
            return
        self._play_agent_cue(self._cue_gate().due())
        self._schedule_cues()

    def _forget_cues(self) -> None:
        """Stop: nothing that was waiting to play is played afterwards."""
        self._cue_gate().reset()
