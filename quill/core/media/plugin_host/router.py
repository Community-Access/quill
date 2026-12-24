"""Which engine plays: libmpv, or the plugin helper while a chain is on.

With no plugins on, Player uses libmpv exactly as today (zero cost when off).
With a chain on, the helper decodes, runs the chain and plays, and libmpv is
stopped. If the helper dies -- a plugin crashed it, or it was killed -- the
router puts libmpv back at the position that was being heard, in the same
play or pause state, and says so **once** ("<plugin> stopped working; playing
without it."). The plugins it was running are marked as needing attention, so
they are not loaded again in a loop; the user turns the chain back on.

wx-free: Player hands in its libmpv engine (as :class:`DirectEngine`), an
``announce`` that goes through the announcement service (so it is brailled
too, GATE-BRAILLE), and ``call_soon`` = ``wx.CallAfter``, because the loss is
noticed on the session's reader thread.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

from quill.core.media.plugin_host.session import PluginHostSession

_log = logging.getLogger(__name__)


class DirectEngine(Protocol):
    """The part of Player's libmpv engine the router needs."""

    def load(self, path: str, *, start: float, paused: bool) -> None: ...

    def stop(self) -> None: ...

    def position(self) -> float:
        """Where playback is now, in seconds."""
        ...


@dataclass(frozen=True)
class ChainEntry:
    """One plugin the user put in the chain."""

    path: str
    name: str
    params: dict[str, float]


class PluginChainRouter:
    """Routes playback between libmpv and the helper, and recovers from a crash."""

    def __init__(
        self,
        *,
        direct: DirectEngine,
        make_session: Callable[[Callable[[str], None]], PluginHostSession],
        announce: Callable[[str], None],
        call_soon: Callable[[Callable[[], None]], None],
    ) -> None:
        self._direct = direct
        self._make_session = make_session
        self._announce = announce
        self._call_soon = call_soon
        self._session: PluginHostSession | None = None
        self._chain: list[ChainEntry] = []
        self._path = ""
        self.needs_attention: set[str] = set()
        self.fallbacks = 0

    @property
    def on_helper(self) -> bool:
        return self._session is not None

    def start_chain(self, chain: Sequence[ChainEntry], *, path: str, paused: bool) -> None:
        """Move playback of *path* onto the helper with *chain*.

        libmpv keeps playing while the helper starts and loads the chain (a
        cold start is about two seconds); the position is read at the moment
        of the handover, so nothing is heard twice.
        """
        usable = [c for c in chain if c.path not in self.needs_attention]
        if not usable:
            return
        session = self._make_session(self._lost)
        session.start()
        session.request(
            "chain", plugins=[{"path": c.path, "params": c.params} for c in usable], timeout=30.0
        )
        start = self._direct.position()
        self._direct.stop()
        session.send("open", path=path, start=start, paused=paused)
        self._session, self._chain, self._path = session, list(usable), path

    def stop_chain(self) -> float:
        """Back to libmpv on purpose (Effects off); return the position handed over."""
        session, self._session = self._session, None
        if session is None:
            return 0.0
        position, paused = session.position, session.paused
        session.close()
        self._direct.load(self._path, start=position, paused=paused)
        return position

    # -- the helper died ------------------------------------------------
    def _lost(self, reason: str) -> None:
        """Reader thread: hand the recovery to the UI thread."""
        self._call_soon(lambda: self._recover(reason))

    def _recover(self, reason: str) -> None:
        session, self._session = self._session, None
        if session is None:  # already recovered, or stopped on purpose
            return
        _log.warning("Plugin helper lost: %s", reason)
        self.fallbacks += 1
        self.needs_attention.update(c.path for c in self._chain)
        self._direct.load(self._path, start=session.position, paused=session.paused)
        names = [c.name for c in self._chain]
        who = names[0] if len(names) == 1 else "The plugin chain"
        self._announce(f"{who} stopped working; playing without it.")


__all__ = ["ChainEntry", "DirectEngine", "PluginChainRouter"]
