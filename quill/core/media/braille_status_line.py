"""QUILL Player's braille status line: what it shows, and when it may be written.

**What is possible.** No app can own a region of a braille display. NVDA and
JAWS (through Prism or accessible_output2) take one thing from an app: "show
this message", which stays until the reader's own message time runs out and
then gives the display back to the focus. So the status line is a compact
line written through that same route -- the announcement service's braille
channel -- and never pretends to be a permanent region. Narrator has no
braille-only route at all (its UIA notification speaks too), so there the
Player writes no status line of its own.

**What it shows.** Up to four fields, each one the listener can leave out:
the play state, the position and length, the speed, and the track or chapter.
The field that just changed goes first and is always shown, whatever the check
boxes say, because on a 14- or 20-cell display only the first cells show
without panning; the track or chapter, the longest, goes last. Nothing is
clipped and titles are not folded to ASCII: both readers pan, and their tables
do better with the real characters. The state is a state word -- Playing,
Paused, Stopped -- so it still confirms the key that was pressed.

**When.** As the braille form of a key's result (one write per key, never two),
and, for a change nobody pressed a key for -- a chapter crossed while playing,
the next track starting by itself -- only through :class:`StatusLineThrottle`:
never for the clock ticking by, never within a few seconds of a key press,
never while an error is holding the display, and at most once per quiet period,
the newest line winning. The window being in the foreground is the caller's
check; a background app's message would cover what somebody is reading
elsewhere.

wx-free; time is passed in, so every rule is a unit test.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from quill.core.media.player_verbosity import PlayFacts

__all__ = [
    "BRAILLE_FIELDS_KEY",
    "BRAILLE_STATUS_KEY",
    "DEFAULT_FIELDS",
    "FIELDS",
    "FIELD_LABELS",
    "KIND_FIELD",
    "StatusLineThrottle",
    "compose",
    "fields_from_text",
    "fields_to_text",
    "signature",
]

#: The two settings: whether the line is shown, and which fields.
BRAILLE_STATUS_KEY: Final = "media_braille_status"
BRAILLE_FIELDS_KEY: Final = "media_braille_status_fields"

STATE, POSITION, SPEED, PLACE = "state", "position", "speed", "place"
#: The fields in the line's fixed order; the place is last, being the longest.
FIELDS: Final[tuple[str, ...]] = (STATE, POSITION, SPEED, PLACE)
DEFAULT_FIELDS: Final = frozenset(FIELDS)

#: The Preferences check box for each field.
FIELD_LABELS: Final[dict[str, str]] = {
    STATE: "Play state",
    POSITION: "Position and length",
    SPEED: "Speed",
    PLACE: "Track or chapter",
}

#: Which field a key result changed. A kind not listed here (volume, a
#: bookmark, the sleep timer) brailles its own words instead of the line.
KIND_FIELD: Final[dict[str, str]] = {
    "play": STATE,
    "pause": STATE,
    "stop": STATE,
    "speed": SPEED,
    "track": PLACE,
    "seek": POSITION,
    "jump": POSITION,
}


def fields_to_text(fields: frozenset[str] | set[str]) -> str:
    """Saved form: the chosen fields, comma-separated, in line order."""
    return ",".join(name for name in FIELDS if name in fields)


def fields_from_text(text: str) -> frozenset[str]:
    """The saved fields; every field when nothing (or nothing readable) is saved."""
    if not str(text or "").strip():
        return DEFAULT_FIELDS
    chosen = frozenset(part.strip() for part in str(text).split(",")) & DEFAULT_FIELDS
    return chosen if chosen or str(text).strip() == "none" else DEFAULT_FIELDS


def _clock(ms: int, *, hours: bool) -> str:
    seconds = max(0, int(ms) // 1000)
    h, rest = divmod(seconds, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if hours else f"{m}:{s:02d}"


def _tokens(facts: PlayFacts) -> dict[str, str]:
    hours = max(facts.length_ms, facts.position_ms) >= 3_600_000
    position = _clock(facts.position_ms, hours=hours)
    if facts.length_ms > 0:
        position = f"{position}/{_clock(facts.length_ms, hours=hours)}"
    if facts.chapter_count > 0 and facts.chapter_index >= 0:
        place = f"Ch {facts.chapter_index + 1}/{facts.chapter_count} {facts.chapter_title}"
    elif facts.track_count > 1 and facts.track_index >= 0:
        place = f"Trk {facts.track_index + 1}/{facts.track_count} {facts.title}"
    else:
        place = facts.title
    return {
        STATE: facts.state,
        POSITION: position if facts.state or facts.length_ms > 0 else "",
        SPEED: f"{facts.speed:g}x" if facts.speed > 0 else "",
        PLACE: place.strip(),
    }


def compose(facts: PlayFacts, fields: frozenset[str] | set[str], lead: str = "") -> str:
    """The line: *lead* (the field that changed) first and always, then the rest."""
    tokens = _tokens(facts)
    order = [lead] if lead in tokens else []
    order += [name for name in FIELDS if name in fields and name != lead]
    return " ".join(tokens[name] for name in order if tokens[name])


def signature(facts: PlayFacts) -> tuple[object, ...]:
    """Everything the line shows except the clock: a change worth an unasked write."""
    return (facts.state, facts.speed, facts.chapter_index, facts.track_index, facts.title)


@dataclass
class StatusLineThrottle:
    """When an unrequested status line may go to the display.

    ``offer`` is called on every status tick with the line and its
    :func:`signature`; a new signature makes the line pending, and the newest
    pending line is written once the display has been left alone long enough.
    """

    #: The least time between two writes of any kind, and after an error.
    quiet_seconds: float = 2.0
    #: How long after a key press nothing unasked is written: the key's own
    #: result is on the display and must not be covered.
    after_key_seconds: float = 3.0
    #: How long an error holds the display against unasked writes.
    error_hold_seconds: float = 8.0
    _last_signature: tuple[object, ...] | None = None
    _last_write: float = float("-inf")
    _last_key: float = float("-inf")
    _held_until: float = float("-inf")
    _pending: str = field(default="")

    def note_key(self, now: float) -> None:
        """A key was pressed: its result owns the display, and an error lets go."""
        self._last_key = now
        self._held_until = float("-inf")

    def note_written(self, now: float, sig: tuple[object, ...] | None = None) -> None:
        """Something was written to the display (a key's result, or this line)."""
        self._last_write = now
        if sig is not None:
            self._last_signature = sig

    def note_error(self, now: float) -> None:
        """An error is on the display: hold it until a key or the hold ends."""
        self._held_until = now + self.error_hold_seconds
        self._last_write = now

    def offer(self, line: str, sig: tuple[object, ...], now: float) -> str:
        """The line to write now, or "" (kept pending, or nothing changed)."""
        if self._last_signature is None:
            self._last_signature = sig  # the first tick is not a change
            return ""
        if sig != self._last_signature:
            self._last_signature = sig
            self._pending = line
        elif self._pending:
            self._pending = line  # the newest line wins, with the clock as it is now
        return self._flush(now, sig)

    def _flush(self, now: float, sig: tuple[object, ...]) -> str:
        if not self._pending:
            return ""
        if now < self._held_until:
            return ""
        if now - self._last_key < self.after_key_seconds:
            return ""
        if now - self._last_write < self.quiet_seconds:
            return ""
        line, self._pending = self._pending, ""
        self.note_written(now, sig)
        return line

    def note_signature(self, sig: tuple[object, ...]) -> None:
        """The listener already knows this state (a key said it, or it changed
        while the window was in the background): never bring it up later."""
        self._last_signature = sig
        self._pending = ""

    def drop_pending(self) -> None:
        """Forget a pending line (the window went to the background)."""
        self._pending = ""
