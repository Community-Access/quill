"""Describe this track once, when the listener asks."""

from __future__ import annotations


def facts(api, event: dict) -> None:
    parts = [str(event.get("title") or "Current track")[:90]]
    for key, label in [
        ("artist", "Artist"),
        ("album", "Album"),
        ("date", "Year"),
        ("genre", "Genre"),
        ("tracknumber", "Track"),
    ]:
        if value := event.get(key):
            parts.append(f"{label} {str(value)[:45]}")
    if rate := event.get("kbps"):
        parts.append(f"{rate} kilobits per second")
    if gain := event.get("track_gain_db"):
        parts.append(f"ReplayGain {gain} decibels")
    if len(parts) == 1:
        parts.append("No other track details available")
    api.set_storage("__quill_player_result__", ". ".join(parts) + ".")


def register(api) -> None:
    api.register_command("facts", facts)
