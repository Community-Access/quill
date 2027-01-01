"""Mark All as Played on a whole place: the Inbox, or New Episodes.

The place's menu used to run the podcast command, which marks the podcast that is
playing. Here it marks what the place holds. It always asks, and No is the default:
"Don't ask me again" was an answer about one podcast, not about every podcast.
"""

from __future__ import annotations

from typing import Any

__all__ = ["mark_place_played"]

_NAMES = {"inbox": "the Inbox", "new_episodes": "New Episodes"}


def _pairs(host: Any, place_id: str) -> list[tuple[Any, Any]]:
    """The unplayed episodes in the place. The Inbox keeps its filter and folder."""
    if place_id == "inbox":
        from quill.ui.podcasts.clear_inbox import listed_pairs

        pairs = listed_pairs(host)
    else:
        from quill.core.podcasts.virtual_views import virtual_view_pairs

        pairs = virtual_view_pairs(host._podcast_library, place_id)
    return [(show, episode) for show, episode in pairs if not episode.played]


def _count(number: int) -> str:
    return f"{number} episode{'' if number == 1 else 's'}"


def mark_place_played(host: Any, place_id: str) -> None:
    """Ask once with the numbers, mark them played, and say the result."""
    import wx

    from quill.core.podcasts import retention
    from quill.core.podcasts.position_sync import mark_played
    from quill.ui.dialog_contract import show_message_box

    library = host._podcast_library
    name = _NAMES[place_id]
    pairs = _pairs(host, place_id)
    if not pairs:
        host._announce(f"Nothing in {name} is waiting to be marked as played.")
        return
    podcasts = len({show.id for show, _episode in pairs})
    message = (
        f"Mark {_count(len(pairs))} in {name} as played, from "
        f"{podcasts} podcast{'' if podcasts == 1 else 's'}?\n\n"
        "They stay in your library."
    )
    copies = sum(
        bool(episode.downloaded_path)
        and not show.is_local
        and retention.wants_delete_after_play(library.effective_settings(show))
        for show, episode in pairs
    )
    if copies:
        message += (
            f" Your settings tell Cast to delete {copies} downloaded "
            f"cop{'y' if copies == 1 else 'ies'} once the episodes are marked as played."
        )
    if place_id == "inbox":
        message += " To empty the Inbox and keep them unplayed, use Clear Inbox instead."
    answer = show_message_box(
        message,
        "Mark All as Played",
        wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        host.frame,
        announce=host._announce,
    )
    if answer != wx.YES or host._podcast_library is not library:
        return
    for show, episode in pairs:
        mark_played(episode)
        retention.on_episode_played(library, show, episode)
    host._save_podcast_library()
    host._refresh_place(keep=True)
    host._refresh_place_counts()
    host._announce(f"Marked {_count(len(pairs))} in {name} as played.")
