"""InkwellOutcomesMixin -- how Quill Inkwell reports each outcome, and the word-end extras.

**A distinct sound for each outcome** (IW-SR-7). Expanded keeps its own two
switches (Announce every expansion, Play a sound when text expands); every
other outcome follows the family's *When an action works* model
(:mod:`quill.core.action_feedback`, ``InkwellSettings.action_feedback``):

========================  =====================================================
Outcome                   Sound event
========================  =====================================================
Expanded                  ``abbreviation_expanded``
Taken back (Backspace)    ``abbreviation_deleted``
Corrected (AutoCorrect)   ``word_corrected``
Refused                   ``inkwell_refused`` -- a failure: always spoken
Waiting on a form         ``inkwell_waiting``
Library updated           ``inkwell_library_updated``
A clip pasted             ``text_pasted``
Near miss                 ``inkwell_near_miss``
Misspelled word           ``spelling_alert``
========================  =====================================================

A failure is spoken under every setting, *silent* included: "it did not work"
is not a cue, and no tone has ever carried it.

**The word-end extras** arrive from the keyboard hook's worker as notices
(:mod:`quill.platform.windows.expansion_hook_words`): learn mode's description
(IW-SR-5), a near miss's tone and "Did you mean sig?" (IW-SR-6), and the live
spelling alert (IW-SPELL-3). Each is said on the UI thread.

The host supplies ``self._settings``, ``self._announce``, ``self.frame`` and
``self._preference_saver``.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.sound_events import SoundEvent

__all__ = ["InkwellOutcomesMixin", "play_cue"]


def _has_sound(event: str) -> bool:
    try:
        from quill.ui.sound_manager import has_sound_for, is_active

        return bool(is_active() and has_sound_for(event))
    except Exception:  # noqa: BLE001 - no sound stack means no sound
        return False


def _feedback_mode(host: Any) -> str:
    """The host's When an action works choice; "both" when it has none."""
    settings = getattr(host, "_settings", None)
    return str(getattr(settings, "action_feedback", "both") or "both")


def _group_delivery(library: Any, entry: Any) -> str:
    """*entry*'s group's own "type" or "paste", or "inherit"."""
    delivery_of = getattr(library, "delivery_of", None)
    if entry is None or not callable(delivery_of):
        return "inherit"
    return str(delivery_of(entry.category))


def play_cue(event: str) -> None:
    """Play *event* from the sound pack; a plain system beep with no pack.

    Never raises: a missing sound must never break typing.
    """
    try:
        from quill.ui.sound_manager import is_active, post_sound

        if is_active():
            post_sound(str(event))
            return
        import winsound

        winsound.MessageBeep(winsound.MB_OK)
    except Exception:  # noqa: BLE001
        pass


class InkwellOutcomesMixin:
    """Outcome sounds and words, learn mode, near misses and spelling alerts."""

    _settings: Any
    frame: Any
    _preference_saver: Any

    def _announce(self, message: str, *, force: bool = False, sound: str = "") -> None:
        raise NotImplementedError

    # -- outcomes ----------------------------------------------------------- #

    def _say_outcome(self, message: str, sound: str) -> None:
        """Something worked: *sound*, *message*, or both, by the listener's choice.

        An empty *message* is a moment with only a sound to give (a form
        opening says its own title): it plays unless the choice is speech or
        silent.
        """
        from quill.core.action_feedback import resolve

        mode = _feedback_mode(self)
        play, speak = resolve(mode, has_sound=_has_sound(sound))
        if speak and message:
            self._announce(message, sound=sound if play else "")
        elif play:
            play_cue(sound)

    def _say_failure(self, message: str) -> None:
        """Something did not work: always said, with the refusal sound unless silent."""
        mode = _feedback_mode(self)
        sound = SoundEvent.INKWELL_REFUSED.value
        play = mode != "silent" and _has_sound(sound)
        self._announce(message, sound=sound if play else "")

    def _play_waiting(self) -> None:
        """A form or a list of choices is about to open for an expansion."""
        self._say_outcome("", SoundEvent.INKWELL_WAITING.value)

    def _library_updated(self) -> None:
        """The shared library changed on disk, outside this Inkwell."""
        self._say_outcome("Abbreviation library updated.", SoundEvent.INKWELL_LIBRARY_UPDATED.value)

    # -- the hook's notices (worker thread) --------------------------------- #

    def _on_hook_notice(self, notice: Any) -> None:
        """Learn mode, a near miss, or a finished word to check. Worker thread."""
        from quill.platform.windows.expansion_hook_words import LEARN, NEAR_MISS, SPELLING, TYPED

        if notice.kind == TYPED:
            offer = getattr(self, "_offer_typed", None)  # the suggestions learner, queued
            if callable(offer):
                offer(notice.payload)
        elif notice.kind == LEARN:
            from quill.core.expansion.word_watch import describe_for_learning

            wx.CallAfter(self._announce, describe_for_learning(notice.payload))
        elif notice.kind == NEAR_MISS:
            wx.CallAfter(self._near_miss, notice.payload)
        elif notice.kind == SPELLING:
            from quill.core.expansion.word_watch import misspelled

            # The dictionary is asked here, on the worker, never in the hook.
            if misspelled(str(notice.payload)):
                wx.CallAfter(play_cue, SoundEvent.SPELLING_ALERT.value)

    def _near_miss(self, miss: Any) -> None:
        """One letter from a trigger: the tone, and the question if chosen."""
        event = SoundEvent.INKWELL_NEAR_MISS.value
        speak = bool(getattr(self._settings, "near_miss_speak", False)) or not _has_sound(event)
        if speak:
            self._announce(f"Did you mean {miss.trigger}?", sound=event)
        else:
            play_cue(event)

    # -- learn mode --------------------------------------------------------- #

    def _append_learn_mode_row(self, menu: Any) -> Any:
        """Abbreviations > Learn Mode, a check item; its id."""
        item_id = wx.NewIdRef()
        menu.AppendCheckItem(item_id, "Lea&rn Mode\tCtrl+Shift+R")
        menu.Check(item_id, bool(getattr(self._settings, "learn_mode", False)))
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.toggle_learn_mode(), id=item_id)
        self._learn_item_id = item_id
        keep = getattr(self, "_keep_menu_ids", None)
        if callable(keep):
            keep(item_id)  # the id lives as long as its binding (menu_lifetime)
        return item_id

    def toggle_learn_mode(self) -> None:
        """Learn mode on or off: a typed trigger is described, not expanded."""
        self.set_learn_mode(not bool(getattr(self._settings, "learn_mode", False)))

    def set_learn_mode(self, on: bool) -> None:
        self._settings.learn_mode = on
        self._preference_saver.queue(self._settings)
        item_id = getattr(self, "_learn_item_id", None)
        bar = self.frame.GetMenuBar() if self.frame is not None else None
        if bar is not None and item_id is not None:
            bar.Check(int(item_id), on)
        self._announce(
            "Learn mode on: a trigger you type is described, and nothing expands."
            if on
            else "Learn mode off: abbreviations expand again."
        )

    def _injection_mode_now(self, match: Any = None) -> str:
        """How to deliver *match* into the window that has focus right now.

        The entry's own choice, then its group's, then the program's: the
        per-application list wins over the global preference, so one stubborn
        program can offer a manual copy without affecting other apps (IW-ORG-3).
        """
        from quill.core.expansion.targets import delivery_for

        try:
            from quill.platform.windows.foreground import foreground_window_info

            process = foreground_window_info().process_name
        except Exception:  # noqa: BLE001
            process = ""
        entry = match.abbreviation if match is not None else None
        return delivery_for(
            process,
            entry_mode=entry.delivery if entry is not None else "inherit",
            group_mode=_group_delivery(getattr(self, "_library", None), entry),
            default_mode=self._settings.injection_mode,
            paste_processes=set(self._settings.paste_processes),
        )
