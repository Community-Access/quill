"""QUILL Transcribe's dictation: the shared controller, locked to one field.

Everything that hears and writes is QUILL's shared dictation
(:mod:`quill.core.windows_dictation`): the same controller, engines, words,
punctuation and commands as both editors. What this mixin
adds is QUILL Transcribe's promise:

* **The field you started in.** The document port is the shared
  :func:`~quill.ui.windows_dictation_external.locked_external_document`. If
  the focus moves, dictation
  pauses and holds the words until you resume
  (:mod:`~quill.core.windows_dictation.target_hold`); Resume, Resume in This
  Field and Discard Held Words are :mod:`quill.ui.dictation_field_hold`'s.
* **Never into a listed program.** The never-type list
  (``windows_dictation_never_type``, :mod:`quill.core.windows_dictation.never_type`)
  is checked at every start, as the password field is.
* **Where the speech goes.** With a cloud engine, the state line and the tray
  name end "Speech goes to OpenAI." (:func:`~quill.core.windows_dictation.engines.cloud_line`).
* **The model you chose.** :func:`quill.core.transcribe.models.start_problem`
  is asked before the microphone opens, and a downloaded model that will not
  load stops the start instead of quietly giving way to another
  (:class:`_ChosenModelOnly`). Using the built-in model for one session is a
  separate command, said out loud.
* **One owner.** QUILL Transcribe holds the Dictate Anywhere owner lock
  (:mod:`quill.core.dictation_owner`) while it runs.
* **Starting from the tray** arms dictation: it begins in the next program you
  return to (:mod:`quill.core.transcribe.arming`).
* **Holding the key, the wake phrase, braille and Dictation Status** (D-9,
  D-6) are :mod:`quill.apps.transcribe_talk`'s.

Refused in Safe Mode, which exists to touch nothing.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import wx

from quill.apps.transcribe_insert_voice import TranscribeInsertVoiceMixin
from quill.apps.transcribe_talk import TranscribeTalkMixin
from quill.core.sound_events import SoundEvent
from quill.ui.dictation_field_hold import FieldHoldMixin
from quill.ui.windows_dictation_external import PAUSE_ADVICE, WRITE_FAILURE

__all__ = ["PAUSE_ADVICE", "WRITE_FAILURE", "TranscribeDictationMixin"]

_CUES = {
    "on": SoundEvent.WINDOWS_DICTATION_ON,
    "phrase": SoundEvent.WINDOWS_DICTATION_PHRASE,
    "off": SoundEvent.WINDOWS_DICTATION_OFF,
    "error": SoundEvent.WINDOWS_DICTATION_ERROR,
    "working": SoundEvent.WINDOWS_DICTATION_WORKING,
    "command_on": SoundEvent.WINDOWS_DICTATION_COMMAND_ON,
    "command_off": SoundEvent.WINDOWS_DICTATION_COMMAND_OFF,
}
_READ_BACK_DELAY_MS = 250


class _Feedback:
    """The feedback port: QUILL Transcribe's speech, its window, the earcons."""

    def __init__(self, host: Any) -> None:
        self._host = host

    def has_cue(self, moment: Any) -> bool:
        from quill.ui.sound_manager import has_sound_for

        return bool(has_sound_for(_CUES[str(moment)]))

    def cue(self, moment: Any) -> None:
        from quill.ui.sound_manager import post_sound

        post_sound(_CUES[str(moment)])

    def say(self, text: str) -> None:
        self._host._announce(text, force=True)

    def read_back(self, text: str) -> None:
        try:
            wx.CallLater(_READ_BACK_DELAY_MS, self.say, text)
        except Exception:  # noqa: BLE001 - no event loop (tests)
            self.say(text)

    def show(self, text: str) -> None:
        self._host._show_dictation_message(text)

    def preview(self, text: str) -> None:
        """The words heard so far: the status bar, and a braille display (D-6)."""
        self._host._set_status(f"Hearing: {text}" if text else "")
        if text:
            self._host._braille_dictation(f"Hearing: {text}")

    def say_quietly(self, text: str) -> None:
        """New preview words, only when the preview setting is "speak"."""
        self._host._announce(text)

    def state_changed(self, state: Any) -> None:
        self._host._dictation_state_changed()
        self._host._braille_state_change()
        self._host._voice_library_phrase()  # insert by voice: read when dictation starts

    def show_commands(self) -> None:
        """Said "what can I say" while dictating: a short spoken answer (D-7).
        The window would take the focus, and that pauses dictation."""
        self.say(self._host.spoken_commands_summary())

    def library(self) -> Any:
        """Snippets, abbreviations and clips by voice: insert only (D-8, IW-TXT-4)."""
        return self._host._voice_library()  # transcribe_insert_voice.py

    def review(self) -> Any:
        """Review Dictation (D-2): the window held words wait in before Insert."""
        return self._host._review_desk()

    def words_path(self) -> Any:
        """Where a learned correction is saved (D-21): the family's ``dictation.md``.
        No ``confirm_correction`` here: a window would take the focus from the
        field, so the offer is spoken and answered with "QUILL yes"."""
        from quill.core.speech.dictation_profile import default_profile_path

        return default_profile_path()

    def rescue(self) -> Any:
        """Where words not written are kept until delivered (D-5, rescue.py)."""
        return self._host._dictation_keep()

    def call_later(self, seconds: float, callback: Any) -> Any:
        """The working tick's clock (working_tick.py): stopped when the wait ends."""
        return wx.CallLater(int(seconds * 1000), callback)

    def set_speech_language(self, language: str) -> None:
        """ "Switch to Spanish" said aloud, or Ctrl+Shift+F11: kept, as in the editors."""
        self._host._save_speech_language(language)

    def set_dictation_profile(self, profile_id: str) -> None:
        """ "QUILL email mode" said aloud (D-23): kept, as the window would."""
        self._host._save_dictation_profile(profile_id)

    def phrase_written(self, text: str) -> None:
        """A phrase is in: the Practice window's recognition test may want it (D-25)."""
        written = getattr(self._host, "_practice_phrase_written", None)
        if callable(written):
            written(text)
        self._host._voice_library_phrase()  # an abbreviation added meanwhile is seen


class _ChosenModelOnly:
    """The recogniser the settings chose, and only that one.

    The shared local recogniser gives way to the built-in engine when a
    downloaded model will not load, and says so. QUILL Transcribe does not
    switch models on its own (spec 7.5), so a give-way stops the start here.
    """

    def __init__(self, inner: Any, engine: str) -> None:
        self._inner = inner
        self._engine = engine

    def start(self, microphone: str) -> None:
        from quill.core.transcribe.models import model_name
        from quill.core.windows_dictation.controller import DictationStartError

        self._inner.start(microphone)
        if str(getattr(self._inner, "fallback_notice", "") or ""):
            try:
                self._inner.stop()
            except Exception:  # noqa: BLE001 - it is being thrown away either way
                pass
            raise DictationStartError(
                f"{model_name(self._engine)} could not be loaded, so nothing is listening. "
                "Download it again in the Model Library, choose another model, or "
                "choose Use the Built-in Model This Time."
            )

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)


class TranscribeDictationMixin(TranscribeTalkMixin, FieldHoldMixin, TranscribeInsertVoiceMixin):
    """On ``QuillTranscribeFrame``: start, stop, pause and resume."""

    _settings: Any
    _data_dir: Any
    _safe_mode: bool
    frame: Any

    # -- preferences ---------------------------------------------------------- #

    def _dictation_settings_object(self) -> Any:
        from quill.core.transcribe.settings import TRANSCRIBE_DICTATION_DEFAULTS
        from quill.core.windows_dictation.anywhere import settings_from

        return settings_from({**TRANSCRIBE_DICTATION_DEFAULTS, **self._settings.dictation})

    def _dictation_preferences(self) -> Any:
        """The shared preferences, as Dictate Anywhere uses them, with this
        session's built-in-model choice if the person made one."""
        from quill.core.speech.dictation_profile import default_profile_path
        from quill.core.windows_dictation.preferences import DictationPreferences
        from quill.core.windows_dictation.profile import rewriter

        try:
            rewrite = rewriter(default_profile_path())
        except Exception:  # noqa: BLE001 - a broken word list never stops dictation
            rewrite = None
        preferences = DictationPreferences.from_settings(
            self._dictation_settings_object(), rewrite=rewrite
        )
        from quill.core.transcribe.parity import PREFERENCES_OFF

        # The documented subset (parity.py), empty since D-9: all the editors'.
        preferences = replace(preferences, **dict.fromkeys(PREFERENCES_OFF, False))
        from quill.core.windows_dictation.profile import with_repair_names

        preferences = with_repair_names(preferences, default_profile_path())  # D-20
        override = getattr(self, "_engine_override", "")
        return replace(preferences, engine=override) if override else preferences

    def chosen_engine(self) -> str:
        """The model the person chose (not this session's stand-in)."""
        return str(self._dictation_settings_object().windows_dictation_engine)

    def engine_in_use(self) -> str:
        return str(getattr(self, "_engine_override", "") or self.chosen_engine())

    # -- the controller ------------------------------------------------------- #

    def _controller(self) -> Any:
        controller = getattr(self, "_dictation", None)
        if controller is None:
            from quill.core.windows_dictation.controller import DictationController
            from quill.ui.windows_dictation_external import locked_external_document

            document = locked_external_document(
                preferences=self._dictation_preferences,
                never_type=self.never_type_list,
                app="QUILL Transcribe",
                key="start and stop key",
            )
            self._dictation_document = document  # its locked program (Dictation Status)
            controller = DictationController(
                recognizer=self._make_chosen_recognizer,
                document=document,
                feedback=_Feedback(self),
                preferences=self._dictation_preferences,
                microphone=self._microphone_gate(),
            )
            self._dictation = controller
        return controller

    def _make_chosen_recognizer(self, controller: Any, preferences: Any) -> Any:
        """It reports through the key gate: phrases said while the start and
        stop key is held wait until it comes up (transcribe_talk.py)."""
        from quill.ui.windows_dictation_commands import _make_recognizer

        gate = self._talk_gate(controller)
        return _ChosenModelOnly(_make_recognizer(gate, preferences), preferences.engine)

    def never_type_list(self) -> list[str]:
        """The programs dictation never types into (D-24), as saved."""
        return list(self._dictation_settings_object().windows_dictation_never_type)

    def dictation_active(self) -> bool:
        controller = getattr(self, "_dictation", None)
        return bool(controller is not None and controller.active)

    # -- FieldHoldMixin's hooks (quill/ui/dictation_field_hold.py) ------------- #

    def _held_controller(self) -> Any:
        return getattr(self, "_dictation", None)

    def _hold_refresh(self) -> None:
        self._dictation_state_changed()

    def _armed(self, what: str, text: str) -> None:
        if what == "insert":
            self._type_recent_phrase(text)  # type: ignore[attr-defined]
        elif what == "start":
            self.start_dictation()
        else:
            super()._armed(what, text)

    # -- the commands ----------------------------------------------------------- #

    def _refusal(self) -> str:
        """Why dictation cannot start at all right now, or ``""``."""
        if self._safe_mode:
            return "Safe Mode is on, so QUILL Transcribe does not listen."
        if not self._own_dictate_anywhere():
            from quill.core.dictation_owner import busy_sentence, current_owner

            # Only an older Quill Inkwell (before 2026-12-28) ever held it.
            return busy_sentence(current_owner(), asker="transcribe")
        busy = self._microphone_gate().busy()  # QUILL or QUILL Lite dictating (D-11)
        if busy:
            return busy
        from quill.core.transcribe.models import start_problem

        preferences = self._dictation_preferences()
        return start_problem(
            preferences.engine,
            preferences.speech_language,
            openai_consent=preferences.openai_consent,
            cloud_fields=preferences.cloud_fields,
            cloud_consent=preferences.cloud_consent,
        )

    def toggle_dictation(self) -> None:
        """The start and stop key, pressed in the field to dictate into. Held,
        it is followed until it comes up (hold-to-talk, transcribe_talk.py)."""
        if self._key_repeat():
            return  # Windows repeating a key that is being held
        self._command_after_start = False  # a plain start: no command armed
        if self._cancel_arming():
            return
        self._press_start_key(self._controller())  # finish() keeps the phrase being spoken

    def start_dictation(self) -> None:
        refusal = self._refusal()
        if refusal:
            self._command_after_start = False
            self._dictation_refused(refusal)
            return
        controller = self._controller()
        controller.start()
        if getattr(self, "_command_after_start", False) and controller.active:
            controller.command_key()  # Speak a Command started it: one command armed
        self._command_after_start = False

    # -- the Command Key and Speak a Command (D-1) ---------------------------- #

    def command_key_pressed(self) -> None:
        """The system-wide Command Key, pressed in the field to dictate into:
        the next thing said is a command (starting dictation if it is off);
        pressed again, command mode; in command mode, back to dictation."""
        if self._cancel_arming():
            return
        controller = self._controller()
        if controller.active:
            controller.command_key()
            return
        self._command_after_start = True
        self.start_dictation()

    def speak_a_command(self) -> None:
        """Next Phrase Is a Dictation Command, from QUILL Transcribe's window:
        while dictating, the same as the Command Key; otherwise dictation waits
        for the field you switch to, with one command armed."""
        if self.dictation_active():
            self._controller().command_key()
            return
        if self._cancel_arming():
            return
        refusal = self._refusal()
        if refusal:
            self._dictation_refused(refusal)
            return
        self._command_after_start = True
        self._arm_start()

    def stop_dictation(self) -> None:
        if self._cancel_arming():
            return
        controller = getattr(self, "_dictation", None)
        if controller is None or not controller.active:
            self._announce("Dictation is already off.")  # type: ignore[attr-defined]
            return
        controller.finish()

    def start_or_stop_from_here(self) -> None:
        """The tray menu and the window's button: stop, or arm a start."""
        self._command_after_start = False  # a plain start: no command armed
        if self._cancel_arming():
            return
        if self.dictation_active():
            self.stop_dictation()
            return
        refusal = self._refusal()
        if refusal:
            self._dictation_refused(refusal)
            return
        self._arm_start()

    def use_built_in_model_once(self) -> None:
        """Start this one session on the built-in model, on purpose."""
        from quill.core.transcribe.models import FALLBACK_ENGINE, model_name

        if self.dictation_active():
            self._announce("Stop dictation first; the model is chosen when it starts.")  # type: ignore[attr-defined]
            return
        if self.chosen_engine() == FALLBACK_ENGINE:
            self._announce(f"{model_name(FALLBACK_ENGINE)} is already your model.")  # type: ignore[attr-defined]
            return
        self._engine_override = FALLBACK_ENGINE
        self._announce(  # type: ignore[attr-defined]
            f"This session uses {model_name(FALLBACK_ENGINE)}, the built-in model. "
            f"Your chosen model is still {model_name(self.chosen_engine())}."
        )
        self.start_or_stop_from_here()

    def _dictation_refused(self, sentence: str) -> None:
        self._last_refusal = sentence
        self._show_dictation_message(sentence)
        self._announce(sentence, force=True, sound=SoundEvent.WINDOWS_DICTATION_ERROR)  # type: ignore[attr-defined]
        self._dictation_state_changed()

    # -- arming: the tray and the window ---------------------------------------- #

    def _arm_start(self) -> None:
        if not self._front_is_own_window():
            self.start_dictation()
            return
        self._arm(here=False)

    # -- one owner ---------------------------------------------------------- #

    def _own_dictate_anywhere(self) -> bool:
        """Hold the owner lock, taking it now if another holder has let go."""
        lock = getattr(self, "_owner_lock", None)
        if lock is None:
            from quill.core.dictation_owner import OwnerLock

            lock = OwnerLock("transcribe")
            self._owner_lock = lock
        return bool(lock.claim())

    def _answer_owner_requests(self) -> None:
        """Requests passed on by Quill Cast's and Quill Radio's Dictate Here
        (``start``, D-16) or an editor, answered as if our own key was pressed."""

        from quill.core.dictation_owner import take_requests

        if self._safe_mode or not self._own_dictate_anywhere():
            return
        for request in take_requests():
            if request.command == "toggle":
                self.toggle_dictation()
            elif request.command == "start" and not self.dictation_active():
                self._start_in_place(request.place, request.sender)
            elif request.command == "stop":
                self.stop_dictation()
            elif request.command == "show":
                self._restore_from_tray()  # type: ignore[attr-defined]

    def dictate_here_at_launch(self) -> None:
        """Started by Quill Cast's or Quill Radio's Dictate Here (D-16) with
        ``--dictate-here``: start in the field that has the focus, as a
        ``start`` request would. Not while this window is open -- then the
        focused field is ours (first run, or no tray) -- nor in Safe Mode."""
        if self._safe_mode or self.frame.IsShown() or not self._own_dictate_anywhere():
            return
        if not self.dictation_active():
            import sys

            from quill.core.windows_dictation.dictate_here import place_from_argv

            self._start_in_place(place_from_argv(sys.argv), "")

    def _start_in_place(self, place: Any, sender: str) -> None:
        """Start Dictate Here only in the field it was pressed in (FUX-07): if
        the focus has gone elsewhere while this was getting ready, say so and
        start nothing. A request that names no field starts as before."""
        from quill.core.windows_dictation.dictate_here import left_sentence, still_there
        from quill.ui.windows_dictation_external import focus_place

        now = focus_place()
        if not still_there(place, now):
            import logging

            # Numbers only (window, process, control window), never text: so a
            # refusal when nothing moved -- something of Transcribe's taking the
            # foreground on a cold launch -- can be told from a real move.
            logging.getLogger(__name__).info(
                "Dictate Here from %s not started: pressed in %s, now %s", sender, place, now
            )
            from quill.ui.outcome_report import keep_outcome

            refused = left_sentence()
            keep_outcome("Dictate Here", refused, failed=True)  # F9 and Activity find it
            self._announce(refused, force=True)  # type: ignore[attr-defined]
            return
        self.start_dictation()

    def _microphone_gate(self) -> Any:
        """The family's one microphone (D-11): held only while dictation listens,
        so QUILL and QUILL Lite can dictate while this waits in the tray."""
        gate = getattr(self, "_microphone", None)
        if gate is None:
            from quill.core.dictation_owner import MicrophoneLock

            gate = MicrophoneLock(
                "transcribe", key=lambda: str(self._settings.dictation_hotkey or "")
            )
            self._microphone = gate
        return gate

    def _release_dictate_anywhere(self) -> None:
        controller = getattr(self, "_dictation", None)
        if controller is not None:
            controller.shut_down()  # closes the recogniser, and lets go of the microphone
        gate = getattr(self, "_key_gate", None)
        if gate is not None:
            gate.drop()  # words said while the key was held, never written
        self._talk_hold().reset()
        self._cancel_arming(say=False)
        for name in ("_microphone", "_owner_lock"):
            lock = getattr(self, name, None)
            if lock is not None:
                lock.release()

    # -- the language (Ctrl+Shift+F11, the editors' chord) ----------------------- #

    def switch_dictation_language(self) -> None:
        """English to Spanish, or Spanish to English, from now on -- the editors'
        Switch Dictation Language, over QUILL Transcribe's own settings."""
        current = self._dictation_preferences().speech_language
        target = "en" if current == "es" else "es"
        controller = getattr(self, "_dictation", None)
        if controller is not None and controller.active:
            controller.switch_language(target)  # reopens the engine in that language
            return
        self._save_speech_language(target)
        self._announce("Español." if target == "es" else "English.")  # type: ignore[attr-defined]

    def _save_speech_language(self, language: str) -> None:
        """Keep the dictation language, and say if the chosen model cannot do it."""
        from quill.core.windows_dictation.engines import language_model_problem

        language = "es" if language == "es" else "en"
        self._set_dictation_field("windows_dictation_speech_language", language)  # type: ignore[attr-defined]
        label = "Spanish" if language == "es" else "English"
        self._set_status(f"Dictation language: {label}")  # type: ignore[attr-defined]
        problem = language_model_problem(self.chosen_engine(), language)
        if problem:
            self._announce(problem)  # type: ignore[attr-defined]

    # -- what the window shows ------------------------------------------------- #

    def dictation_state_word(self) -> str:
        """Ready, Listening, Paused, Waiting for a field, Off (Safe Mode); and
        while a cloud engine has the speech, "Speech goes to OpenAI." after it."""
        state = self._dictation_state_only()
        controller = getattr(self, "_dictation", None)
        if controller is not None and controller.active:
            from quill.core.windows_dictation.engines import cloud_line

            line = cloud_line(self.engine_in_use())
            if line:
                return f"{state}. {line}"
        return state

    def _dictation_state_only(self) -> str:
        from quill.core.windows_dictation.ports import DictationState

        if self._safe_mode:
            return "Off (Safe Mode)"
        if self.dictation_armed():
            return "Waiting for you to switch to a field"
        controller = getattr(self, "_dictation", None)
        if controller is None:
            return "Ready"
        if controller.standing_by:
            return "Listening for your wake phrase"  # D-9: the microphone is open
        state = controller.state
        if controller.paused_for_target:
            held = controller.held_count
            return f"Paused, {held} phrase{'s' if held != 1 else ''} held"
        if state is DictationState.PAUSED:
            return "Paused, waiting for the microphone"
        if state is DictationState.STARTING:
            return "Starting"
        if controller.active and controller.command_mode_text:
            return str(controller.command_mode_text)  # "Command mode" (D-1), shown not said
        if state is DictationState.RECOGNIZING:
            return "Hearing you"
        if state in (DictationState.LISTENING, DictationState.PROCESSING):
            return "Listening"
        return "Ready"

    def _dictation_state_changed(self) -> None:
        controller = getattr(self, "_dictation", None)
        if controller is not None and not controller.active and not self.dictation_armed():
            self._engine_override = ""  # a stand-in model lasts one session
        practice = getattr(self, "_practice_state_changed", None)
        if callable(practice):
            practice()  # D-25: the Practice window's button, and back to the locked field
        refresh = getattr(self, "_refresh_view", None)
        if callable(refresh):
            refresh()

    def _show_dictation_message(self, text: str) -> None:
        self._last_message = text
        self._set_status(text)  # type: ignore[attr-defined]
        refresh = getattr(self, "_refresh_view", None)
        if callable(refresh):
            refresh()
