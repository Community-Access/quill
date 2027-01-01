"""The shape of Cast's context menus: the few everyday actions, then More Actions.

Same idea as :mod:`menu_layout`: the rows are made where they always were, and this
table says which come first, which go under More Actions, and the first interface
profile that lists each one. Keys are Quick Actions ids where a row has one, and its
words otherwise. Nothing is lost by not being here: an unlisted row goes at the end of
More Actions.

One row per line: ``key | level``, with ``s`` Simple (the default), ``t`` Standard and
``a`` Advanced. ``>`` is a submenu. ``MORE`` starts More Actions.

wx-free, strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from quill.core.podcasts.menu_layout import clean

__all__ = ["ALIASES", "MORE", "RowPlace", "layout", "row_key"]

MORE = "MORE"

_LAYOUTS: dict[str, str] = {
    "episode": """
Restore to the Play Queue
Forget This One
-
play
play_next
add_to_queue
download
toggle_played
show_notes
chapters
transcribe
Go to Podcast
MORE
Add Checked to Play Queue
Add Checked to Play Queue and Clear the Rest...
Uncheck All
-
episode_notes
About This Episode...
rename
hide
start_over
Arrange|t
Playback >
  Play/Pause
  Stop
  Previous Chapter
  Next Chapter
Queue and Downloads >
  Move to Top
  Move to Bottom
  Remove from Play Queue
  Arrange in the Play Queue Window...
  Pause Download
  Cancel Download
  Copy Details
  remove_download
  Refresh Episode Audio...|t
Add To >
  add_to_playlist|t
  add_to_lineup|t
  file_to_inbox|t
Transcript >
  transcribe_again
  Read Transcript...
  Save Transcript As...|t
  Open Transcript in Editor|t
  analyze_chapters|t
Files and Links >
  Copy Files|t
  Copy Files to a Drive or Folder...|t
  show_in_explorer|t
  copy_path|t
  save_audio_as|t
  copy_link|t
  share_moment|t
Select >
  Select All
  Invert Selection|t
  Mark Episodes...|t
Filter >
  filter_like_this|t
  toggle_filter_exempt|a
""",
    "episodes": """
bulk_queue
bulk_download
bulk_played
bulk_unplayed
bulk_playlist|t
bulk_inbox|t
bulk_copy|t
bulk_hide
bulk_remove
-
Select All
Invert Selection|t
Mark Episodes...|t
""",
    "show": """
Open Its Episodes
play_next_episode
refresh
mark_all_played
download_all
toggle_favorite|t
show_settings
unsubscribe
MORE
playback_speed
rename
Arrange|t
New Episodes >
  Refresh All Podcasts
  Pause Updates for This Podcast|t
  Change Schedule...|t
  toggle_auto_queue|t
  toggle_notify|t
  toggle_inbox
Episodes >
  play_in_order
  show_hidden|t
  episode_filters|t
  keep_episodes|t
  queue_expiry|t
  Remove All Downloads...
  remove_all_episodes|t
Folders and Lineups >
  move_to_folder|t
  Copy to Folder...|t
  New Folder...|t
  add_to_lineup|t
Files and Links >
  Copy Files|t
  Copy Files to a Drive or Folder...|t
  Show Download Folder in File Explorer|t
  copy_show_link|t
Feed >
  Find New Address...|t
  feed_credentials|a
""",
    "folder": """
Play All Unplayed
Add All to Queue
Add Podcast...
New Folder...|t
Rename Folder...
Delete Folder...
Export This Folder as OPML...|a
MORE
Arrange|t
""",
    "place": """
Copy All Files|t
Rename This Place...|t
Hide This Place|t
Places...|t
MORE
Arrange|t
Choose Columns...|a
""",
}

#: A submenu's Alt letter, kept clear of the rows beside it.
TITLES: dict[str, str] = {
    "Playback": "Play&back",
    "Queue and Downloads": "&Queue and Downloads",
    "Add To": "A&dd To",
    "Transcript": "&Transcript",
    "Files and Links": "&Files and Links",
    "Select": "Se&lect",
    "Filter": "Filte&r",
    "New Episodes": "&New Episodes",
    "Episodes": "&Episodes",
    "Folders and Lineups": "F&olders and Lineups",
    "Feed": "Fee&d",
}

#: Words a row can wear besides the ones in the table, which name the same row.
ALIASES: dict[str, str] = {
    "Resume Download": "Pause Download",
    "Resume Updates for This Podcast": "Pause Updates for This Podcast",
    "Transcribe Episode...": "transcribe",
    "Transcribe Again...": "transcribe",
    "Refresh All": "Refresh All Podcasts",
}


@dataclass(frozen=True, slots=True)
class RowPlace:
    """Where one key goes."""

    group: str = ""  # "" the menu itself, else a submenu of More Actions
    more: bool = False
    level: str = "s"


def row_key(label: str) -> str:
    """A row's key from its words, for rows that are not Quick Actions."""
    words = clean(label)
    return ALIASES.get(words, words)


@lru_cache(maxsize=8)
def layout(kind: str) -> tuple[tuple[str, RowPlace], ...]:
    """The table for *kind*, in order, as (key, place); ``-`` is a separator."""
    found: list[tuple[str, RowPlace]] = []
    more, group = False, ""
    for line in _LAYOUTS[kind].strip().splitlines():
        key, _, level = line.strip().partition("|")
        if key == MORE:
            more, group = True, ""
        elif key.endswith(" >"):
            group = key[:-2]
        else:
            if not line.startswith("  "):
                group = ""
            found.append((key, RowPlace(group, more, level or "s")))
    return tuple(found)
