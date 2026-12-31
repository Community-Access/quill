"""**Post What's Playing to Mastodon**: one command in Player, Cast and Radio.

Alt+Shift+X in all three. Each app says what is playing in its own words
(``quill/core/listening_post.py``) and hands the text to the compose box QUILL's
own Post to Mastodon opens, with the accounts QUILL already keeps. **Nothing is
posted until the listener presses Post there.** Off in Safe Mode.

:class:`ListeningPoster` is the adapter the shared Mastodon commands ask for,
as ``quill/apps/lite_mastodon.py`` is for QUILL Lite. It adds only the spelling
review, because a player has no document to borrow a dictionary from.
"""

from __future__ import annotations

from typing import Any

from quill.ui.mastodon_commands import MastodonCommandsMixin

__all__ = [
    "ListeningPoster",
    "NOTHING_PLAYING",
    "post_playing_episode",
    "post_playing_file",
    "post_playing_station",
]

NOTHING_PLAYING = "Nothing is playing, so there is nothing to post."


class ListeningPoster(MastodonCommandsMixin):
    """The shared Mastodon commands, hosted by a listening app's frame."""

    def __init__(self, host: Any) -> None:
        import wx

        self._host = host
        self._wx = wx
        self.frame = host.frame
        self._safe_mode = bool(getattr(host, "_safe_mode", False))
        self._task_manager = getattr(host, "_task_manager", None)

    def _announce_result(self, message: str) -> None:
        self._host._announce(message)

    def _show_modal_dialog(self, dialog: Any, label: str) -> int:
        return int(self._host._show_modal_dialog(dialog, label))

    def _spell_review_textctrl(self, text_ctrl: Any) -> None:
        """F7 in the compose box, against the family's own dictionaries."""
        from quill.core.spell_dictionaries import load_combined_dictionary
        from quill.ui.spell_review import review_textctrl

        review_textctrl(
            self._wx,
            self.frame,
            text_ctrl,
            dictionary=load_combined_dictionary(None, None),
            announce_fn=self._announce_result,
            settings=None,
            show_modal=self._show_modal_dialog,
        )


def _post(host: Any, text: str) -> None:
    if not text:
        host._announce(NOTHING_PLAYING)
        return
    ListeningPoster(host).compose_mastodon_post(text)


def post_playing_file(host: Any) -> None:
    """QUILL Player: the song, book or stream that is open."""
    from quill.apps.player_first_task import NOW_PLAYING_EMPTY
    from quill.apps.player_lyrics import current_audio_path
    from quill.core.listening_post import file_post, station_post

    shown = str(host._now_playing.GetValue() or "").strip()
    if not shown or shown == NOW_PLAYING_EMPTY:
        _post(host, "")
        return
    path = current_audio_path(host)
    if path is not None:
        from quill.core.podcasts.local_tags import read_tags

        tags = read_tags(path)
        if tags.title:
            _post(host, file_post(tags.title, tags.artist, tags.album))
            return
    station, song = _stream_names(host)
    if song:
        from quill.core.radio.now_playing import parse_now_playing

        playing = parse_now_playing(song)
        _post(host, station_post(station or shown, playing.title, playing.artist))
        return
    _post(host, file_post(station or shown))


def _stream_names(host: Any) -> tuple[str, str]:
    """The station and song a web stream has already named: read, never fetched."""
    engine = getattr(getattr(host, "_player", None), "_engine", None)
    ask = getattr(getattr(engine, "_mpv", None), "get_str", None)
    if not callable(ask):
        return "", ""
    return (
        str(ask("metadata/by-key/icy-name") or "").strip(),
        str(ask("metadata/by-key/icy-title") or "").strip(),
    )


def post_playing_episode(host: Any) -> None:
    """QUILL Cast: the episode in the player, and the place you are at."""
    from quill.core.listening_post import episode_post

    controller = getattr(host, "_podcast_controller", None)
    state = getattr(controller, "state", None)
    show_id = getattr(state, "show_id", None)
    guid = getattr(state, "episode_guid", None)
    show = host._podcast_library.find_show(show_id) if show_id and guid else None
    episode = show.find_episode(guid) if show is not None else None
    if show is None or episode is None or controller is None:
        _post(host, "")
        return
    # The publisher's own names, not a listener's private renames. A feed that
    # needs a sign-in is not one to point strangers at.
    _post(
        host,
        episode_post(
            episode.feed_title or episode.title,
            show.feed_title or show.title,
            int(controller.position_ms()),
            "" if show.feed_username else show.homepage,
        ),
    )


def post_playing_station(host: Any) -> None:
    """Quill Radio: the station, and the song when the station names it."""
    from quill.core.listening_post import station_post
    from quill.core.radio.now_playing import parse_now_playing

    state = getattr(getattr(host, "_radio_controller", None), "state", None)
    station = getattr(state, "station", None)
    if station is None:
        _post(host, "")
        return
    playing = parse_now_playing(str(getattr(host, "_radio_track_title", "") or ""))
    # A recording's "homepage" is the feed it came from, not a page to visit.
    page = "" if station.is_recording else station.homepage
    _post(host, station_post(station.name, playing.title, playing.artist, page))
