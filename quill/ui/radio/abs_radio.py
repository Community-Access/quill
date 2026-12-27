"""Quill Radio's adapter for Audiobookshelf: wiring only, no second implementation.

Everything that decides anything lives in shared code -- the client, the
rows, the playback arithmetic and the progress reports in
``quill/core/audiobookshelf/``, the connect, certificate and servers windows
in ``quill/ui/audiobookshelf_*.py`` -- and Quill Player reaches the same
code through its own adapter. This module only plugs those into Radio's
seams, the way ``main_frame_hosted_ai.py`` plugs the hosted AI into QUILL:

* **The browse tree** activates an Audiobookshelf row through
  :func:`perform` (``browse_actions`` routes every ``abs`` id here).
* **The player** asks :func:`engine_url` for the address to open (the only
  place the token is added), :func:`start_ms` for where to start,
  :func:`apply_chapters` for the chapters, :func:`remember` for the place
  when playback leaves a book, and :func:`handle_finished` when a file ends.
* **The app** calls :func:`install` once and :func:`on_state` on every state
  change, which reports the place every 30 seconds while playing and at once
  on pause. Reports run on the app's task manager, never on the UI thread,
  and never hold playback up: an unanswered one is queued and sent later.

Every hook is one source-string check for anything that is not an
Audiobookshelf play.
"""

from __future__ import annotations

import weakref
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from quill.core.audiobookshelf import browse as abs_browse
from quill.core.audiobookshelf import playback as abs_playback
from quill.core.audiobookshelf.progress import SYNC_INTERVAL_SECONDS, Outcome

__all__ = [
    "MENU_COMMAND",
    "apply_chapters",
    "engine_url",
    "handle_finished",
    "install",
    "is_abs_station",
    "on_state",
    "open_servers",
    "perform",
    "remember",
    "start_ms",
]

#: The Radio command (``APP_KEYMAPS["radio"]``) that opens the Servers window.
MENU_COMMAND = "radio.audiobookshelf_servers"
CLIENT_NAME = "Quill Radio"

_APP: weakref.ref[Any] | None = None
_TIMER: Any = None
#: Where each just-registered track should start, in ms (consumed once).
_PENDING_START: dict[str, int] = {}
#: Playbacks that have already said "not answering" once.
_WARNED: set[int] = set()


# -- the shared windows' host ------------------------------------------------


def _ui_host(parent: Any, task_manager: Any, announce: Callable[[str], None], safe_mode: bool):
    from quill.core.paths import app_data_dir
    from quill.ui.audiobookshelf_connect import AbsUiHost

    def submit(name: str, work: Callable[[], Any], ok: Any, fail: Any) -> None:
        task_manager.submit(
            name,
            lambda **_kw: work(),
            on_success=lambda _op, result: ok(result),
            on_failure=lambda _op, error: fail(error),
        )

    return AbsUiHost(
        parent=parent,
        submit=submit,
        announce=announce,
        data_dir=app_data_dir(),
        safe_mode=safe_mode,
        client_name=CLIENT_NAME,
    )


def _tree_host(tree: Any) -> Any:
    return _ui_host(tree._win, tree._task_manager, tree._announce, bool(tree._safe_mode))


def open_servers(app: Any) -> None:
    """Station > Audiobookshelf Servers...: the shared Servers window."""
    from quill.ui.audiobookshelf_servers import manage_servers

    if app._safe_mode:
        app._announce("Audiobookshelf is turned off in Safe Mode.")
        return
    manage_servers(_ui_host(app.frame, app._task_manager, app._announce, False))


# -- browse rows -------------------------------------------------------------


def perform(tree: Any, node_id: str) -> None:
    """Activate an Audiobookshelf row in Browse (UI thread)."""
    from quill.ui.audiobookshelf_connect import connect_server
    from quill.ui.audiobookshelf_servers import manage_servers

    kind, args = abs_browse.split_id(node_id)
    if kind == "absplay" and len(args) >= 4:
        _play(tree, args)
    elif kind == abs_browse.ACTION_CONNECT:
        if connect_server(_tree_host(tree)) is not None:
            tree._reload_source_branch(abs_browse.ROOT_ID)
    elif kind == abs_browse.ACTION_SERVERS:
        manage_servers(_tree_host(tree))
        tree._reload_source_branch(abs_browse.ROOT_ID)
    elif kind == "abssignin" and args:
        _sign_in(tree, args[0])
    elif kind == "absretry":
        tree._reload_source_branch(abs_browse.ROOT_ID)
    elif kind == "abssend":
        _send_waiting(tree)
    elif kind == "abssearch" and len(args) >= 2:
        _search(tree, args)


def _sign_in(tree: Any, server_id: str) -> None:
    from quill.core.audiobookshelf.servers import ServerStore
    from quill.ui.audiobookshelf_connect import connect_server

    host = _tree_host(tree)
    server = ServerStore(host.data_dir).get(server_id)
    if server is not None and connect_server(host, existing=server) is not None:
        tree._reload_source_branch(abs_browse.ROOT_ID)


def _send_waiting(tree: Any) -> None:
    from quill.core.audiobookshelf.progress import PendingStore, flush_pending
    from quill.core.audiobookshelf.servers import ServerStore

    host = _tree_host(tree)

    def work() -> int:
        pending = PendingStore(host.data_dir)
        for server in ServerStore(host.data_dir).load():
            client = abs_browse.client_for(server, host.data_dir, safe_mode=host.safe_mode)
            if client is not None:
                try:
                    flush_pending(client, server.id, pending)
                except Exception:  # noqa: BLE001 - the count below says what is left
                    continue
        return pending.count()

    def ok(left: Any) -> None:
        host.announce(
            "Sent." if not left else f"{left} still waiting; the server is not answering."
        )
        tree._reload_source_branch(abs_browse.ROOT_ID)

    host.submit("abs-send", work, ok, lambda _e: host.announce("Nothing could be sent."))


def _search(tree: Any, args: list[str]) -> None:
    """Search This Library...: a results folder right under the search row."""
    from quill.core.radio.browse_nodes import folder
    from quill.ui.radio.browse_actions import _ask

    query = _ask(tree, title="Search This Library", prompt="Title, author or narrator:")
    if not query:
        return
    widget = tree._tree
    row = widget.GetSelection()
    parent = widget.GetItemParent(row)
    child, cookie = widget.GetFirstChild(parent)
    while child.IsOk():  # one results folder per library: the newest search
        data = widget.GetItemData(child) or {}
        following = widget.GetNextChild(parent, cookie)[0]
        if str(data.get("node_id", "")).startswith("abssearchresults"):
            widget.Delete(child)
        child = following
    node_id = abs_browse.make_id("abssearchresults", args[0], args[1], query)
    node = folder(node_id, f'Results for "{query}"')
    item = widget.InsertItem(parent, row, node.label)
    widget.SetItemData(item, tree._row_data(node))
    widget.SetItemData(widget.AppendItem(item, "Loading..."), dict(tree._placeholder()))
    widget.SelectItem(item)
    widget.Expand(item)


# -- playing ------------------------------------------------------------------


def is_abs_station(station: object | None) -> bool:
    return str(getattr(station, "source", "")) == abs_playback.SOURCE


def _active(station: object | None) -> abs_playback.Playback | None:
    if not is_abs_station(station):
        return None
    return abs_playback.active_for(str(getattr(station, "stream_url", "")))


def _station_for(play: abs_playback.Playback, url: str) -> Any:
    from quill.core.radio.models import RadioStation

    return RadioStation(
        name=play.display_name(),
        stream_url=url,
        homepage=play.server.base_url,
        tags=(play.author,) if play.author else (),
        source=abs_playback.SOURCE,
        is_recording=True,
    )


def _play(tree: Any, args: list[str]) -> None:
    server_id, item_id, episode_id, where = args[:4]
    host = _tree_host(tree)
    start = None if where == "resume" else float(where or 0)
    host.announce("Opening...")

    def work() -> abs_playback.Playback:
        return abs_playback.open_playback(
            host.data_dir, server_id, item_id, episode_id, start=start, safe_mode=host.safe_mode
        )

    def ok(play: Any) -> None:
        if isinstance(play, abs_playback.Playback):
            begin(tree._controller, play, host.announce, resumed=start is None)

    def fail(error: Any) -> None:
        from quill.core.audiobookshelf.errors import AbsUnauthorizedError
        from quill.core.audiobookshelf.servers import ServerStore
        from quill.core.audiobookshelf.wording import connect_failure

        server = ServerStore(host.data_dir).get(server_id)
        name = server.name if server is not None else "The server"
        if isinstance(error, AbsUnauthorizedError):
            from quill.ui.audiobookshelf_connect import say_later

            ServerStore(host.data_dir).mark_sign_in_needed(server_id)
            tree._reload_source_branch(abs_browse.ROOT_ID)  # first: the rebuild moves focus
            say_later(host, f"{name}'s sign-in has expired. Choose Sign In to {name} Again.")
            return
        if server is None:
            host.announce("That server is no longer connected.")
            return
        host.announce(connect_failure(error, server.address, used_token=True).spoken)

    host.submit("abs-play", work, ok, fail)


def begin(
    controller: Any, play: abs_playback.Playback, announce: Callable[[str], None], *, resumed: bool
) -> None:
    """Hand an opened session to Radio's player, and say what happened, once."""
    from quill.core.audiobookshelf.wording import starting

    url = abs_playback.register(play)
    local_ms = int(play.local_seconds(play.start_position) * 1000)
    _PENDING_START[url] = local_ms
    controller.play_station(_station_for(play, url))
    position_ms = int(play.start_position * 1000)
    announce(starting(play.title, position_ms, resumed=resumed, verbosity=_resume_verbosity()))


def _resume_verbosity() -> str:
    """Radio's Resume announcement setting (spoken, brief or silent)."""
    try:
        from quill.core.settings import load_settings

        return str(load_settings().radio_resume_announcement)
    except Exception:  # noqa: BLE001 - an unreadable setting is the default
        return "spoken"


# -- the player's hooks --------------------------------------------------------


def engine_url(station: Any) -> Any:
    """The station the engine opens: with the token, for an Audiobookshelf play."""
    play = _active(station)
    if play is None:
        return station
    return replace(station, stream_url=play.engine_url())


def start_ms(station: object | None) -> int | None:
    """Where an Audiobookshelf track starts (ms), or ``None`` for anything else."""
    if not is_abs_station(station):
        return None
    return _PENDING_START.pop(str(getattr(station, "stream_url", "")), 0)


def apply_chapters(controller: Any, station: object | None) -> bool:
    """Give Radio's chapter commands the book's chapters. True when it was ours."""
    play = _active(station)
    if play is None:
        return is_abs_station(station)
    controller._episode_chapters = play.chapter_marks()
    return True


def remember(controller: Any) -> bool:
    """Report the place as playback leaves a book. True when it was ours."""
    station = getattr(getattr(controller, "_state", None), "station", None)
    play = _active(station)
    if play is None:
        return is_abs_station(station)
    try:
        position = int(controller.position_ms())
    except Exception:  # noqa: BLE001 - no position, nothing to say
        return True
    if not play.is_at_end(position):  # the end is handle_finished's to report
        _report(play, position, announce=_app_announce(), on_leave=True)
    return True


def handle_finished(controller: Any) -> bool:
    """A file ended: the next part of the book, or the book is finished."""
    from quill.ui.radio.playback_state import RadioPlayerState

    station = getattr(getattr(controller, "_state", None), "station", None)
    play = _active(station)
    if play is None:
        return False
    old_url = str(getattr(station, "stream_url", ""))
    if play.next_track() is not None:
        url = abs_playback.register(play)
        _PENDING_START[url] = 0
        controller.play_station(_station_for(play, url))
        return True
    abs_playback.forget(old_url)
    end_ms = int(max(0.0, play.session.duration - play.track.start_offset) * 1000)
    announce = _app_announce()
    name = play.server.name

    def done(outcome: Outcome) -> None:
        if announce is None:
            return
        if outcome is Outcome.SENT:
            announce(f"Finished {play.title}. Marked finished on {name}.")
        else:
            announce(f"Finished {play.title}. {name} will be told when it answers.")

    _report(play, end_ms, announce=None, closing=True, done=done)
    controller._set_state(RadioPlayerState.STOPPED, message=f"Finished {play.title}.")
    return True


def _report(
    play: abs_playback.Playback,
    local_ms: int,
    *,
    announce: Callable[[str], None] | None,
    closing: bool = False,
    on_leave: bool = False,
    done: Callable[[Outcome], None] | None = None,
) -> None:
    """Send the place on the task manager; say once if it had to wait."""
    sequence = play.reporter.next_sequence()  # taken here, so order is kept

    def work() -> Outcome:
        return play.report(local_ms, sequence=sequence, closing=closing)

    def ok(outcome: Any) -> None:
        if done is not None:
            done(outcome)
        if outcome is Outcome.QUEUED and on_leave and announce and id(play) not in _WARNED:
            _WARNED.add(id(play))
            announce(
                f"{play.server.name} is not answering. Your place is saved here and will "
                "be sent later."
            )

    app = _APP() if _APP is not None else None
    manager = getattr(app, "_task_manager", None)
    if manager is None:
        return  # no app to run it on (a test controller): the next report covers it
    manager.submit(
        "abs-progress",
        lambda **_kw: work(),
        on_success=lambda _op, outcome: ok(outcome),
        on_failure=None,
    )


# -- the app -----------------------------------------------------------------


def _app_announce() -> Callable[[str], None] | None:
    app = _APP() if _APP is not None else None
    return getattr(app, "_announce", None)


def install(app: Any) -> None:
    """Called once by the Radio app, after its task manager exists."""
    global _APP
    _APP = weakref.ref(app)


def on_state(app: Any, state: Any) -> None:
    """Every playback state change: report on pause, tick while playing."""
    from quill.ui.radio.playback_state import RadioPlayerState

    if _APP is None or _APP() is not app:
        install(app)
    play = _active(getattr(state, "station", None))
    playing = play is not None and state.state == RadioPlayerState.PLAYING
    _tick_while(app, playing)
    if play is not None and state.state == RadioPlayerState.PAUSED:
        controller = getattr(app, "_radio_controller", None)
        if controller is not None:
            _report(play, int(controller.position_ms()), announce=None)


def _tick_while(app: Any, playing: bool) -> None:
    global _TIMER
    import wx

    if not playing:
        if _TIMER is not None:
            _TIMER.Stop()
        return
    if _TIMER is None:
        _TIMER = wx.Timer()
        _TIMER.Bind(wx.EVT_TIMER, lambda _e: _tick(app))
    if not _TIMER.IsRunning():
        _TIMER.Start(int(SYNC_INTERVAL_SECONDS * 1000))


def _tick(app: Any) -> None:
    controller = getattr(app, "_radio_controller", None)
    station = getattr(getattr(controller, "state", None), "station", None)
    play = _active(station)
    if controller is None or play is None:
        _tick_while(app, False)
        return
    _report(play, int(controller.position_ms()), announce=None)
