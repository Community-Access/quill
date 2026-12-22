"""Episode > Process with Auphonic in Quill Converter... (Alt+Shift+Q), issue #2189.

The selected episodes' downloaded files -- a downloaded episode, or a recording
kept as one -- handed to Quill Converter's queue through the shared
:func:`quill.core.auphonic_handoff.hand_to_converter`, the same code QUILL
Studio and Quill Radio run. Nothing is uploaded from here: Quill Converter's
own confirmation asks before every upload.

Several selected episodes go in the order the list shows them, which is the
order the Converter's queue keeps. An episode that is not downloaded stops the
hand-over with one sentence, because there is no file to send and a set with
one missing is not the set that was chosen.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core import auphonic_handoff as handoff

__all__ = ["MENU_LABEL", "NOT_DOWNLOADED", "NO_EPISODE", "selected_episodes", "send_selection"]

#: A is free on the Episode menu.
MENU_LABEL = "Process with &Auphonic in Quill Converter..."
NO_EPISODE = "Select a downloaded episode first."
NOT_DOWNLOADED = "{title} is not downloaded, so nothing was sent; download it first."


def selected_episodes(host: Any) -> list[Any]:
    """The selected episode rows of a list, else the one selected episode."""
    rows = getattr(host, "_selected_rows", None)
    in_list = bool(getattr(host, "_content_is_list", lambda: False)())
    selection = rows() if callable(rows) and in_list else []
    episodes = [episode for _index, _show, episode in selection]
    if not episodes:
        pair = host._selected_episode()
        episodes = [pair[1]] if pair is not None else []
    return episodes


def send_selection(host: Any) -> bool:
    """Hand the selection's downloaded files to Quill Converter; True when sent."""
    episodes = selected_episodes(host)
    if not episodes:
        host._announce(NO_EPISODE)
        return False
    files: list[Path] = []
    for episode in episodes:
        raw = str(getattr(episode, "downloaded_path", "") or "")
        if not raw:
            title = str(getattr(episode, "title", "") or "This episode")
            host._announce(NOT_DOWNLOADED.format(title=title))
            return False
        files.append(Path(raw))
    result = handoff.hand_to_converter(files, safe_mode=bool(getattr(host, "_safe_mode", False)))
    host._announce(result.message)
    return result.sent
