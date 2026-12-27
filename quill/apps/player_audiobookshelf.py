"""Quill Player's adapter for Audiobookshelf: wiring only, no second implementation.

File > Audiobookshelf Library... (Alt+Shift+K, the key Quill Radio gives its
Audiobookshelf Servers row: one key reaches Audiobookshelf in both, rule 2)
opens the shared Library window (``quill/ui/audiobookshelf_browse.py``) over
the shared rows; the client, the playback arithmetic and the progress
reports are ``quill/core/audiobookshelf``'s, as they are for Quill Radio. One
server list and one sign-in serve both apps.

What this module plugs in, and nothing more:

* **Opening a book.** The session opens on the task manager; a one-file book
  loads with its chapters as seek points (so Previous and Next Chapter, the
  Chapters tab, speed, the sleep timer and bookmarks all work as for a local
  book); a several-file book becomes a Playlist of its parts.
* **The token stays out of everything kept.** The Playlist, Play History and
  bookmarks hold the token-free address; :meth:`_abs_payload` adds the token
  at the moment of loading, the only place it is ever written.
* **Your place.** Player's own resume timer and every track change call
  ``_save_resume``; for an Audiobookshelf book that sends the place to the
  server instead of the local store (bookmarks stay local, as they always
  are). At the end of the book it is marked finished there.

Podcasts are left out: Quill Player is the family's book player, and an
Audiobookshelf podcast library is Quill Radio's to play.
"""

from __future__ import annotations

from typing import Any

from quill.core.audiobookshelf import playback as abs_playback
from quill.core.audiobookshelf.progress import Outcome

__all__ = ["CLIENT_NAME", "MENU_LABEL", "PlayerAudiobookshelfMixin"]

CLIENT_NAME = "Quill Player"
#: Alt+Shift+K: Quill Radio's Audiobookshelf key too (rule 2: one key, one place).
#: A, free on the File menu: every row there has an access letter.
MENU_LABEL = "&Audiobookshelf Library...\tAlt+Shift+K"


class PlayerAudiobookshelfMixin:
    """Mixed into ``QuillMediaPlayerFrame`` ahead of the resume mixin it extends."""

    _abs_play: abs_playback.Playback | None = None
    _abs_start_ms: dict[str, int] = {}
    _abs_finished_said = False
    _abs_loading = False

    # -- the menu row ----------------------------------------------------------

    def _add_audiobookshelf_item(self, file_menu: Any) -> Any:
        import wx

        item_id = wx.NewIdRef()
        file_menu.Append(item_id, MENU_LABEL)
        self.frame.Bind(wx.EVT_MENU, self._on_audiobookshelf, id=item_id)  # type: ignore[attr-defined]
        return item_id

    def _abs_host(self) -> Any:
        from quill.core.paths import app_data_dir
        from quill.ui.audiobookshelf_connect import AbsUiHost

        manager = self._task_manager  # type: ignore[attr-defined]

        def submit(name: str, work: Any, ok: Any, fail: Any) -> None:
            manager.submit(
                name,
                lambda **_kw: work(),
                on_success=lambda _op, result: ok(result),
                on_failure=lambda _op, error: fail(error),
            )

        return AbsUiHost(
            parent=self.frame,  # type: ignore[attr-defined]
            submit=submit,
            announce=self._announce,  # type: ignore[attr-defined]
            data_dir=app_data_dir(),
            safe_mode=bool(getattr(self, "_safe_mode", False)),
            client_name=CLIENT_NAME,
        )

    def _on_audiobookshelf(self, _event: Any = None) -> None:
        from quill.core.audiobookshelf import browse as abs_browse
        from quill.ui.audiobookshelf_browse import choose_book

        if getattr(self, "_safe_mode", False):
            self._announce("Audiobookshelf is turned off in Safe Mode.")  # type: ignore[attr-defined]
            return
        host = self._abs_host()
        chosen = choose_book(host, books_only=True)
        kind, args = abs_browse.split_id(chosen)
        if kind == "absplay" and len(args) >= 4:
            self._abs_open(host, args)

    def _abs_open(self, host: Any, args: list[str]) -> None:
        server_id, item_id, episode_id, where = args[:4]
        start = None if where == "resume" else float(where or 0)

        def work() -> abs_playback.Playback:
            return abs_playback.open_playback(
                host.data_dir, server_id, item_id, episode_id, start=start, safe_mode=host.safe_mode
            )

        def ok(play: Any) -> None:
            if isinstance(play, abs_playback.Playback):
                self._abs_begin(play, resumed=start is None)

        def fail(error: Any) -> None:
            from quill.core.audiobookshelf.errors import AbsUnauthorizedError
            from quill.core.audiobookshelf.servers import ServerStore
            from quill.core.audiobookshelf.wording import connect_failure

            server = ServerStore(host.data_dir).get(server_id)
            if server is None:
                host.announce("That server is no longer connected.")
            elif isinstance(error, AbsUnauthorizedError):
                ServerStore(host.data_dir).mark_sign_in_needed(server_id)
                host.announce(
                    f"{server.name}'s sign-in has expired. Open Audiobookshelf Library and "
                    f"choose Sign In to {server.name} Again."
                )
            else:
                host.announce(connect_failure(error, server.address, used_token=True).spoken)

        from quill.ui.audiobookshelf_connect import say_later

        say_later(host, "Opening...")  # after the screen reader reads the Player window
        host.submit("abs-play", work, ok, fail)

    # -- playing ---------------------------------------------------------------

    def _abs_begin(self, play: abs_playback.Playback, *, resumed: bool) -> None:
        """Load an opened session the way a local book loads (UI thread)."""
        from quill.core.audiobookshelf.wording import starting
        from quill.core.speech.chapters import Chapter

        self._save_resume()  # whatever was playing keeps its own place
        self._abs_finished_said = False
        self._abs_play = play
        self._book_path = None  # type: ignore[attr-defined]
        self._book_key = f"audiobookshelf:{play.server.id}:{play.session.item_id}"  # type: ignore[attr-defined]
        tracks = play.session.tracks
        identities = [play.identity_url(track) for track in tracks]
        self._abs_start_ms = {
            identities[play.track_index]: int(play.local_seconds(play.start_position) * 1000)
        }
        if play.is_multi_track:
            self._chapters = []  # type: ignore[attr-defined]
            self._chapter_nodes = [  # type: ignore[attr-defined]
                (f"Part {n + 1}", ("load", url), 1) for n, url in enumerate(identities)
            ]
            self._set_playlist_from_nodes()  # type: ignore[attr-defined]
            self._playlist_index = play.track_index  # type: ignore[attr-defined]
            title, payload = self._playlist[play.track_index]  # type: ignore[attr-defined]
            self._abs_loading = True
            try:
                loaded = self._play_payload(payload, play.title, autoplay=True)  # type: ignore[attr-defined]
            finally:
                self._abs_loading = False
        else:
            marks = play.chapter_marks()
            end = int(play.track.duration * 1000)
            chapters = [
                Chapter(
                    index=n,
                    title=mark.title,
                    start_ms=mark.start_ms,
                    end_ms=(
                        marks[n + 1].start_ms
                        if n + 1 < len(marks)
                        else max(end, mark.start_ms + 1_000)
                    ),
                )
                for n, mark in enumerate(marks)
            ]
            start_ms = self._abs_start_ms.pop(identities[0], 0)
            loaded = bool(
                self._player.load(play.engine_url(), chapters, resume_ms=start_ms, autoplay=True)  # type: ignore[attr-defined]
            )
            self._chapters = chapters  # type: ignore[attr-defined]
            self._chapter_nodes = [(c.title, ("seek", int(c.start_ms)), 1) for c in chapters]  # type: ignore[attr-defined]
            self._replace_playlist(
                [(play.title, ("load", identities[0]))], whole_book=False, current=0
            )  # type: ignore[attr-defined]
            self._remember_played(play.title, identities[0])  # type: ignore[attr-defined]
            self._sync_chapter_buttons()  # type: ignore[attr-defined]
        abs_playback.register(play)
        self._now_playing.SetValue(play.title)  # type: ignore[attr-defined]
        self._refresh_chapters()  # type: ignore[attr-defined]
        self._refresh_bookmarks()  # type: ignore[attr-defined]
        if not loaded:
            if not play.is_multi_track:  # a Playlist load has said its own failure
                self._announce(f"Could not play {play.title}.")  # type: ignore[attr-defined]
        else:
            position_ms = int(play.start_position * 1000)
            self._announce(starting(play.title, position_ms, resumed=resumed))  # type: ignore[attr-defined]

    def _abs_payload(self, payload: tuple) -> tuple[tuple, str]:
        """``_play_payload``'s one Audiobookshelf step: (what to load, what to keep).

        For a part of an Audiobookshelf book, the load gets the token-bearing
        address (and the place to start, the first time) while history keeps
        the token-free one. Anything else comes back unchanged, with "".
        """
        play = self._abs_play
        if play is None:
            return payload, ""
        identity = str(payload[1]) if payload and payload[0] == "load" else ""
        for index, track in enumerate(play.session.tracks):
            if play.identity_url(track) == identity:
                play.track_index = index
                abs_playback.register(play)
                start = self._abs_start_ms.pop(identity, 0)
                engine = play.engine_url(track)
                return (("track", (engine, start)) if start else ("load", engine)), identity
        # Something else is starting: the book's place was just sent (_play_payload
        # saves before it loads), so it stops being the book this player reports.
        abs_playback.forget(play.identity_url())
        self._abs_play = None
        return payload, ""

    # -- your place ------------------------------------------------------------

    def _save_resume(self) -> None:
        play = self._abs_play
        if play is None or self._book_path is not None:  # type: ignore[attr-defined]
            super()._save_resume()  # type: ignore[misc]
            return
        if self._abs_loading:  # the engine still holds what was playing before
            return
        try:
            position = int(self._player.playhead_ms())  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 - no position, nothing to send
            return
        finished = play.is_at_end(position) and not play.is_multi_track_midway()
        if finished and self._abs_finished_said:
            return
        self._abs_report(play, position, finished=finished)

    def _abs_report(self, play: abs_playback.Playback, local_ms: int, *, finished: bool) -> None:
        sequence = play.reporter.next_sequence()
        if finished:
            self._abs_finished_said = True
        name = play.server.name

        def done(_op: str, outcome: Any) -> None:
            if not finished:
                return
            if outcome is Outcome.SENT:
                self._announce(f"Finished {play.title}. Marked finished on {name}.")  # type: ignore[attr-defined]
            else:
                self._announce(f"Finished {play.title}. {name} will be told when it answers.")  # type: ignore[attr-defined]

        self._task_manager.submit(  # type: ignore[attr-defined]
            "abs-progress",
            lambda **_kw: play.report(local_ms, sequence=sequence, closing=finished),
            on_success=done,
            on_failure=None,
        )
