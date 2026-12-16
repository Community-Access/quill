"""Request a reviewable post. The host keeps the accounts and all network access."""

from __future__ import annotations


def share(api, event: dict) -> None:
    title = str(event.get("title") or "")
    if not title:
        api.set_storage("__quill_player_result__", "")
        return
    if event.get("episode"):
        show = str(event.get("show") or "")
        label = f"{show}, {title}" if show else title
        label += f", at {event['where']}"
    else:
        artist = str(event.get("artist") or "")
        label = f"{artist} — {title}" if artist else title
        if station := event.get("station"):
            label = f"{station}: {label}" if label != station else label
    api.set_storage("__quill_player_result__", "Listening to " + label)


def register(api) -> None:
    api.register_command("share", share)
