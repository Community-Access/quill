"""Which engine plays: libmpv, or the plugin helper while plugins are on.

:class:`PluginRoute` is an engine with the same methods as Player's libmpv
engine (``load``, ``play``, ``seek``, ``position_ms``, ``set_volume``,
``set_audio_filters`` and the rest). While plugins are on, Player's panel
holds it in place of the libmpv engine; it plays each item through the
helper when it can, and through libmpv when it cannot. With plugins off it is
not installed at all, so Player is exactly what it always was.

What it does with each case:

* **A file on disk at normal speed:** the helper decodes it, runs Player's own
  effects, the plugins, then the limiter, and plays it.
* **What the helper does not do yet** -- a stream or a private feed, a speed
  other than normal, a crossfade overlap -- plays through libmpv, and the
  reason is said **once** per kind (:data:`FALLBACK_WORDS`), so the listener
  knows the plugins are not in the sound rather than wondering.
* **The helper dies** (a plugin crashed it, the watchdog ended a hung one, the
  device went away): libmpv takes over at the position that was being heard,
  in the same play or pause state, and Player says once "<plugin> stopped
  working; playing without it." The plugins it was running are marked as
  needing attention and are not loaded again in a loop.

Starting the helper takes one to two seconds, so it happens on a background
thread while libmpv keeps playing; the handover reads libmpv's position at the
moment of the switch, so nothing is heard twice.

wx-free: Player hands in its libmpv engine, an ``announce`` that goes through
the announcement service (so it is brailled too, GATE-BRAILLE), ``call_soon``
= ``wx.CallAfter`` and ``run_soon`` = a background thread.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from quill.core.media.plugin_host import protocol
from quill.core.media.plugin_host.errors import PluginHostError, plain
from quill.core.media.plugin_host.filters import helper_filters
from quill.core.media.plugin_host.session import PluginHostSession

_log = logging.getLogger(__name__)

#: Said once each, when an item plays through libmpv while plugins are on.
FALLBACK_WORDS: dict[str, str] = {
    "stream": "Plugins are not used for streams and online items yet; playing it without them.",
    "speed": (
        "Plugins are not used at speeds other than normal yet; playing without them "
        "until the speed is normal again."
    ),
    "crossfade": "While plugins are on, tracks fade out and in rather than overlapping.",
    "open": "Plugins could not play this file; playing it without them.",
    "device": "Plugins could not open the sound card; playing without them.",
}


@dataclass(frozen=True)
class ChainEntry:
    """One plugin the helper should run (what Player checked, and how it was left)."""

    path: str
    name: str
    params: dict[str, float] = field(default_factory=dict)
    sha256: str = ""
    bypass: bool = False
    state: str = ""

    def wire(self) -> dict[str, object]:
        data: dict[str, object] = {
            "path": self.path,
            "params": dict(self.params),
            "bypass": self.bypass,
        }
        if self.sha256:
            data["sha256"] = self.sha256
        if self.state:
            data["state"] = self.state
        return data


MakeSession = Callable[
    [Callable[[str], None], Callable[[protocol.Message], None], str], PluginHostSession
]
"""``make_session(on_lost, on_event, device_name)``."""


def mpv_gain(percent: int) -> float:
    """libmpv's volume is cubic (``(v/100)**3``); the helper's gain matches it."""
    level = max(0, min(100, int(percent))) / 100.0
    return level**3


def _is_local(path: str) -> bool:
    return "://" not in path


class HelperEngine:
    """The helper as an engine: what Player's panel calls, as protocol messages."""

    def __init__(self, session: PluginHostSession, *, clock: Callable[[], float] = time.monotonic):
        self.session = session
        self._clock = clock
        self._paused = True
        self._length_ms = 0
        self._target_ms = 0
        self._target_id = 0  # the open or seek whose landing the position waits for
        self.open_id = 0

    def open(self, path: str, *, start_ms: int, paused: bool) -> int:
        self._paused = paused
        self._target_ms = max(0, start_ms)
        self._length_ms = 0
        ident = self.session.send("open", path=path, start=self._target_ms / 1000.0, paused=paused)
        self._target_id = self.open_id = ident
        return ident

    def opened(self, duration_s: float) -> int:
        self._length_ms = max(0, int(duration_s * 1000))
        return self._length_ms

    def play(self) -> None:
        self._paused = False
        self.session.send("play")

    def pause(self) -> None:
        self._paused = True
        self.session.send("pause")

    def stop(self) -> None:
        self.pause()
        self.seek(0, resume=False)

    def finished(self) -> None:
        self._paused = True

    def seek(self, ms: int, *, resume: bool | None = None) -> None:
        self._target_ms = max(0, int(ms))
        self._target_id = self.session.send("seek", pos=self._target_ms / 1000.0)
        if resume is True and self._paused:
            self.play()
        elif resume is False and not self._paused:
            self.pause()

    def position_ms(self) -> int:
        session = self.session
        if session.position_since < self._target_id:
            return self._target_ms  # the seek has not been heard yet
        heard = session.position
        if not self._paused and session.position_at:
            heard += min(0.5, max(0.0, self._clock() - session.position_at))
        return int(heard * 1000)

    def length_ms(self) -> int:
        return self._length_ms

    def is_playing(self) -> bool:
        return not self._paused

    def set_volume(self, percent: int) -> None:
        self.session.send("volume", gain=mpv_gain(percent))

    def set_filters(self, chain: str) -> None:
        self.session.send("filters", filters=helper_filters(chain))

    def close(self) -> None:
        self.session.close()


class PluginRoute:
    """Player's engine while plugins are on: the helper when it can, libmpv when not."""

    #: Crossfade's handoff asks this before it overlaps two tracks.
    plugin_route = True

    def __init__(
        self,
        *,
        direct: Any,
        make_session: MakeSession,
        announce: Callable[[str], None],
        call_soon: Callable[[Callable[[], None]], None],
        run_soon: Callable[[Callable[[], None]], None],
        on_loaded: Callable[[int], None],
        on_finished: Callable[[], None],
        on_error: Callable[[str], None],
        on_lost: Callable[[str, list[str]], None] | None = None,
        device_for: Callable[[str], str] | None = None,
    ) -> None:
        self.direct = direct
        self._make_session = make_session
        self._announce = announce
        self._call_soon = call_soon
        self._run_soon = run_soon
        self._on_loaded = on_loaded
        self._on_finished = on_finished
        self._on_error = on_error
        self._on_lost_cb = on_lost
        #: libmpv's name for a card (``wasapi/{guid}``, "auto") -> the helper's.
        self._device_for = device_for or (lambda name: "" if name in ("", "auto") else name)
        self.helper: HelperEngine | None = None
        self.on_helper = False  # is the current item playing through the helper?
        self.chain: list[ChainEntry] = []
        self.needs_attention: set[str] = set()
        self.fallbacks = 0
        self._said: set[str] = set()
        self._starting = 0  # generation of the start in flight (0 = none)
        self._generation = 0
        self._path = ""
        self._rate = 1.0
        self._volume = 100
        self._filters = ""
        self._device = ""
        reader = getattr(direct, "audio_device", None)
        self._device_mpv = str(reader() if callable(reader) else "").strip()
        self._handover: tuple[int, bool] | None = None  # libmpv reload: (ms, paused)
        self._helper_handover = False  # the helper's next "opened" is a handover

    # -- turning the helper on and off ------------------------------------------
    @property
    def session(self) -> PluginHostSession | None:
        return self.helper.session if self.helper is not None else None

    @property
    def starting(self) -> bool:
        return self._starting != 0

    def start(self, chain: Sequence[ChainEntry], *, device_name: str = "") -> bool:
        """Start the helper with *chain*, in the background; False when nothing is usable."""
        usable = [c for c in chain if c.path not in self.needs_attention]
        self.chain = list(usable)
        if not usable or self.helper is not None or self._starting:
            return bool(usable) and self.helper is not None
        self._generation += 1
        generation = self._starting = self._generation
        self._device = device_name

        def work() -> None:
            session: PluginHostSession | None = None
            try:
                session = self._make_session(self._lost, self._event, device_name)
                session.start(timeout=20.0)
                with session.loading():
                    reply = session.request(
                        "chain", plugins=[c.wire() for c in usable], timeout=30.0
                    )
                if reply.get("ev") == "error":
                    raise PluginHostError(self._chain_error_words(reply))
            except Exception as error:  # noqa: BLE001 - reported once, Player plays on
                failure = plain(error) or "The plugin helper did not start."
                if session is not None:
                    session.close()
                self._call_soon(lambda: self._start_failed(generation, failure))
                return
            started = session
            self._call_soon(lambda: self._started(generation, started))

        self._run_soon(work)
        return True

    def _chain_error_words(self, reply: protocol.Message) -> str:
        path = str(reply.get("path") or "")
        name = next((c.name for c in self.chain if c.path == path), "")
        if path:
            self.needs_attention.add(path)
        message = str(reply.get("msg") or "it could not be loaded")
        return f"{name} could not be loaded: {message}" if name else message

    def _start_failed(self, generation: int, reason: str) -> None:
        if generation != self._starting:
            return
        self._starting = 0
        self._announce(f"{reason.rstrip('.')}. Playing without plugins.")

    def _started(self, generation: int, session: PluginHostSession) -> None:
        if generation != self._starting:  # turned off while it started
            session.close()
            return
        self._starting = 0
        self.helper = HelperEngine(session)
        self.helper.set_volume(self._volume)
        if self._filters:
            self.helper.set_filters(self._filters)
        device_matched = session.ready_info.get("device_matched", True)
        if self._device and device_matched is False:
            self._announce(
                "Plugins play through the default sound card; the one you chose was not found."
            )
        if self._path and self._usable_now(self._path, say=True):
            self._to_helper()

    def stop_plugins(self) -> None:
        """Turn plugins off: back to libmpv where the listener is, quietly."""
        self._starting = 0
        helper, self.helper = self.helper, None
        if helper is None:
            return
        if self.on_helper:
            self._to_direct(helper.position_ms(), not helper.is_playing())
        self.on_helper = False
        helper.close()

    def update_chain(self, chain: Sequence[ChainEntry], *, on_done: Callable[[str], None]) -> None:
        """A new chain (added, removed, moved): swapped in at a block boundary.

        ``on_done("")`` when it is in place, or with the reason it is not.
        """
        self.chain = [c for c in chain if c.path not in self.needs_attention]
        helper = self.helper
        if helper is None:
            on_done("")
            return
        specs = [c.wire() for c in self.chain]
        pipe = helper.session  # the helper's stdin and stdout: no network

        def work() -> None:
            try:
                with pipe.loading():
                    reply = pipe.request("chain", plugins=specs, timeout=30.0)
                reason = self._chain_error_words(reply) if reply.get("ev") == "error" else ""
            except PluginHostError as error:
                reason = plain(error)
            self._call_soon(lambda: on_done(reason))

        self._run_soon(work)

    # -- moving between engines ---------------------------------------------------
    def _usable_now(self, path: str, *, say: bool) -> bool:
        """Can the helper play *path* now? If not, say why (once)."""
        reason = ""
        if not _is_local(path):
            reason = "stream"
        elif abs(self._rate - 1.0) > 0.001:
            reason = "speed"
        if reason and say:
            self.say_once(reason)
        return not reason

    def say_once(self, kind: str) -> None:
        if kind not in self._said:
            self._said.add(kind)
            self._announce(FALLBACK_WORDS[kind])

    def _to_helper(self) -> None:
        """libmpv is playing (or parked on) the item: move it onto the helper."""
        helper = self.helper
        if helper is None:
            return
        ms = int(self.direct.position_ms())
        paused = not self.direct.is_playing()
        loaded = int(self.direct.length_ms()) > 0
        try:
            self.direct.close()
        except Exception:  # noqa: BLE001 - it is being replaced either way
            _log.debug("libmpv close failed at the handover", exc_info=True)
        self._helper_handover = loaded
        helper.open(self._path, start_ms=ms, paused=paused)
        self.on_helper = True

    def _to_direct(self, ms: int, paused: bool) -> None:
        """Put libmpv back on the item at *ms*, in the same play or pause state."""
        self.on_helper = False
        self._handover = (ms, paused)
        if self._path:
            self.direct.load(self._path)

    # -- the engine protocol --------------------------------------------------------
    def _active(self) -> Any:
        return self.helper if self.on_helper and self.helper is not None else self.direct

    def load(self, path: str) -> bool:
        self._path = path
        self._handover = None
        self._helper_handover = False
        helper = self.helper
        if helper is not None and self._usable_now(path, say=True):
            if not self.on_helper:
                try:
                    self.direct.close()
                except Exception:  # noqa: BLE001
                    pass
            self.on_helper = True
            helper.open(path, start_ms=0, paused=True)
            return True
        self.on_helper = False
        return bool(self.direct.load(path))

    def close(self) -> None:
        if self.on_helper and self.helper is not None:
            self.helper.pause()
        self.direct.close()

    def terminate(self) -> None:
        self.stop_plugins()
        terminate = getattr(self.direct, "terminate", None)
        if callable(terminate):
            terminate()

    def play(self) -> None:
        self._active().play()

    def pause(self) -> None:
        self._active().pause()

    def stop(self) -> None:
        self._active().stop()

    def seek(self, ms: int, *, resume: bool | None = None) -> None:
        self._active().seek(ms, resume=resume)

    def position_ms(self) -> int:
        return int(self._active().position_ms())

    def length_ms(self) -> int:
        return int(self._active().length_ms())

    def is_playing(self) -> bool:
        return bool(self._active().is_playing())

    def set_volume(self, percent: int) -> None:
        self._volume = int(percent)
        self.direct.set_volume(percent)
        if self.helper is not None:
            self.helper.set_volume(percent)

    def set_rate(self, rate: float) -> None:
        self._rate = float(rate)
        self.direct.set_rate(rate)
        if self.on_helper and self.helper is not None and abs(self._rate - 1.0) > 0.001:
            self.say_once("speed")
            self._to_direct(self.helper.position_ms(), not self.helper.is_playing())
            self.helper.pause()
        elif (
            not self.on_helper
            and self.helper is not None
            and self._path
            and self._usable_now(self._path, say=False)
            and int(self.direct.length_ms()) > 0
        ):
            self._to_helper()  # back to normal speed: back through the plugins

    def set_audio_filters(self, chain: str) -> None:
        self._filters = chain
        self.direct.set_audio_filters(chain)
        if self.helper is not None:
            self.helper.set_filters(chain)

    def audio_filters(self) -> str:
        return self._filters

    def set_audio_device(self, name: str) -> None:
        """A new sound card: libmpv takes it, and the helper reopens on it at the
        heard place with the plugins kept -- nothing is said, the listener chose it.
        Only a card the helper cannot open falls back to libmpv (said once)."""
        self.direct.set_audio_device(name)
        if name.strip() == self._device_mpv:
            return
        self._device_mpv = name.strip()
        self._device = self._device_for(self._device_mpv)
        session = self.session
        if session is None:
            return
        try:
            session.send("device", name=self._device)
        except PluginHostError:
            pass  # a helper already gone is reported by its loss

    @property
    def device_name(self) -> str:
        """The card the helper plays on ("" with no helper)."""
        session = self.session
        return session.device_name if session is not None else ""

    def _device_failed(self) -> None:
        """The helper could not open a card: libmpv plays on, said once."""
        helper = self.helper
        if helper is None:
            return
        self.say_once("device")
        self.helper = None
        self._starting = 0
        if self.on_helper:
            self._to_direct(helper.position_ms(), not helper.is_playing())
        self.on_helper = False
        helper.close()

    def refuses_handoff(self) -> bool:
        """Crossfade asks before overlapping two tracks: not while plugins are on."""
        self.say_once("crossfade")
        return True

    def __getattr__(self, name: str) -> Any:
        # Anything else (the sound card, ReplayGain, the speed helpers) is libmpv's.
        if name.startswith("__") or name == "direct":
            raise AttributeError(name)
        return getattr(self.direct, name)

    # -- what libmpv says ---------------------------------------------------------
    def direct_loaded(self, length_ms: int) -> None:
        """libmpv finished loading: a handover resumes in place; anything else is news."""
        handover, self._handover = self._handover, None
        if handover is not None:
            ms, paused = handover
            self.direct.seek(ms, resume=not paused)
            return
        self._on_loaded(length_ms)

    def direct_finished(self) -> None:
        if not self.on_helper:
            self._on_finished()

    def direct_error(self, message: str) -> None:
        if not self.on_helper:
            self._on_error(message)

    # -- what the helper says (its reader thread) -----------------------------------
    def _event(self, message: protocol.Message) -> None:
        kind = message.get("ev")
        if kind == "opened":
            duration = message.get("duration")
            ident = message.get("id")
            seconds = float(duration) if isinstance(duration, (int, float)) else 0.0
            self._call_soon(lambda: self._helper_opened(ident, seconds))
        elif kind == "eof":
            self._call_soon(self._helper_finished)
        elif kind == "error" and message.get("cmd") == "open":
            ident = message.get("id")
            self._call_soon(lambda: self._helper_open_failed(ident))
        elif kind == "error" and message.get("cmd") == "device":
            self._call_soon(self._device_failed)
        elif kind == "error" and message.get("cmd") == "process":
            path = str(message.get("path") or "")
            self._call_soon(lambda: self._plugin_failed(path))

    def _helper_opened(self, ident: object, seconds: float) -> None:
        helper = self.helper
        if helper is None or ident != helper.open_id or not self.on_helper:
            return
        length = helper.opened(seconds)
        if self._helper_handover:
            self._helper_handover = False
            return
        self._on_loaded(length)

    def _helper_finished(self) -> None:
        if self.on_helper and self.helper is not None:
            self.helper.finished()
            self._on_finished()

    def _helper_open_failed(self, ident: object) -> None:
        helper = self.helper
        if helper is None or ident != helper.open_id or not self.on_helper:
            return
        self.say_once("open")
        handover = self._helper_handover
        self._helper_handover = False
        self.on_helper = False
        if handover:
            self._to_direct(helper.position_ms(), not helper.is_playing())
        else:
            self.direct.load(self._path)

    def _plugin_failed(self, path: str) -> None:
        name = next((c.name for c in self.chain if c.path == path), "A plugin")
        self.needs_attention.add(path)
        self._announce(f"{name} stopped working and was bypassed.")

    # -- the helper died --------------------------------------------------------
    def _lost(self, reason: str) -> None:
        """Reader thread: hand the recovery to the UI thread."""
        self._call_soon(lambda: self._recover(reason))

    def _recover(self, reason: str) -> None:
        helper, self.helper = self.helper, None
        if helper is None:  # already recovered, or stopped on purpose
            return
        _log.warning("Plugin helper lost: %s", reason)
        self.fallbacks += 1
        running = [c for c in self.chain if not c.bypass] or self.chain
        self.needs_attention.update(c.path for c in running)
        if self.on_helper:
            self._to_direct(helper.position_ms(), not helper.is_playing())
        self.on_helper = False
        names = [c.name for c in running]
        who = names[0] if len(names) == 1 else "The plugin chain"
        verb = "stopped responding" if helper.session.stalled else "stopped working"
        self._announce(f"{who} {verb}; playing without it.")
        if self._on_lost_cb is not None:
            self._on_lost_cb(reason, [c.path for c in running])


__all__ = ["FALLBACK_WORDS", "ChainEntry", "HelperEngine", "PluginRoute", "mpv_gain"]
