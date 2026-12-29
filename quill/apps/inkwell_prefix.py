"""The Inkwell key: one key you choose, then a letter (IW-CMD-1).

None until it is chosen, on the Keys page of Preferences with the other
system-wide keys, through the same key box. Any key or chord the system can
register, except a bare letter, digit or typing key (:func:`prefix_key_problem`).
Choosing the grave accent while a screen reader is running that an add-on
suite using that key could be part of gives a warning first, and keeps the key
only if you say so.

Pressed, it says "Inkwell" and, for :data:`TIMEOUT_MS`, the letters after it
are registered system-wide (and only then, so they are never taken from your
typing): a letter runs its command in the program in front, F1 or H lists the
letters, Escape cancels, and nothing within the time is a short "cancelled"
tone. Pressed twice, it types the key itself. The letters can be changed
(Preferences, Keys, Change the Letters), and are listed in the keyboard
reference.

The state machine is :class:`quill.core.inkwell_tools.prefix.PrefixSession`;
this mixin only registers and releases keys and runs what it answers.
"""

from __future__ import annotations

import threading
from typing import Any

import wx

__all__ = ["PREFIX_FIELD", "PREFIX_HOTKEY_ID", "InkwellPrefixMixin"]

#: The Keys page's pseudo-field for the Inkwell key (kept in inkwell_tools.json).
PREFIX_FIELD = "prefix_key"
PREFIX_HOTKEY_ID = 0x51B0
#: The letters after it, registered only while it waits: one id each.
_FIRST_LETTER_ID = 0x51C0
_LAST_LETTER_ID = 0x51FF
_CAPTION = "Inkwell Key"
_PURPOSE = "starts an Inkwell command: press it, then a letter"


class InkwellPrefixMixin:
    """On ``QuillInkwellFrame``, before :class:`InkwellKeysMixin` in its bases."""

    frame: Any

    # -- start and register ---------------------------------------------- #

    def _start_inkwell_prefix(self) -> None:
        """At launch: bind the keys, and register the Inkwell key if chosen."""
        from quill.core.inkwell_tools.prefix import PrefixSession, resolved_letters

        self._prefix_session = PrefixSession(resolved_letters(self._tools().prefix_letters))  # type: ignore[attr-defined]
        self._prefix_ids: dict[int, str] = {}
        self._prefix_timer: Any = None
        self.frame.Bind(wx.EVT_HOTKEY, lambda _e: self.on_prefix_key(), id=PREFIX_HOTKEY_ID)
        self.frame.Bind(
            wx.EVT_HOTKEY,
            lambda event: self._on_letter_hotkey(event.GetId()),
            id=_FIRST_LETTER_ID,
            id2=_LAST_LETTER_ID,
        )
        chord = self._tools().prefix_key  # type: ignore[attr-defined]
        if chord:
            self._replace_global_hotkey(PREFIX_HOTKEY_ID, chord)  # type: ignore[attr-defined]

    def _session(self) -> Any:
        if getattr(self, "_prefix_session", None) is None:
            self._start_inkwell_prefix()
        return self._prefix_session

    def _arm_letters(self) -> None:
        """Register the letters, F1 and Escape, with no modifier, while waiting."""
        from quill.core.inkwell_tools.prefix import ALWAYS_HELP, CANCEL_KEY

        keys = [*self._session().table, ALWAYS_HELP, CANCEL_KEY]
        self._prefix_ids = {}
        for offset, key in enumerate(keys[: _LAST_LETTER_ID - _FIRST_LETTER_ID + 1]):
            hotkey_id = _FIRST_LETTER_ID + offset
            if self._register_or_release(hotkey_id, key):  # type: ignore[attr-defined]
                self._prefix_ids[hotkey_id] = key

    def _release_letters(self) -> None:
        for hotkey_id in list(getattr(self, "_prefix_ids", {})):
            self._register_or_release(hotkey_id, "")  # type: ignore[attr-defined]
        self._prefix_ids = {}

    def _start_prefix_timer(self) -> None:
        from quill.core.inkwell_tools.prefix import TIMEOUT_MS

        self._stop_prefix_timer()
        self._prefix_timer = wx.CallLater(TIMEOUT_MS, self.prefix_timed_out)

    def _stop_prefix_timer(self) -> None:
        timer = getattr(self, "_prefix_timer", None)
        if timer is not None:
            try:
                timer.Stop()
            except Exception:  # noqa: BLE001 - already gone
                pass
        self._prefix_timer = None

    # -- pressing it ------------------------------------------------------ #

    def on_prefix_key(self) -> None:
        """The Inkwell key: "Inkwell" and wait; pressed again, type the key."""
        if self._session().press_prefix() == "arm":
            self._arm_letters()
            self._start_prefix_timer()
            self._announce("Inkwell")  # type: ignore[attr-defined]
            return
        self._stop_prefix_timer()
        self._release_letters()
        self._type_prefix_key()

    def _type_prefix_key(self) -> None:
        """Type the Inkwell key itself: released, pressed, then held again."""
        from quill.platform.windows.selection_text import type_chord

        chord = self._tools().prefix_key  # type: ignore[attr-defined]
        self._register_or_release(PREFIX_HOTKEY_ID, "")  # type: ignore[attr-defined]
        type_chord(chord)
        wx.CallLater(80, lambda: self._register_or_release(PREFIX_HOTKEY_ID, chord))  # type: ignore[attr-defined]

    def _on_letter_hotkey(self, hotkey_id: int) -> None:
        key = getattr(self, "_prefix_ids", {}).get(hotkey_id)
        if key is not None:
            self.prefix_letter(key)

    def prefix_letter(self, key: str) -> None:
        """A key pressed after the Inkwell key."""
        outcome, command = self._session().key(key)
        if outcome == "unknown":
            self._announce(f"Nothing is on {key}. F1 lists the letters.")  # type: ignore[attr-defined]
            return
        self._stop_prefix_timer()
        self._release_letters()
        if outcome == "cancel":
            self._announce("Cancelled.")  # type: ignore[attr-defined]
        elif outcome == "help":
            self.say_prefix_letters()
        elif command is not None:
            self._run_prefix_command(command.handler)

    def _run_prefix_command(self, handler: str) -> None:
        name, _, number = handler.partition(":")
        method = getattr(self, name, None)
        if not callable(method):
            self._announce("That command is not in this copy of Quill Inkwell.")  # type: ignore[attr-defined]
            return
        if number:
            method(int(number))
        else:
            method()

    def prefix_timed_out(self) -> None:
        """No letter in time: the letters go, and a short cancelled tone."""
        self._prefix_timer = None
        if not self._session().timeout():
            return
        self._release_letters()
        self._cancelled_tone()

    def _cancelled_tone(self) -> None:
        """Two short falling notes; said instead when this app's sounds are off."""
        from quill.ui import app_sounds

        if not app_sounds.sounds_on(self):
            self._announce("Inkwell key cancelled.")  # type: ignore[attr-defined]
            return

        def play() -> None:
            try:
                import winsound

                winsound.Beep(660, 60)
                winsound.Beep(440, 90)
            except Exception:  # noqa: BLE001 - not Windows, or no speaker
                pass

        threading.Thread(target=play, name="inkwell-cancel-tone", daemon=True).start()

    def say_prefix_letters(self) -> None:
        """F1 or H after the Inkwell key: every letter and what it does."""
        from quill.core.inkwell_tools.prefix import letters_sentence

        self._announce(letters_sentence(self._session().table))  # type: ignore[attr-defined]

    # -- the Keys page ----------------------------------------------------- #

    def inkwell_key(self, field: str) -> str:
        if field == PREFIX_FIELD:
            return str(self._tools().prefix_key or "")  # type: ignore[attr-defined]
        return str(super().inkwell_key(field))  # type: ignore[misc]

    def _own_keys(self, except_field: str) -> dict[str, str]:
        keys = dict(super()._own_keys(except_field))  # type: ignore[misc]
        if except_field != PREFIX_FIELD:
            keys["Inkwell key"] = str(self._tools().prefix_key or "")  # type: ignore[attr-defined]
        return keys

    def _reader_suite_may_run(self) -> bool:
        """Whether a screen reader that such a suite runs inside is running."""
        from quill.platform.windows.sr_detect import _running_process_names

        return "jfw.exe" in {name.lower() for name in _running_process_names()}

    def _prefix_problem(self, chord: str) -> str:
        from quill.core.family_chords import show_hide_key_problem
        from quill.core.inkwell_tools.prefix import prefix_key_problem

        problem = prefix_key_problem(chord)
        if problem or not chord:
            return problem
        own = self._own_keys(PREFIX_FIELD)
        mods = {part.strip().lower() for part in chord.split("+")[:-1]}
        if mods & {"ctrl", "alt"}:
            # Refused, as every system-wide key is, when the family uses it.
            return str(show_hide_key_problem(chord, app_id="inkwell", own=own))
        for purpose, key in own.items():
            if key and key.replace(" ", "").lower() == chord.replace(" ", "").lower():
                return f"{chord} is already Quill Inkwell's {purpose}."
        return ""

    def choose_inkwell_key(self, field: str) -> None:
        if field != PREFIX_FIELD:
            super().choose_inkwell_key(field)  # type: ignore[misc]
            return
        from quill.core.inkwell_tools.prefix import grave_warning
        from quill.ui.show_hide_key_picker import choose_show_hide_key

        current = self.inkwell_key(PREFIX_FIELD)
        chosen = choose_show_hide_key(
            self,
            wx,
            app_id="inkwell",
            current=current,
            caption=_CAPTION,
            purpose=_PURPOSE,
            own=self._own_keys(PREFIX_FIELD),
            problem=self._prefix_problem,
        )
        if chosen is None or chosen == current:
            return
        warning = grave_warning(chosen, reader_suite_running=self._reader_suite_may_run())
        if warning and not self._confirm_grave(warning):
            self._announce(f"The Inkwell key is still {current or 'none'}.")  # type: ignore[attr-defined]
            return
        self._set_prefix_key(chosen)

    def _confirm_grave(self, warning: str) -> bool:
        answer = self._show_message_box(  # type: ignore[attr-defined]
            f"{warning}\n\nUse the grave accent as the Inkwell key anyway?",
            _CAPTION,
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
        )
        return bool(answer == wx.YES)

    def _set_prefix_key(self, chord: str) -> None:
        if not self._replace_global_hotkey(PREFIX_HOTKEY_ID, chord):  # type: ignore[attr-defined]
            self._announce(
                f"Another program already uses {chord}, so the Inkwell key did not change."
            )  # type: ignore[attr-defined]
            return
        self._tools().prefix_key = chord  # type: ignore[attr-defined]
        self._save_tools()  # type: ignore[attr-defined]
        if chord:
            self._announce(f"{chord} is the Inkwell key now. Press it, then F1, for the letters.")  # type: ignore[attr-defined]
        else:
            self._announce("Quill Inkwell has no Inkwell key now.")  # type: ignore[attr-defined]

    def clear_inkwell_key(self, field: str) -> None:
        if field != PREFIX_FIELD:
            super().clear_inkwell_key(field)  # type: ignore[misc]
            return
        if not self.inkwell_key(PREFIX_FIELD):
            self._announce("Quill Inkwell already has no Inkwell key.")  # type: ignore[attr-defined]
            return
        self._set_prefix_key("")

    # -- changing the letters --------------------------------------------- #

    def change_prefix_letters(self) -> None:
        """Preferences, Keys, Change the Letters: one command's key at a time."""
        from quill.core.inkwell_tools.prefix import (
            PREFIX_COMMANDS,
            letter_problem,
            normalised_key,
            resolved_letters,
        )

        while True:
            table = self._session().table
            keys = {c.command_id: c.key for c in table.values()}
            rows = [(c.command_id, f"{keys[c.command_id]}: {c.title}") for c in PREFIX_COMMANDS]
            chosen = self._tool_choose(  # type: ignore[attr-defined]
                "Letters After the Inkwell Key",
                "&Command:",
                "Each command after the Inkwell key, with its key now. Enter changes "
                "the highlighted one; Escape closes.",
                rows,
            )
            if chosen is None:
                return
            command_id = str(chosen)
            title = next(c.title for c in PREFIX_COMMANDS if c.command_id == command_id)
            typed = self._ask_text(  # type: ignore[attr-defined]
                f"The key for {title}: a letter, a digit, F2 to F12 or Delete.",
                "Change the Letter",
                keys[command_id],
            )
            if typed is None or not typed.strip():
                continue
            problem = letter_problem(command_id, typed, table)
            if problem:
                self._show_message_box(problem, "Change the Letter", wx.OK | wx.ICON_WARNING)  # type: ignore[attr-defined]
                continue
            letters = dict(self._tools().prefix_letters)  # type: ignore[attr-defined]
            letters[command_id] = normalised_key(typed)
            self._tools().prefix_letters = letters  # type: ignore[attr-defined]
            self._prefix_session.table = resolved_letters(letters)
            self._save_tools()  # type: ignore[attr-defined]
            self._announce(f"{title} is on {normalised_key(typed)} now.")  # type: ignore[attr-defined]
