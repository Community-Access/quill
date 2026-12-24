"""The readout and jump keys every family player answers the same way.

QUILL Player, Quill Radio's recordings player and QUILL Cast's Now Playing all
resolve these from the one shared map (:mod:`quill.ui.radio.winamp_keys`), and
all three run them here, so the key, the behaviour and the words are the same
in each (owner, 2026-12-23: "make the keys work everywhere, like in radio"):

* **Alt+Shift+1** the time elapsed, **Alt+Shift+2** the time left and
  **Alt+Shift+3** (or Shift+T) the length, whatever T is showing;
* **Alt+Shift+6** the title of what is playing;
* **Alt+Shift+5** the play order, nothing changed: shuffle, repeat, stop after
  this track, a stop marker, the sleep timer and the volume -- each part only
  where that player has it. (QUILL Player also answers the JAWS scripts'
  Alt+Shift+T, R and S, which QUILL Cast gives to its transcripts.)
* **Shift+R** reviews the end: the last seconds of the chapter you are in when
  the item has chapters, or of the track when it has none, and it says which;
* **Alt+Shift+J** jumps by a typed amount (``+5:00``, ``-30``, ``back 2:30``)
  and **Alt+J** repeats the last one;
* **Alt+Shift+7, 8 and 9** set the volume to 33, 66 and 100 percent (and in
  QUILL Player Ctrl+Alt+comma, period and slash, the JAWS keys, too).

A host supplies its player through small hooks with working defaults for the
controller shapes Radio and Cast already have (``position_ms``, ``seek_to`` or
``seek``, ``duration_ms`` or ``length_ms``, ``set_volume``); the Player
overrides them for its panel. Everything said goes through the host's
``_announce`` (or, in the Player, ``_say`` by kind), so braille follows
(GATE-BRAILLE). The sentences themselves are :mod:`quill.core.media.readouts`.
"""

from __future__ import annotations

from typing import Any

from quill.core.media import readouts
from quill.ui.media.family_sound import FamilySoundMixin

__all__ = ["FamilyReadoutsMixin"]


class FamilyReadoutsMixin(FamilySoundMixin):
    """Runs the shared readout, review, relative-jump and preset actions,
    and the sound keys (:mod:`quill.ui.media.family_sound`)."""

    _announce: Any

    #: The last relative jump, for Alt+J; None until one is made.
    _last_jump_ms: int | None = None

    # -- hooks, with defaults for Radio's and Cast's controllers ------------

    def _readout_controller(self) -> Any:
        probe = getattr(self, "_winamp_controller", None)
        controller = probe() if callable(probe) else None
        return controller if controller is not None else getattr(self, "_controller", None)

    def _readout_has_media(self) -> bool:
        controller = self._readout_controller()
        if controller is None:
            return False
        seekable = getattr(controller, "is_seekable", None)
        if callable(seekable):
            return bool(seekable())
        state = getattr(controller, "state", None)
        return getattr(state, "show_id", "x") is not None

    def _readout_position_ms(self) -> int:
        return int(self._readout_controller().position_ms())

    def _readout_length_ms(self) -> int:
        controller = self._readout_controller()
        length = getattr(controller, "duration_ms", None) or getattr(controller, "length_ms", None)
        try:
            return max(0, int(length() if callable(length) else 0))
        except Exception:  # noqa: BLE001 - an unknown length is not a crash
            return 0

    def _readout_seek_to(self, ms: int) -> None:
        controller = self._readout_controller()
        seek = getattr(controller, "seek_to", None) or controller.seek
        seek(int(ms))

    def _readout_chapters(self) -> list[Any]:
        controller = self._readout_controller()
        own = getattr(controller, "chapters", None)
        if callable(own):
            try:
                return list(own())
            except Exception:  # noqa: BLE001
                return []
        return list(getattr(self, "_podcast_current_chapters", []) or [])

    def _readout_set_volume(self, percent: int) -> str:
        """Set the volume and return what to say about it."""
        from quill.ui.radio import transport_keys

        controller = self._readout_controller()
        controller.set_volume(int(percent))
        refresh = getattr(self, "_sync_volume_slider", None) or getattr(
            self, "_refresh_volume", None
        )
        if callable(refresh):
            refresh()
        return transport_keys.describe_volume(controller) or f"Volume {percent}"

    def _readout_play_order(self) -> readouts.PlayOrder:
        """What Alt+Shift+5 says; the default reads a host's shared play queue."""
        from quill.ui.radio.transport_keys import _volume_of

        queue_of = getattr(self, "_play_queue", None)
        queue = queue_of() if callable(queue_of) else None
        controller = self._readout_controller()
        level = _volume_of(controller)[0] if controller is not None else None
        return readouts.PlayOrder(
            shuffle=getattr(queue, "shuffle", None),
            repeat=getattr(queue, "repeat", None),
            stop_after_current=getattr(queue, "stop_after_current", None),
            volume=level,
        )

    def _readout_parent(self) -> Any:
        return getattr(self, "dialog", None) or getattr(self, "frame", None)

    def _readout_say(self, kind: str, text: str) -> None:
        """Say *text*; the Player's ``_say`` lets each kind be switched off."""
        say = getattr(self, "_say", None)
        if callable(say):
            say(kind, text)
        else:
            self._announce(text)

    def _readout_where(self, ms: int) -> str:
        from quill.core.media import format_spoken

        length = self._readout_length_ms()
        if length > 0:
            return f"{format_spoken(ms)} of {format_spoken(length)}"
        return format_spoken(ms)

    # -- dispatch -------------------------------------------------------------

    def _run_family_readout(self, action: str) -> bool:
        """Run *action* when it is one of these; False lets the host try it."""
        from quill.ui.radio import winamp_keys as wk

        handlers = {
            wk.ACTION_SAY_ELAPSED: self._family_say_elapsed,
            wk.ACTION_SAY_REMAINING: self._family_say_remaining,
            wk.ACTION_SAY_LENGTH: self._family_say_length,
            wk.ACTION_SAY_PLAY_ORDER: self._family_say_play_order,
            wk.ACTION_SAY_TITLE: self._family_say_title,
            wk.ACTION_REVIEW_END: self._family_review_end,
            wk.ACTION_JUMP_BY: self._family_jump_by_prompt,
            wk.ACTION_REPEAT_JUMP: self._family_repeat_jump,
        }
        handler = handlers.get(action)
        if handler is not None:
            handler()
            return True
        if action.startswith(wk.ACTION_VOLUME_PRESET_PREFIX):
            self._family_volume_preset(int(action.removeprefix(wk.ACTION_VOLUME_PRESET_PREFIX)))
            return True
        return self._run_family_sound(action)

    # -- the readouts -----------------------------------------------------------

    def _family_nothing(self) -> bool:
        if self._readout_has_media():
            return False
        self._announce("Nothing is playing.")
        return True

    def _family_say_elapsed(self) -> None:
        """Alt+Shift+1: the time elapsed, whatever T is showing."""
        if not self._family_nothing():
            self._announce(readouts.elapsed_text(self._readout_position_ms()))

    def _family_say_remaining(self) -> None:
        """Alt+Shift+2: the time left, whatever T is showing."""
        if not self._family_nothing():
            self._announce(
                readouts.remaining_text(self._readout_position_ms(), self._readout_length_ms())
            )

    def _family_say_length(self) -> None:
        if not self._family_nothing():
            self._announce(readouts.length_text(self._readout_length_ms()))

    def _readout_title(self) -> str:
        """What Alt+Shift+6 says; the default reads Radio's and Cast's state."""
        from quill.ui.radio.transport_keys import _title_of

        controller = self._readout_controller()
        return _title_of(getattr(controller, "state", None))

    def _family_say_title(self) -> None:
        """Alt+Shift+6: the title of what is playing, and nothing else."""
        if not self._family_nothing():
            self._announce(self._readout_title() or "Playing")

    def _family_say_play_order(self) -> None:
        """Alt+Shift+5: the play order, read and left exactly as it is."""
        text = readouts.play_order_text(self._readout_play_order())
        self._announce(text or "There is no play order here.")

    # -- review the end -----------------------------------------------------

    def _review_seconds(self) -> int:
        """How much of the end Shift+R plays; the Player reads Preferences."""
        return readouts.REVIEW_DEFAULT

    def _family_review_end(self) -> None:
        """Shift+R: the last seconds of this chapter, or of the track.

        A chaptered audiobook's "end" is the chapter you are in -- checking that
        a chapter is complete is what the key is for -- so it reviews that, and
        says so; with no chapters it is the track. Playback carries on after it,
        as it would have.
        """
        from quill.core.podcasts.chapter_words import chapter_end_ms, chapter_index_at

        if self._family_nothing():
            return
        seconds = self._review_seconds()
        length = self._readout_length_ms()
        chapters = self._readout_chapters()
        position = self._readout_position_ms()
        index = chapter_index_at(chapters, position) if chapters else -1
        end = chapter_end_ms(chapters, index, length) if 0 <= index < len(chapters) else 0
        if end > 0:
            start = int(getattr(chapters[index], "start_ms", 0) or 0)
            target = max(start, readouts.review_start(length, seconds, end_ms=end))
            what = f"chapter {index + 1}"
        elif length > 0:
            target = readouts.review_start(length, seconds)
            what = "the track"
        else:
            self._announce("The length is not known, so there is no end to review.")
            return
        self._readout_seek_to(target)
        self._family_resume()
        self._readout_say("jump", f"The last {seconds} seconds of {what}")

    def _family_resume(self) -> None:
        """Play after a review, when the host knows how."""
        controller = self._readout_controller()
        playing = getattr(controller, "is_playing", None)
        play = getattr(controller, "play", None)
        if callable(playing) and callable(play) and not playing():
            play()

    # -- relative jumps -------------------------------------------------------

    def _family_jump_by_prompt(self) -> None:
        """Alt+Shift+J: type an amount (+5:00, -30, back 2:30) and jump by it."""
        import wx

        from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog

        if self._family_nothing():
            return
        prompt = (
            "Jump by how much? Type + or forward and a time to go ahead, - or back "
            "to go back: +5:00, -30, back 2:30, forward 1:00:00."
        )
        with wx.TextEntryDialog(self._readout_parent(), prompt, "Jump By") as dialog:
            if self._last_jump_ms:
                dialog.SetValue(
                    ("-" if self._last_jump_ms < 0 else "+") + _clock(self._last_jump_ms)
                )
            apply_modal_ids(dialog)
            if show_modal_dialog(dialog, "Jump By", announce=self._announce) != wx.ID_OK:
                return
            typed = dialog.GetValue()
        delta = readouts.parse_relative_jump(typed)
        if delta is None:
            self._announce("That is not an amount to jump. Try +5:00, -30 or back 2:30.")
            return
        self._last_jump_ms = delta
        self._family_jump_by(delta)

    def _family_repeat_jump(self) -> None:
        """Alt+J: the last relative jump, again."""
        if self._last_jump_ms is None:
            self._announce("There is no jump to repeat yet. Alt+Shift+J makes one.")
            return
        if not self._family_nothing():
            self._family_jump_by(self._last_jump_ms)

    def _family_jump_by(self, delta_ms: int) -> None:
        position = self._readout_position_ms()
        length = self._readout_length_ms()
        target = max(0, position + delta_ms)
        if length > 0:
            target = min(length, target)
        self._readout_seek_to(target)
        words = readouts.jump_words(delta_ms)
        self._readout_say("jump", f"{words[0].upper()}{words[1:]}, {self._readout_where(target)}")

    # -- volume presets -------------------------------------------------------

    def _family_volume_preset(self, percent: int) -> None:
        """Alt+Shift+7, 8 and 9: 33, 66 and 100 percent."""
        if self._readout_controller() is None and not hasattr(self, "_player"):
            self._announce("There is no player here to set.")
            return
        self._readout_say("volume", self._readout_set_volume(percent))


def _clock(ms: int) -> str:
    total = abs(int(ms)) // 1000
    hours, rest = divmod(total, 3600)
    minutes, seconds = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes}:{seconds:02d}"
