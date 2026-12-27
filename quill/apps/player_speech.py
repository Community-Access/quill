"""QUILL Player's verbosity, braille status line and Windows voice (1.0.0).

Three choices on Preferences > Speech and Feedback
(:mod:`quill.apps.player_speech_prefs`), joined here to what the Player says:

* **Verbosity** -- every key result already goes through ``_say(kind, text)``;
  this shapes the sentence for Minimal, Normal or Verbose with the family's
  table (:mod:`quill.core.media.player_verbosity`). Normal is unchanged.
* **The braille status line** (:mod:`quill.core.media.braille_status_line`) --
  a routine key result that changes one of the line's fields is brailled as the
  line, led by that field, so speech says "Paused" and the display shows
  ``Paused 12:30/1:02:00 1.5x Ch 3/14 The Return``: one write per key, and
  braille never doubles speech or carries less than it. A change nobody pressed
  a key for is brailled only through the throttle, only while the Player is the
  active window, and only through a reader with a braille-only route (NVDA and
  JAWS; Narrator's route speaks too, so it gets none).
* **The Windows voice** (:mod:`quill.platform.windows.self_voice`) -- set up at
  launch and on OK; a key press in Always stops the Windows voice, because the
  reader's own Ctrl cannot.

Everything still goes through the announcement service (GATE-BRAILLE): this
only chooses the braille form, or sends a braille-only line through it.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from quill.core.media import braille_status_line as bsl
from quill.core.media.player_verbosity import VERBOSITY_KEY, PlayFacts, shape
from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, read_device_pref

__all__ = [
    "SELF_VOICE_KEY",
    "SELF_VOICE_RATE_KEY",
    "SELF_VOICE_VOICE_KEY",
    "PlayerSpeechMixin",
    "apply_self_voice",
    "braille_fields",
    "braille_line_on",
    "verbosity",
]

#: The Windows voice: when it speaks, which voice, and its rate.
SELF_VOICE_KEY = "media_self_voicing"
SELF_VOICE_VOICE_KEY = "media_self_voice_id"
SELF_VOICE_RATE_KEY = "media_self_voice_rate"

#: The readers whose braille route writes braille without speaking.
_BRAILLE_ONLY_BACKENDS = frozenset({"prism", "accessible_output2"})
_STATE_WORDS = {"play": "Playing", "pause": "Paused", "stop": "Stopped"}


def _pref(key: str) -> str:
    return read_device_pref(MEDIA_PLAYER_PREFS, key)


def verbosity() -> str:
    from quill.core.announce.levels import normalize_level

    return normalize_level(_pref(VERBOSITY_KEY))


def braille_line_on() -> bool:
    from quill.core.media.deck_settings import flag_value

    return flag_value(_pref(bsl.BRAILLE_STATUS_KEY), True)


def braille_fields() -> frozenset[str]:
    return bsl.fields_from_text(_pref(bsl.BRAILLE_FIELDS_KEY))


def apply_self_voice() -> None:
    """Hand the saved Windows-voice choice to the shared engine."""
    from quill.platform.windows import self_voice

    self_voice.configure(
        _pref(SELF_VOICE_KEY), _pref(SELF_VOICE_VOICE_KEY), _pref(SELF_VOICE_RATE_KEY) or 0
    )


class PlayerSpeechMixin:
    """Mixed into :class:`quill.apps.player.QuillMediaPlayerFrame`, before the
    transport mixin whose ``_say`` it shapes."""

    frame: Any
    _player: Any
    _announce: Any

    # -- the facts -------------------------------------------------------------

    def _play_facts(self) -> PlayFacts:
        """What the Player knows now; nothing, if an engine cannot say.

        A key's answer must never fail because a fact could not be read: the
        sentence is then spoken as Normal, and no status line is composed.
        """
        try:
            return self._read_play_facts()
        except Exception:  # noqa: BLE001 - an engine without a fact
            return PlayFacts(title=self._safe_title())

    def _read_play_facts(self) -> PlayFacts:
        player = getattr(self, "_player", None)
        if player is None or not player.has_media():
            return PlayFacts(title=self._safe_title())
        playing = bool(player.is_playing())
        state = "Playing" if playing else "Paused"
        if not playing and getattr(self, "_said_state", "") == "Stopped":
            state = "Stopped"
        chapters = list(getattr(self, "_chapters", []) or [])
        index = player.current_chapter_index() if chapters else -1
        chapter_title = ""
        if 0 <= index < len(chapters):
            chapter_title = str(getattr(chapters[index], "title", "") or "")
        tracks = list(getattr(self, "_playlist", []) or [])
        path = getattr(self, "_book_path", None)
        return PlayFacts(
            state=state,
            position_ms=int(player.playhead_ms()),
            length_ms=int(player.length_ms()),
            speed=float(player.current_speed()),
            chapter_index=index,
            chapter_count=len(chapters),
            chapter_title=chapter_title,
            track_index=int(getattr(self, "_playlist_index", -1)),
            track_count=len(tracks),
            title=self._safe_title(),
            item_format=Path(str(path)).suffix.lstrip(".").upper() if path else "",
        )

    def _safe_title(self) -> str:
        title = getattr(self, "_deck_title", None)
        return str(title() if callable(title) else "")

    # -- what a key says ---------------------------------------------------------

    def _say(self, kind: str, text: str) -> None:
        """One key's result: off, or shaped for the verbosity, with its braille form."""
        if kind in _STATE_WORDS:
            self._said_state = _STATE_WORDS[kind]
        facts = self._play_facts()
        # A key's result is what the listener knows now, said or switched off:
        # the unasked line must not bring the same change up again later.
        self._braille_throttle().note_signature(bsl.signature(facts))
        self._status_facts = facts
        if not self._says(kind):  # type: ignore[attr-defined]
            return
        shaped = shape(kind, verbosity(), text, facts)
        self._next_braille = self._braille_form(kind, facts, shaped)
        self._announce(shaped.speech)
        self._next_braille = ""

    def _braille_form(self, kind: str, facts: PlayFacts, shaped: Any) -> str:
        """The status line for a key that changed one of its fields; "" otherwise.

        Never fewer facts than speech: whatever the sentence says beyond the
        line's own fields (a speed's engine limit, Verbose's time left or
        format) is added after the line, and nothing the line already shows.
        """
        lead = bsl.KIND_FIELD.get(kind, "")
        if not lead or not braille_line_on() or not facts.state:
            return ""
        fields = braille_fields()
        if kind == "track" and shaped.extra:
            from dataclasses import replace

            # Verbose's format belongs with the title: "Trk 2/3 Bravo, MP3".
            facts = replace(facts, title=f"{facts.title}, {shaped.extra}")
        line = bsl.compose(facts, fields, lead)
        if kind == "speed":
            more = shaped.speech.partition(". ")[2].strip()
            return f"{line} {more}" if more else line
        extra = shaped.extra
        if not extra or kind == "track":
            return line
        if kind == "play" and bsl.POSITION in fields:
            return line  # "at 12 minutes of 1 hour" is the position field
        if kind in ("seek", "jump") and bsl.PLACE in fields:
            return line  # "chapter 3 of 14" is the place field
        return f"{line} {extra}"

    def _speak_announcement(self, message: str, *, force: bool = False, sound: str = "") -> None:
        """The shell's delivery, with the braille form a key result chose."""
        braille, self._next_braille = getattr(self, "_next_braille", ""), ""
        throttle = self._braille_throttle()
        now = time.monotonic()
        if force:
            throttle.note_error(now)
        else:
            throttle.note_written(now)
        service = self._announce_service()  # type: ignore[attr-defined]
        if not braille or service is None:
            super()._speak_announcement(message, force=force, sound=sound)  # type: ignore[misc]
            return
        from dataclasses import replace

        from quill.ui.announce_shim import build_announcement

        announcement = build_announcement(message, force=force, sound_event=sound)
        service.announce(replace(announcement, braille_text=braille))

    # -- the line nobody asked for -----------------------------------------------

    def _braille_throttle(self) -> bsl.StatusLineThrottle:
        throttle = getattr(self, "_status_throttle", None)
        if throttle is None:
            throttle = self._status_throttle = bsl.StatusLineThrottle()
        return throttle

    def _speech_status_tick(self) -> None:
        """The status tick's share: the unasked braille line, and the tray tooltip."""
        self._braille_status_tick()
        tooltip = getattr(self, "_tray_tooltip_tick", None)
        if callable(tooltip):
            tooltip()

    def _braille_status_tick(self) -> None:
        """Every status tick: a new chapter or track, brailled when it may be."""
        throttle = self._braille_throttle()
        if not braille_line_on() or not self._braille_only_route():
            return
        facts = self._play_facts()
        if not facts.state:
            return
        if not self.frame.IsActive():
            # A background message would cover another app, and a change made
            # out there is not brought up later, on coming back.
            throttle.note_signature(bsl.signature(facts))
            self._status_facts = facts
            return
        previous = getattr(self, "_status_facts", None)
        self._status_facts = facts
        lead = bsl.PLACE
        if previous is not None and previous.state != facts.state:
            lead = bsl.STATE
        line = throttle.offer(
            bsl.compose(facts, braille_fields(), lead), bsl.signature(facts), time.monotonic()
        )
        if line:
            self._braille_only(line)

    def _braille_only_route(self) -> bool:
        engine = getattr(self, "_announcement_engine", None)
        state = engine.state() if engine is not None else None
        return str(getattr(state, "active_backend", "")) in _BRAILLE_ONLY_BACKENDS

    def _braille_only(self, line: str) -> None:
        from quill.core.announce.message import Announcement, Channel

        service = self._announce_service()  # type: ignore[attr-defined]
        if service is not None:
            service.announce(Announcement(text=line, channels=frozenset({Channel.BRAILLE})))

    def _braille_status_now(self) -> None:
        """View > Braille Status Line (Ctrl+F6): the line, on the display now.

        Asked for, so it is written whether or not the line is on after each
        key, and with whatever fields are chosen (all, when none is). Braille
        only: read aloud, a clock face is a time of day -- Shift+F6 is the
        spoken form. Where the reader has no braille-only route, say so.
        """
        facts = self._play_facts()
        if not facts.state:
            self._announce("Nothing is playing.")
            return
        if not self._braille_only_route():
            self._announce(
                "The braille status line needs NVDA or JAWS. Shift+F6 reads the status bar."
            )
            return
        self._braille_throttle().note_written(time.monotonic(), bsl.signature(facts))
        self._braille_only(bsl.compose(facts, braille_fields() or bsl.DEFAULT_FIELDS))

    # -- keys ------------------------------------------------------------------------

    def _on_winamp_char_hook(self, event: Any) -> None:
        """A key in the window: its result owns the display, and the Windows
        voice stops when it is speaking instead of the reader (Always)."""
        self._braille_throttle().note_key(time.monotonic())
        from quill.platform.windows import self_voice

        if self_voice.current().mode == self_voice.ALWAYS:
            self_voice.stop_speaking()
        super()._on_winamp_char_hook(event)  # type: ignore[misc]
