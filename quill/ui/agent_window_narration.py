"""How much a task window says aloud, and Turn Status (#2607).

Mixed into :class:`~quill.ui.agent_window.AgentWindow`, and so into every
document, app and project task window.

* **Spoken progress** (Alt+G): Outcomes, Steps or Quiet, the family's one
  ``agent_narration`` setting (:mod:`quill.core.ai.agent_narration`). Changing
  it here changes it for every task in this app, takes effect in the turn
  that is running, and is saved. The choice is a ``wx.Choice``: the reader
  says the new value, so the window says nothing (GATE-13).
* **Turn Status** (no access key; the app's own chord for it works here when it is
  a plain one, which QUILL's leader chord is not): one sentence
  on whether the task is working, waiting for you, done or stopped, said only
  when asked for. It is built from what the window knows; a fact it does not
  have is left out.
* **Repeat Last Result** (F9 here as in the editor) says the last result
  again. Every turn's outcome is recorded in the app's Activity log, spoken
  or not, so the key repeats it in Quiet too.

The keys an editor gives the insight commands work inside the task window as
well (:meth:`_bind_insight_keys`): a person does not have to leave the task to
ask about it.

Everything spoken goes through ``hooks.announce``, so it is brailled too
(GATE-BRAILLE).
"""

from __future__ import annotations

from typing import Any

from quill.core.ai import activity_stream as streams
from quill.core.ai import agent_narration as narration
from quill.ui.agent_presenting_output import presenting

__all__ = ["AgentWindowNarrationMixin", "mode_for", "set_mode"]

_PAD = 8


class AgentWindowNarrationMixin:
    """The Spoken progress choice, Turn Status, and the turn's speech budget."""

    _hooks: Any
    _speech_budget: Any

    # -- the mode ------------------------------------------------------------------ #

    def _narration_mode(self) -> str:
        """The app's mode, or the default for a window built without an app half."""
        from quill.ui.agent_guided_host import guided_selected

        if guided_selected(self):
            return narration.OUTCOMES
        read = getattr(getattr(self._hooks, "insight", None), "narration", None)
        try:
            return narration.normalize_mode(read()) if callable(read) else narration.DEFAULT_MODE
        except Exception:  # noqa: BLE001 - an unreadable setting is the default
            return narration.DEFAULT_MODE

    def _new_budget(self) -> narration.NarrationBudget:
        """One turn's speech budget, in the mode chosen now."""
        return narration.NarrationBudget(self._narration_mode())

    def _outcome_words(self, summary: str, outcome: Any) -> str:
        """The closing summary as the mode allows it: a failure or a count always."""
        failed = bool(getattr(outcome, "error", "")) or getattr(outcome, "status", "") == "paused"
        counts = bool(getattr(outcome, "changes", ()) or getattr(outcome, "declined", 0))
        return self._speech_budget.outcome(summary, failed=failed, counts=counts) or ""

    def edit_applied(self, sentence: str) -> None:
        """An edit was written: its size goes in the outline, and is said in Steps."""
        if not self:
            return
        self._stream_add(streams.CHANGED_FILE, sentence)  # type: ignore[attr-defined]
        said = self._speech_budget.step(sentence)
        if said:
            self._tell(said)  # type: ignore[attr-defined]

    def _say_result(self, sentence: str, ok: bool) -> bool:
        """A finished command: a failure once in every mode, a pass in Steps."""
        budget = self._speech_budget
        said = budget.step(sentence) if ok else budget.problem(sentence)
        if said:
            self._tell(said)  # type: ignore[attr-defined]
        from quill.core.ai import agent_cues

        self._count_command()  # type: ignore[attr-defined]  # the usage line (#2564)
        event = agent_cues.COMMAND_PASSED if ok else agent_cues.COMMAND_FAILED
        self._agent_cue(event)  # type: ignore[attr-defined]
        return bool(said)

    def _log_result(self, summary: str, *, failed: bool) -> None:
        """Keep the outcome where Repeat Last Result finds it, spoken or not."""
        from quill.core import activity

        if not summary.strip():
            return
        activity.LOG.record(
            activity.ActionResult(
                action="AI task",
                object_name=str(self.GetTitle()),  # type: ignore[attr-defined]
                outcome=activity.FAILED if failed else activity.COMPLETED,
                summary=summary.strip(),
            )
        )

    # -- the controls ---------------------------------------------------------------- #

    def _add_narration_controls(self, panel: Any, row: Any) -> None:
        import wx

        from quill.ui.accessible_names import set_accessible_name

        # No access key: every letter of it is claimed in this window (GATE-14).
        self.status_button = wx.Button(panel, label="Turn Status")
        self.status_button.SetHelpText(
            "Says in one sentence whether this task is working, waiting for you, "
            "finished or stopped, and its last step. Nothing is said until you ask."
        )
        self.status_button.Bind(wx.EVT_BUTTON, lambda _e: self.say_turn_status())
        row.Add(self.status_button, 0, wx.RIGHT, _PAD)
        label = self._narration_label = wx.StaticText(panel, label="Spoken pro&gress")
        self.narration_choice = wx.Choice(
            panel, choices=[narration.NARRATION_LABELS[mode] for mode in narration.MODES]
        )
        set_accessible_name(self.narration_choice, "Spoken progress")
        self.narration_choice.SetHelpText(narration.NARRATION_HELP)  # one sentence, family-wide
        self.narration_choice.SetSelection(narration.MODES.index(self._narration_mode()))
        self.narration_choice.Bind(wx.EVT_CHOICE, self._on_narration_choice)
        row.Add(label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, _PAD)
        row.Add(self.narration_choice, 0, wx.RIGHT, _PAD)

    def _on_narration_choice(self, _event: Any) -> None:
        index = self.narration_choice.GetSelection()
        if 0 <= index < len(narration.MODES):
            self.set_narration(narration.MODES[index])

    def set_narration(self, mode: str) -> None:
        """Choose the mode: now, for the turn running, and saved for the app."""
        mode = narration.normalize_mode(mode)
        self._speech_budget.mode = mode
        save = getattr(getattr(self._hooks, "insight", None), "set_narration", None)
        if callable(save):
            save(mode)

    def say_turn_status(self) -> None:
        """Turn Status: said because it was asked for, never by itself."""
        self._hooks.announce(self.turn_status())  # type: ignore[attr-defined]

    def repeat_last(self) -> None:
        """Repeat Last Result, from inside the task window."""
        if presenting(self):
            self._hooks.announce("Exit Presenting before replaying the earlier task result.")
            return
        repeat = getattr(getattr(self._hooks, "insight", None), "repeat_last", None)
        if callable(repeat):
            repeat()
            return
        from quill.ui.agent_window_insight import NO_INSIGHT

        self._hooks.announce(NO_INSIGHT)

    # -- the editor's keys, here too --------------------------------------------------- #

    def _insight_key_routes(self) -> list[tuple[str, Any]]:
        """``(command id, handler)``: the insight commands that mean this task here."""
        return [
            ("tools.ai_turn_status", self.say_turn_status),
            ("tools.ai_what_shapes", self.show_loaded),  # type: ignore[attr-defined]
            ("tools.ai_agent_activity", self.show_activity),  # type: ignore[attr-defined]
            (
                "tools.ai_answer_waiting",
                lambda: self.show_activity("waiting"),  # type: ignore[attr-defined]
            ),
            ("app.repeat_last_result", self.repeat_last),
        ]

    def _bind_insight_keys(self) -> None:
        """Give this window the chords the app binds those commands to."""
        import wx

        chord_for = getattr(getattr(self._hooks, "insight", None), "chord_for", None)
        if not callable(chord_for):
            return
        entries = []
        self._insight_key_ids: list[Any] = []  # kept: a dropped reference frees the id
        for command_id, handler in self._insight_key_routes():
            entry = wx.AcceleratorEntry()
            chord = str(chord_for(command_id) or "")
            # A leader chord ("Ctrl+Shift+Grave, Shift+W") is two key presses;
            # an accelerator holds one, and FromString logs a wx warning for it.
            if not chord or "," in chord or not entry.FromString(chord):
                continue
            if entry.GetFlags() == wx.ACCEL_ALT:
                continue  # an Alt+letter rebind would swallow one of this window's access keys
            key_id = wx.NewIdRef()
            self._insight_key_ids.append(key_id)
            entry.Set(entry.GetFlags(), entry.GetKeyCode(), key_id)
            entries.append(entry)
            self.Bind(wx.EVT_MENU, lambda _e, run=handler: run(), id=key_id)  # type: ignore[attr-defined]
        if entries:
            self.SetAcceleratorTable(wx.AcceleratorTable(entries))  # type: ignore[attr-defined]


# -- where the mode is kept ------------------------------------------------------------ #


def _app_name(ai_host: Any) -> str:
    for name in ("ai_agent_name", "_app_sounds_name"):
        value = str(getattr(ai_host, name, "") or "").strip()
        if value:
            return value
    return "QUILL"


def mode_for(ai_host: Any) -> str:
    """This app's mode: its settings field where it has one, else its row in the store."""
    settings = getattr(ai_host, "settings", None)
    if settings is not None and hasattr(settings, narration.SETTING):
        return narration.normalize_mode(getattr(settings, narration.SETTING))
    try:
        from quill.core.paths import app_data_dir

        return narration.load_mode(app_data_dir(), _app_name(ai_host))
    except Exception:  # noqa: BLE001 - an unreadable store is the default
        return narration.DEFAULT_MODE


def set_mode(ai_host: Any, mode: str) -> None:
    """Store *mode* where :func:`mode_for` reads it."""
    value = narration.normalize_mode(mode)
    settings = getattr(ai_host, "settings", None)
    if settings is not None and hasattr(settings, narration.SETTING):
        setattr(settings, narration.SETTING, value)
        save = getattr(ai_host, "save_settings", None)
        if callable(save):
            save()
            return
    from quill.core.paths import app_data_dir

    narration.save_mode(app_data_dir(), _app_name(ai_host), value)
