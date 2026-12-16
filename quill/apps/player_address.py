"""QUILL Player opens a web address, and a second launch hands its files over.

Two routes reach the Player with something to play: its command line (Explorer's
Open With, QUILL's Tools > Media, the WordPress player's "Open in Quill Media
Player", which passes the file's https address), and a second launch while the
Player is already running. Before 2026-11-04 the first route read every argument
as a file path, so ``https://site/a.mp3`` became ``https:\\site\\a.mp3`` and
nothing played, and the second route dropped its arguments and was never read.

An address is played the way a local file is: the shared transport panel loads
it and the engine streams it. The library skips signed links. Playback positions
are saved for local items only. Only
``https`` is accepted; ``http`` is refused in words, the same rule the
connection to a WordPress site follows.

The hand-over rides the family's IPC queue (``quill.core.ipc``), whose request
carries a ``Path``. A ``Path`` folds the ``//`` of an address and turns its
slashes round on Windows, so an address travels hex-encoded under its own
action and is decoded here; a file path travels as itself.

**Queueing (player.md 10.4).** ``--queue`` and ``--play-next`` put the files,
folders or addresses that follow into Up Next instead of opening them -- the
command Explorer's "Queue in QUILL Player" runs, Winamp's Enqueue. Sent to a
running Player, they travel under their own actions (``queue``, ``play-next``,
and the same with ``-address`` for a web address) and are queued without the
window coming to the front; the Player says what it queued, once.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from quill.apps.player_open import PlayerOpenMixin
from quill.core.media.playable_formats import PLAYLISTS
from quill.core.media.player_sources import valid_web_source

__all__ = [
    "HANDOVER_ACTION",
    "QUEUE_MODES",
    "PlayerAddressMixin",
    "address_problem",
    "decode_handover",
    "encode_handover",
    "hand_over",
    "is_web_address",
    "launch_arguments",
    "launch_mode",
    "title_for_address",
]

_TITLE = "QUILL Player"

#: The IPC action a second launch uses for a web address.
HANDOVER_ACTION = "play-address"

#: What a launch can ask for besides opening: queue at the end, or play next.
QUEUE_MODES = ("queue", "play-next")

#: How often the running Player looks for a second launch's hand-over.
_HANDOVER_POLL_MS = 600


def launch_arguments(argv: Iterable[str]) -> list[str]:
    """The things to open, as typed: every argument that is not a ``-`` switch.

    Kept as strings, because ``Path`` would mangle a web address.
    """
    return [arg for arg in argv if arg and not arg.startswith("-")]


def launch_mode(argv: Iterable[str]) -> str:
    """``"queue"`` for ``--queue``, ``"play-next"`` for ``--play-next``, else ``"open"``."""
    switches = {arg.lower() for arg in argv if arg.startswith("--")}
    for mode in QUEUE_MODES:
        if f"--{mode}" in switches:
            return mode
    return "open"


def is_web_address(text: str) -> bool:
    """True for anything shaped ``scheme://...``; a drive letter is not a scheme."""
    if "://" not in text:
        return False
    scheme = text.partition("://")[0]
    return len(scheme) > 1 and scheme.isascii()


def address_problem(url: str) -> str | None:
    """Why this address will not be played, or None when it will."""
    if valid_web_source(url.strip()):
        return None
    try:
        parts = urlsplit(url.strip())
    except ValueError:
        return "That web address is not valid. Check the site name and port."
    scheme = parts.scheme.lower()
    if scheme == "https" and parts.hostname:
        return "Use a valid https address without a user name or password."
    if scheme == "https":
        return f"That web address has no site name in it, so there is nothing to play.\n\n{url}"
    if scheme == "http":
        return (
            "QUILL Player plays web addresses that start with https only. "
            "This one starts with http, which is not private. Ask for its https "
            f"address, or download the file and open it.\n\n{url}"
        )
    return (
        f"QUILL Player cannot play {scheme} addresses. It plays files on this "
        f"computer and web addresses that start with https.\n\n{url}"
    )


def title_for_address(url: str) -> str:
    """The name to show for an address: its file name, or else its site."""
    parts = urlsplit(url)
    name = unquote(parts.path.rstrip("/").rsplit("/", 1)[-1])
    return name or parts.hostname or url


def encode_handover(url: str) -> Path:
    """An address as a ``Path`` that survives the IPC queue unchanged."""
    return Path(url.encode("utf-8").hex())


def decode_handover(path: Path | str) -> str | None:
    """The address :func:`encode_handover` wrote, or None for anything else."""
    try:
        return bytes.fromhex(Path(path).name).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return None


def hand_over(
    arguments: list[str], enqueue: Callable[..., None], *, slot: str, mode: str = "open"
) -> None:
    """What a second launch sends the running Player: its things to open or to
    queue, or a nudge.

    With nothing to open it asks only to be shown, as before.
    """
    if not arguments:
        enqueue(None, slot=slot)
        return
    for argument in arguments:
        if mode in QUEUE_MODES:
            if is_web_address(argument):
                enqueue(encode_handover(argument), action=f"{mode}-address", slot=slot)
            else:
                enqueue(Path(argument), action=mode, slot=slot)
        elif is_web_address(argument):
            enqueue(encode_handover(argument), action=HANDOVER_ACTION, slot=slot)
        else:
            enqueue(Path(argument), slot=slot)


class PlayerAddressMixin(PlayerOpenMixin):
    """Opening an address, and taking a second launch's hand-over, for the Player."""

    frame: Any
    _player: Any
    _book_path: Path | None
    _book_key: str
    _chapters: list
    _chapter_nodes: list

    def _open_launch_arguments(self, arguments: Iterable[str], *, mode: str = "open") -> bool:
        """Open the first thing in *arguments* that can be opened; True when one was.

        A web address plays at once; a file that exists loads the way File >
        Open loads it. A file that is not there is passed over, as it always was.
        With ``--queue`` or ``--play-next`` (*mode*) they are queued instead.
        """
        if mode in QUEUE_MODES:
            wanted = list(arguments)
            if wanted:
                self._take_queue_handover(wanted, play_next=mode == "play-next")
            return bool(wanted)
        for argument in arguments:
            if is_web_address(argument):
                return self._open_address(argument)
            path = Path(argument)
            if path.is_file():
                return self._open_launch_file(path)
        return False

    def _open_launch_file(self, path: Path) -> bool:
        """A file: a DAISY book by its ``.ncx`` or as a DAISY zip (QUILL's Send to
        Media Player, PRD 8.3), otherwise as File > Open loads it."""
        from quill.apps.player_handoff import offer_file

        suffix = path.suffix.lower()
        if suffix == ".opml":
            return bool(offer_file(self, path))
        if suffix in PLAYLISTS:
            return self._open_playlist_path(path)
        if suffix in {".mid", ".midi"}:
            self._announce("MIDI needs a sound font. QUILL Player cannot play this file.")
            return False
        if suffix == ".ncx":
            self._load_daisy(path)
            return True
        if suffix == ".zip":
            from quill.apps.player_scribe import is_daisy2_zip, open_daisy_zip

            entry = open_daisy_zip(path)
            if entry is None or entry.suffix.lower() != ".ncx":
                problem = (
                    f"{path.name} is a DAISY 2 book; QUILL Player opens DAISY 3 books."
                    if is_daisy2_zip(path)
                    else f"{path.name} is not a DAISY book."
                )
                self._show_message_box(problem, _TITLE)
                return False
            self._load_daisy(entry)
            return True
        self._load_book(path)
        return True

    def _open_address(self, url: str, *, source: Any = None) -> bool:
        """Stream *url* from the start: loaded, then playing, with nothing saved."""
        url = url.strip()
        problem = address_problem(url)
        if problem is not None:
            self._show_message_box(problem, _TITLE)
            return False
        from quill.apps.player_handoff import offer_link

        if getattr(self, "_safe_mode", False):
            self._announce("Web playback is off in Safe Mode.")
            return False
        answer = offer_link(self, url)
        if answer is not None:
            return answer
        title = source.title if source else title_for_address(url)
        chapters = []
        if source and source.chapters:
            from quill.core.speech.chapters import Chapter

            points = source.chapters
            for i, (ms, name) in enumerate(points):
                end = points[i + 1][0] if i + 1 < len(points) else ms + 1
                chapters.append(Chapter(i + 1, name, ms, end))
        self._save_resume()
        self._prepare_item(url, title)
        if not self._player.load(url, chapters, resume_ms=0, autoplay=True):
            self._show_message_box(f"Could not play {title}.\n\n{url}", _TITLE)
            return False
        from quill.ui.media.now_playing_apps import refresh_player_card

        self._up_next_playing = None
        self._book_path = None  # nothing on disk, so no resume position is kept
        self._book_key = url  # bookmarks still work while it plays
        self._chapters = chapters
        self._chapter_nodes = [(c.title, ("seek", c.start_ms), 1) for c in chapters]
        self._replace_playlist([(title, ("load", url))], whole_book=False)
        self._library_heard(title, ("load", url))
        self._now_playing.SetValue(title)
        refresh_player_card(self, title=title)
        self._refresh_chapters()
        self._refresh_bookmarks()
        self._set_status(f"Playing {title}")
        return True

    # -- the second launch's hand-over -----------------------------------------

    def _start_handover_poll(self) -> None:
        """Look for a second launch's hand-over; stopped on close (player_close)."""
        import wx

        self._handover_timer = wx.Timer(self.frame)
        self.frame.Bind(wx.EVT_TIMER, self._on_handover_timer, self._handover_timer)
        self._handover_timer.Start(_HANDOVER_POLL_MS)

    def _on_handover_timer(self, _event: object = None) -> None:
        from quill.core.ipc import drain_open_requests

        self._take_handover(drain_open_requests(slot="player"))

    def _take_handover(self, requests: list) -> None:
        """Open what a second launch sent and bring the window forward; queue
        what it asked to queue, leaving the window where it is (player.md 10.4)."""
        if not requests:
            return
        arguments: list[str] = []
        queued: dict[str, list[str]] = {mode: [] for mode in QUEUE_MODES}
        shown = False
        for request in requests:
            if request is None:
                shown = True
                continue
            action = str(getattr(request, "action", "") or "")
            mode = action.removesuffix("-address")
            if mode in QUEUE_MODES:
                address = decode_handover(request.path) if action != mode else None
                queued[mode].append(address or str(request.path))
            elif action == HANDOVER_ACTION:
                url = decode_handover(request.path)
                if url:
                    arguments.append(url)
            else:
                arguments.append(str(request.path))
        for mode, paths in queued.items():
            if paths:
                self._take_queue_handover(paths, play_next=mode == "play-next")
        if arguments or shown:
            self._restore_from_tray()
        if arguments:
            self._open_launch_arguments(arguments)
