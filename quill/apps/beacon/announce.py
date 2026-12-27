"""Accessible announcement helpers (PRD sections 17.6, 18.4).

QuillBeacon announces through the status bar (always visible, screen-reader
reachable) and an optional wx bell, never through color or transient popups.
``Announcer`` wraps a wx frame's status bar so the rest of the UI calls one
method and stays consistent. verbosity controls how much is spoken.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Literal

from quill.core.announce.levels import LEVELS

Verbosity = Literal["minimal", "normal", "verbose"]
Problem = Literal["", "warning", "error"]

#: The family's one order of the three levels (quill/core/announce/levels.py).
_VERBOSITY_ORDER = {level: index for index, level in enumerate(LEVELS)}

#: An identical routine message inside this window is spoken once. Beacon's
#: result counts and filter read-outs repeat on every keystroke of a search, and
#: the same words twice in a second is noise, not news. A failure is never
#: collapsed (the policy never dedupes an ERROR).
SPEECH_REPEAT_SECONDS = 1.0


def _load_shared_settings() -> Any:
    """The family settings every other app reads its announcement choices from."""
    from quill.core.settings import load_settings

    return load_settings()


def _shared_settings_stamp() -> object:
    """Changes whenever the shared settings file does; cheap enough per message."""
    from quill.core.settings import settings_path

    try:
        stat = settings_path().stat()
    except OSError:
        return None
    return (stat.st_mtime_ns, stat.st_size)


class _ServiceHost:
    """What ``build_announcement_service`` reads from a shell, for Beacon.

    Beacon is not an ``AppShellFrame`` and keeps no ``settings`` of its own, so
    this carries the shared settings and the frame's speech engine to the one
    factory every other app is wired by (#2743).
    """

    def __init__(self, engine: Any, settings: Any) -> None:
        self._announcement_engine = engine
        self.settings = settings

    def _set_status_quiet(self, _text: str) -> None:
        """The status bar is already written by ``Announcer.say`` itself."""


class Announcer:
    """Status-bar announcer with configurable verbosity (PRD 18.4, 29.2)."""

    def __init__(
        self,
        frame,
        *,
        verbosity: Verbosity = "normal",
        load_settings: Callable[[], Any] | None = None,
        settings_stamp: Callable[[], object] | None = None,
    ) -> None:
        self.frame = frame
        self.verbosity = verbosity
        self._load_settings = load_settings or _load_shared_settings
        self._settings_stamp = settings_stamp or _shared_settings_stamp
        self._stamp: object = None
        self._host: _ServiceHost | None = None

    def set_verbosity(self, v: Verbosity) -> None:
        self.verbosity = v

    def say(
        self,
        message: str,
        level: Verbosity = "normal",
        *,
        sound: str = "",
        problem: Problem = "",
    ) -> None:
        """Announce ``message`` if verbosity permits (#1300).

        QuillBeacon had **no screen-reader speech at all**: this method set
        the status bar and, failing that, the window title -- and screen
        readers announce neither on their own. So "QuillBeacon ready",
        result counts, filter changes and undo confirmations were silent.
        The status bar still updates (the visual floor), and the message now
        also goes to the announcement service, which speaks it, brailles it
        and cues it.

        The two positional parameters are unchanged on purpose: Beacon's ~40
        call sites keep working untouched. ``sound`` is keyword-only and names
        a :class:`~quill.core.sound_events.SoundEvent` to lead with, for the
        two moments Beacon has an earcon for -- an item captured and a sync
        finishing (#1302).

        ``problem`` is the priority a level cannot express: "warning" for
        something that did not go as asked, "error" for a failure. A problem is
        never filtered by verbosity -- "minimal" asks for less chatter, not for
        silence about what broke -- and it interrupts speech as the shared
        "Interrupt speech for" setting says, while an error also holds on the
        braille display.
        """
        if not problem and _VERBOSITY_ORDER[level] > _VERBOSITY_ORDER[self.verbosity]:
            return
        bar = self.frame.GetStatusBar() if hasattr(self.frame, "GetStatusBar") else None
        if bar is not None:
            self.frame.SetStatusText(message)
        else:
            self.frame.SetTitle(message)
        self._speak(message, level, sound, problem)

    def fail(self, message: str) -> None:
        """Announce a failure: always heard, whatever the verbosity."""
        self.say(message, problem="error")

    def _speak(
        self, message: str, level: Verbosity, sound: str = "", problem: Problem = ""
    ) -> None:
        """Hand the message to the announcement service; never raises.

        Best-effort by design: an announcement failing must not break the
        action the user just took, and Beacon ran without any speech at all
        until now, so a silent fallback is no worse than the status quo.
        """
        try:
            from quill.core.announce import Announcement, Severity

            service = self._service()
            if service is None:
                return
            if problem == "error":
                severity = Severity.ERROR
            elif problem == "warning":
                severity = Severity.WARNING
            else:
                # "verbose" is detail the user opted into; the rest is worth
                # hearing but never worth interrupting for.
                severity = Severity.ROUTINE if level == "verbose" else Severity.INFO
            service.announce(Announcement(text=message, severity=severity, sound_event=sound))
        except Exception:  # noqa: BLE001 - announcing must never break Beacon
            return

    def _service(self):
        """Beacon's announcement service, built on first use by the shared wiring.

        ``build_announcement_service`` is what gives Beacon the same policy as
        every other app: the user's braille, earcon and "Interrupt speech for"
        settings, the braille burst coalescer and sticky errors (#2743). Before
        this, Beacon built a bare service that knew none of them. The settings
        are re-read whenever the shared file changes, so a choice made in
        another app applies here without a restart.
        """
        service = getattr(self, "_announcement_service", None)
        stamp = self._settings_stamp()
        if service is not None:
            if stamp != self._stamp and self._host is not None:
                self._stamp = stamp
                self._host.settings = self._load_settings()
                service.set_policy(self._policy(self._host.settings))
            return service
        engine = getattr(self.frame, "_announcement_engine", None)
        if engine is None:
            from quill.platform.windows.prism_bridge import AnnouncementEngine

            engine = AnnouncementEngine()
            self.frame._announcement_engine = engine
        from quill.ui.announce_wiring import build_announcement_service

        self._stamp = stamp
        self._host = _ServiceHost(engine, self._load_settings())
        service = build_announcement_service(self._host)
        service.set_policy(self._policy(self._host.settings))
        self._announcement_service = service
        return service

    @staticmethod
    def _policy(settings: Any):
        """The shared policy, plus Beacon's collapse of an identical repeat."""
        from quill.core.announce import AnnouncementPolicy
        from quill.core.announce.message import Channel
        from quill.core.announce.policy import DEDUPE_SECONDS
        from quill.ui.announce_wiring import policy_modes_from_settings

        dedupe = dict(DEDUPE_SECONDS)
        seconds = getattr(settings, "announcement_braille_dedupe_seconds", None)
        if seconds is not None:
            dedupe[Channel.BRAILLE] = float(seconds)
        dedupe[Channel.SPEECH] = SPEECH_REPEAT_SECONDS
        return AnnouncementPolicy(policy_modes_from_settings(settings), dedupe_seconds=dedupe)

    def announce_count(self, count: int, filtered: bool = False) -> None:
        word = "results" if count != 1 else "result"
        if filtered:
            self.say(f"{count} {word} (filtered)")
        else:
            self.say(f"{count} {word}")

    def announce_filters(self, filters: list[str]) -> None:
        if not filters:
            self.say("No filters active", "minimal")
            return
        self.say("Filters: " + ", ".join(filters))

    def where_am_i(self, context: dict) -> str:
        """Build the 'Where Am I?' announcement string (PRD 17.6)."""
        parts = []
        if context.get("area"):
            parts.append(context["area"])
        if context.get("collection"):
            parts.append(f"collection {context['collection']}")
        if context.get("search"):
            parts.append(f"search '{context['search']}'")
        if context.get("filters"):
            parts.append("filters " + ", ".join(context["filters"]))
        if context.get("sort"):
            parts.append(f"sort {context['sort']}")
        if context.get("selected"):
            parts.append(f"selected {context['selected']}")
        if context.get("position") and context.get("count"):
            parts.append(f"{context['position']} of {context['count']}")
        if context.get("sync"):
            parts.append(f"sync {context['sync']}")
        return ". ".join(parts) if parts else "QuillBeacon"
