"""The Audiobookshelf branch, as app-neutral rows -- one builder for every app.

Quill Radio draws these in its Browse Stations tree and Quill Player in its
library; both get the same rows, labels and ids from here, so the two can
never describe a book differently. A row is a **folder** (opens), a **play**
row (starts listening), an **action** (does something: connect, search, try
again), or a **note** (says something and does nothing).

The shape::

    abs                                   servers, or one server's libraries
    absserver:<server>                    a server's libraries
    abslib:<server> <library>             Continue Listening, Titles, Authors,
                                          Recently Added, Search This Library...
    abslist:<server> <library> <sort> <page>    50 books (or shows) a page
    absprog:<server> <library>            Continue Listening
    abssearchresults:<server> <library> <query>
    absbook:<server> <item>               Resume row, then the chapters
    absshow:<server> <item>               a podcast's episodes
    absplay:<server> <item> <episode> <start>   play row (start: seconds or "resume")

Actions: ``absconnect``, ``absservers``, ``abssearch:<server> <library>``,
``absretry:<server>``, ``abssignin:<server>``, ``abssend:<server>``.

A server that cannot be reached is not an empty branch: it is one row that
says so and offers to try again, and a refused sign-in is a row that offers to
sign in again. Every network call is the listener opening a row; nothing here
runs on the UI thread (the apps fetch children on their task managers).

wx-free, strict-typed.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from quill.core.audiobookshelf import wording
from quill.core.audiobookshelf.client import Credentials, ServerClient
from quill.core.audiobookshelf.errors import (
    AbsCertificateChangedError,
    AbsCertificateUntrustedError,
    AbsError,
    AbsForbiddenError,
    AbsSafeModeError,
    AbsUnauthorizedError,
)
from quill.core.audiobookshelf.models import LibraryItem
from quill.core.audiobookshelf.progress import PendingStore
from quill.core.audiobookshelf.servers import (
    SavedServer,
    ServerStore,
    load_credentials,
    save_credentials,
)

__all__ = [
    "ACTION_CONNECT",
    "ACTION_SERVERS",
    "FOLDER",
    "NOTE",
    "PAGE_SIZE",
    "PLAY",
    "ACTION",
    "AbsNode",
    "ROOT_ID",
    "children",
    "client_for",
    "is_abs_id",
    "make_id",
    "split_id",
]

ROOT_ID = "abs"
ACTION_CONNECT = "absconnect"
ACTION_SERVERS = "absservers"
FOLDER = "folder"
PLAY = "play"
ACTION = "action"
NOTE = "note"
#: Rows per page of a library.
PAGE_SIZE = 50
_SEP = "\t"

#: The three sorts a library offers, by the id the server takes.
SORT_TITLE = "media.metadata.title"
SORT_AUTHOR = "media.metadata.authorName"
SORT_ADDED = "addedAt"


@dataclass(frozen=True, slots=True)
class AbsNode:
    node_id: str
    label: str
    kind: str = FOLDER
    note: str = ""


def _encode(arg: str) -> str:
    return arg.replace("%", "%25").replace(_SEP, "%09")


def _decode(arg: str) -> str:
    return arg.replace("%09", _SEP).replace("%25", "%")


def make_id(kind: str, *args: str) -> str:
    """The same id grammar Radio's browse tree uses (``kind:arg<TAB>arg``)."""
    return f"{kind}:{_SEP.join(_encode(a) for a in args)}" if args else kind


def split_id(node_id: str) -> tuple[str, list[str]]:
    kind, _, rest = node_id.partition(":")
    return kind, ([_decode(p) for p in rest.split(_SEP)] if rest else [])


def is_abs_id(node_id: str) -> bool:
    return split_id(node_id)[0].startswith("abs")


def client_for(
    server: SavedServer, data_dir: Path, *, safe_mode: bool = False
) -> ServerClient | None:
    """A client with the stored sign-in, or ``None`` when there is none.

    A refreshed token is stored again as soon as the server issues it.
    """
    creds = load_credentials(server.id)
    if creds is None:
        return None

    def _keep(fresh: Credentials) -> None:
        save_credentials(server.id, fresh)

    return ServerClient(
        server.address,
        credentials=creds,
        pinned_pem=server.pinned_pem,
        safe_mode=safe_mode,
        on_credentials=_keep,
    )


def _plural(count: int, noun: str) -> str:
    return f"{count} {noun}{'' if count == 1 else 's'}"


def _server_problem(server: SavedServer, error: AbsError, store: ServerStore) -> list[AbsNode]:
    """One row that says what is wrong and offers the fix."""
    sign_in = make_id("abssignin", server.id)
    if isinstance(error, (AbsUnauthorizedError, AbsForbiddenError)):
        store.mark_sign_in_needed(server.id)
        return [AbsNode(sign_in, f"Sign In to {server.name} Again...", ACTION)]
    if isinstance(error, (AbsCertificateChangedError, AbsCertificateUntrustedError)):
        why = (
            f"{server.name}'s certificate has changed since you trusted it"
            if isinstance(error, AbsCertificateChangedError)
            else f"Windows does not recognize {server.name}'s certificate"
        )
        return [AbsNode(sign_in, f"Sign In to {server.name} Again...", ACTION, note=why)]
    if isinstance(error, AbsSafeModeError):
        return [AbsNode("absnote", "Audiobookshelf is turned off in Safe Mode.", NOTE)]
    return [
        AbsNode(
            make_id("absretry", server.id), f"{server.name} is not answering. Try Again...", ACTION
        )
    ]


def _root(data_dir: Path, safe_mode: bool, books_only: bool = False) -> list[AbsNode]:
    store = ServerStore(data_dir)
    servers = store.load()
    if not servers:
        return [AbsNode(ACTION_CONNECT, "Connect an Audiobookshelf Server...", ACTION)]
    rows: list[AbsNode] = []
    if len(servers) == 1:
        rows = _libraries(servers[0], data_dir, safe_mode, books_only)
    else:
        for server in servers:
            label = server.name
            if server.sign_in_needed:
                label += ", sign-in needed"
            rows.append(AbsNode(make_id("absserver", server.id), label))
    waiting = PendingStore(data_dir).count()
    if waiting:
        rows.append(
            AbsNode(
                make_id("abssend", ""),
                f"Send Waiting Progress Now, {_plural(waiting, 'book')}",
                ACTION,
            )
        )
    rows.append(AbsNode(ACTION_SERVERS, "Audiobookshelf Servers...", ACTION))
    return rows


def _libraries(
    server: SavedServer, data_dir: Path, safe_mode: bool, books_only: bool = False
) -> list[AbsNode]:
    store = ServerStore(data_dir)
    if server.sign_in_needed:
        return [
            AbsNode(make_id("abssignin", server.id), f"Sign In to {server.name} Again...", ACTION)
        ]
    client = client_for(server, data_dir, safe_mode=safe_mode)
    if client is None:
        return [AbsNode(make_id("abssignin", server.id), f"Sign In to {server.name}...", ACTION)]
    try:
        libraries = client.libraries()
    except AbsError as error:
        return _server_problem(server, error, store)
    if books_only:  # an app that plays books, not shows (Quill Player)
        libraries = [lib for lib in libraries if not lib.is_podcast]
    if not libraries:
        what = "audiobook libraries" if books_only else "libraries"
        return [AbsNode("absnote", f"{server.name} has no {what} yet.", NOTE)]
    return [
        AbsNode(
            make_id("abslib", server.id, lib.id, lib.media_type),
            lib.name,
            note="podcasts" if lib.is_podcast else "",
        )
        for lib in libraries
    ]


def _library(server: SavedServer, args: list[str], client: ServerClient) -> list[AbsNode]:
    library_id = args[1] if len(args) > 1 else ""
    podcast = len(args) > 2 and args[2] == "podcast"
    total = client.items(library_id, limit=1).total
    noun = "show" if podcast else "book"
    rows = [
        AbsNode(make_id("absprog", server.id, library_id), "Continue Listening"),
        AbsNode(
            make_id("abslist", server.id, library_id, SORT_TITLE, "0"),
            "Shows" if podcast else "Titles",
            note=_plural(total, noun),
        ),
    ]
    if not podcast:
        rows.append(AbsNode(make_id("abslist", server.id, library_id, SORT_AUTHOR, "0"), "Authors"))
    rows.append(
        AbsNode(make_id("abslist", server.id, library_id, SORT_ADDED, "0"), "Recently Added")
    )
    rows.append(
        AbsNode(make_id("abssearch", server.id, library_id), "Search This Library...", ACTION)
    )
    return rows


def _item_row(server: SavedServer, item: LibraryItem) -> AbsNode:
    if item.is_podcast:
        return AbsNode(make_id("absshow", server.id, item.id), wording.show_label(item))
    return AbsNode(make_id("absbook", server.id, item.id), wording.book_label(item))


def _list(server: SavedServer, args: list[str], client: ServerClient) -> list[AbsNode]:
    library_id, sort = args[1], args[2] if len(args) > 2 else SORT_TITLE
    page = int(args[3]) if len(args) > 3 and args[3].isdigit() else 0
    listing = client.items(
        library_id, sort=sort, descending=sort == SORT_ADDED, page=page, limit=PAGE_SIZE
    )
    rows = [_item_row(server, item) for item in listing.items]
    if listing.has_more:
        first = (page + 1) * PAGE_SIZE + 1
        last = min(listing.total, (page + 2) * PAGE_SIZE)
        noun = "shows" if listing.items and listing.items[0].is_podcast else "books"
        rows.append(
            AbsNode(
                make_id("abslist", server.id, library_id, sort, str(page + 1)),
                f"More {noun}, {first} to {last} of {listing.total}",
            )
        )
    if not rows:
        rows.append(AbsNode("absnote", "This library is empty.", NOTE))
    return rows


def _in_progress(server: SavedServer, args: list[str], client: ServerClient) -> list[AbsNode]:
    rows = [_item_row(server, item) for item in client.in_progress(args[1])]
    return rows or [AbsNode("absnote", "Nothing in progress.", NOTE)]


def _search(server: SavedServer, args: list[str], client: ServerClient) -> list[AbsNode]:
    query = args[2] if len(args) > 2 else ""
    rows = [_item_row(server, item) for item in client.search(args[1], query)]
    return rows or [AbsNode("absnote", f"Nothing found for {query}.", NOTE)]


def _book(server: SavedServer, args: list[str], client: ServerClient) -> list[AbsNode]:
    item = client.item(args[1])
    if item is None:
        return [AbsNode("absnote", "That book is no longer on the server.", NOTE)]
    place = item.progress.current_time if item.progress and not item.progress.is_finished else 0.0
    rows = [
        AbsNode(
            make_id("absplay", server.id, item.id, "", "resume"),
            wording.resume_label(place, item.chapters),
            PLAY,
        )
    ]
    if place > 0:
        rows.append(
            AbsNode(
                make_id("absplay", server.id, item.id, "", "0"), "Play from the beginning", PLAY
            )
        )
    rows.extend(
        AbsNode(
            make_id("absplay", server.id, item.id, "", f"{chapter.start:.3f}"),
            wording.chapter_label(index, chapter),
            PLAY,
        )
        for index, chapter in enumerate(item.chapters)
    )
    return rows


def _show(server: SavedServer, args: list[str], client: ServerClient) -> list[AbsNode]:
    item = client.item(args[1])
    if item is None:
        return [AbsNode("absnote", "That podcast is no longer on the server.", NOTE)]
    rows = [
        AbsNode(
            make_id("absplay", server.id, item.id, episode.id, "resume"),
            wording.episode_label(episode),
            PLAY,
        )
        for episode in item.episodes
    ]
    return rows or [AbsNode("absnote", "No episodes yet.", NOTE)]


_NEEDS_CLIENT: dict[str, Callable[[SavedServer, list[str], ServerClient], list[AbsNode]]] = {
    "abslib": _library,
    "abslist": _list,
    "absprog": _in_progress,
    "abssearchresults": _search,
    "absbook": _book,
    "absshow": _show,
}


def children(
    node_id: str, data_dir: Path, *, safe_mode: bool = False, books_only: bool = False
) -> list[AbsNode]:
    """The rows under *node_id*. Never raises for a server problem.

    *books_only* leaves podcast libraries out, for an app that plays books only.
    """
    if safe_mode:
        return [AbsNode("absnote", "Audiobookshelf is turned off in Safe Mode.", NOTE)]
    kind, args = split_id(node_id)
    if kind == ROOT_ID:
        return _root(data_dir, safe_mode, books_only)
    store = ServerStore(data_dir)
    server = store.get(args[0]) if args else None
    if server is None:
        return [AbsNode("absnote", "That server is no longer connected.", NOTE)]
    if kind == "absserver":
        return _libraries(server, data_dir, safe_mode, books_only)
    handler = _NEEDS_CLIENT.get(kind)
    if handler is None:
        return []
    client = client_for(server, data_dir, safe_mode=safe_mode)
    if client is None:
        return [AbsNode(make_id("abssignin", server.id), f"Sign In to {server.name}...", ACTION)]
    try:
        return handler(server, args, client)
    except AbsError as error:
        return _server_problem(server, error, store)


def is_folder_id(node_id: str) -> bool:
    """Whether *node_id* is a folder this module can open (pure)."""
    return split_id(node_id)[0] in {ROOT_ID, "absserver", *_NEEDS_CLIENT}
