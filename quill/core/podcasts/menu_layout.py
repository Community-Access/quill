"""The shape of Cast's menu bar: which menu each row is on, its letter, its level.

The builders under ``quill/apps/podcasts_menu*.py`` still make every row, with its
command, key and state. This table says where each one goes, so moving a row is a
change to one line here and never to what the row does. ``podcasts_menu_layout``
applies it.

One row per line, indented under its submenu:

    label with its Alt letter | level | area | menu the builder put it on

* **level** -- the first interface profile that lists the row: ``s`` Simple,
  ``t`` Standard, ``a`` Advanced. Blank is Simple. :func:`shows` decides.
* **area** -- the feature the row belongs to, when it is one somebody can show on
  its own in Customize Interface Profiles.
* **menu** -- only when it is not the menu the row is on now.

``-`` is a separator. ``>`` after a label is a submenu made here; ``+`` is one the
builder made, moved whole, with any extra rows listed under it. ``*`` is the same for
one that is only worth a submenu once it holds more than the row that edits it. Rows
that are not in the table go to the end of their old menu, so a new row is never lost.

The letters are fixed, so a path such as Alt+G, D means the same in every profile.

wx-free, strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

__all__ = [
    "ADVANCED_ROWS",
    "MENUS",
    "MOVED",
    "STANDARD_ROWS",
    "Row",
    "bar",
    "clean",
    "shows",
]

#: Areas the interface profiles use for "rows that start at this level". A profile
#: that does not hide them, such as Keep Current Experience or one made before
#: 2.1.0, shows every row of every feature it shows.
STANDARD_ROWS = "standard_rows"
ADVANCED_ROWS = "advanced_rows"

#: A menu the bar no longer has -> the menu its unlisted rows join.
MOVED = {"Downloads": "Tools", "Quillins": "Tools"}

MENUS: tuple[tuple[str, str], ...] = (
    (
        "&Podcasts",
        """
Refres&h Feed
Refresh All N&ow
-
&Add Podcast...
&Browse Podcasts...
Open Episode &Link...
Add &From >|t
  Add &Personal Audio...|t|personal_audio
  Add an &Audiobook Collection...|t|collections
  Follow Podcast &Collection...|t|collections
  &Follow ACB Media Podcasts|a|acb_media
  Connect to &Spotify...|a|spotify
  &Browse Spotify Podcasts...|a|spotify
-
&Settings for This Podcast...
&Unfollow This Podcast...|||New
Archi&ve Podcast...|t||View
&Restore Archived Podcast...|t||View
-
Feed &Tools >|a
  &Feed Check...|a
  &Review Feed Repairs...|a
  &Podcast Index Credentials...|a|credentials
Bac&kup and Transfer >|t
  &Import OPML...|t|backups
  &Export OPML...|t|backups
  &Back Up My Podcasts...|t|backups
  &Restore from a Backup...|t|backups
  Back Up &Family Settings...|t|backups
  Re&store Family Settings...|t|backups
  E&xport My Setup...|t|backups|Tools
  I&mport My Setup...|t|backups|Tools
  Export My &Data...|a|export_data
  &Clear All Podcast Data from This Computer...|a|export_data
-
Prefere&nces...
Send to Tra&y
E&xit
""",
    ),
    (
        "Ed&it",
        """
&Undo Last Action
Undo &History...
-
Copy &Files|t
Copy &All Files|t
Copy Files to a D&rive or Folder...|t
-
Export Listening &Queue...|a|export_data
Export Listening &Notes...|a|export_data
-
&Dictate Here
""",
    ),
    (
        "&View",
        """
S&how +
Sort &Episodes +
So&rt Podcasts +
  &Custom Order|t|folders
Hide Caught-&Up Podcasts|t|caught_up
-
Arran&ge +|t
&Layout >|a
  Choose Col&umns...|a|customizing|Podcasts
  Place Vie&w Details...|a|customizing
  Place Colu&mns...|a|customizing
  Place &Row Speech...|a|customizing
  Speak in Column &Order|a|customizing
  Save La&yout...|a|customizing
  &Switch Layout...|a|customizing
  E&xport Layout...|a|customizing
  &Import Layout...|a|customizing
  What Have I C&hanged?...|a|customizing
  &Pin Context Command...|a|customizing
  &Clear Context Command Pins|a|customizing
-
Show Status &Bar
Interface Profile&s...
Customi&ze Interface Profiles...
&Customize Features...
""",
    ),
    (
        "&Go",
        """
&Find|||View
-
&Podcasts|||place:podcasts
&Inbox|||place:inbox
&New Episodes|||place:new_episodes
&Continue Listening|||place:continue_listening
Play &Queue|||place:queue
&Downloads|||place:downloads
Fa&vorites|t||place:favorites
Pla&ylists|t||place:playlists
Personal &Audio|t||place:personal_audio
Recently E&xpired|t||place:recently_expired
N&otifications|t||place:notifications
-
P&laces...|t||View
&Go to Place by Number...|t||View
Line&ups...|t||View
""",
    ),
    (
        "&Folder",
        """
&New Folder...|t|folders|Podcasts
&Move to Folder...|t|folders|Podcasts
&Copy to Folder...|t|folders|Podcasts
-
&Rename Folder...|t|folders|New
&Delete Folder...|t|folders|New
-
&Play All Unplayed|t|folders|New
&Add All to Queue|t|folders|New
-
&Export This Folder as OPML...|a|folders|New
-
&Inbox Folder...|t||View
Inbox Folder M&ode|t||View
Rearran&ge Library and Inbox...|t|folders|View
""",
    ),
    (
        "&Episode",
        """
Podcasts: stopped
-
Now &Playing...
Ab&out This Episode...
Player In&formation...|t
-
Start from the Be&ginning
Mar&k All as Played...
Keep &This Episode|t
-
Chapter &List...
Pla&y Checked Chapters...
&Bookmarks >
  Bookmark This &Moment
  Bookmark with a &Note...
  Bookmarks in This &Episode...
  &Bookmarks...
&Clips >|t
  &Make Clip...|t
  &Clips...|t
Add Ep&isode Note...
-
&Share and Send >|t
  Post What's Playing to &Mastodon...|t|share
  Post This Episode to &WordPress...|a|share
  Process with &Auphonic in Quill Converter...|a|share
  &Convert Linked Document with Scribe for Documents...|a|scribe
-
""",
    ),
    (
        "Play&back",
        """
&Play/Pause
&Stop
-
Skip &Forward
Skip &Back
&Volume >
  Volume &Up
  Volume &Down
  &Mute/Unmute
Sp&eed +
-
&Go to Position...
Back to &Where I Was
Skip S&ilence
&Next Chapter
P&revious Chapter
-
Play &Queue Run +
  Stop &After This Episode
S&leep +
S&ound +
  Sound &Enhancements...|t|sound
  Audio Output &Mode|t|sound
  Audio Output &Device...|t|sound
Sa&y >
  &Where Am I?
  &Time Remaining
  Say &Current Episode
""",
    ),
    (
        "&Transcript",
        """
Transcri&be Episode...
Make a Transcript of This &Chapter...|t
&Read Transcript...
&Save Transcript As...|t
Open Transcript in &Editor|t
-
Show Spea&kers|t
Re&name Speakers...|t
&Timestamps +|a
-
&Progress...
Say Pro&gress
""",
    ),
    (
        "T&ools",
        """
Resume Last Episode on Lau&nch
&Quiet Hours...
-
&Downloads >
  &Pause All Downloads|||Downloads
  &Resume All Downloads|||Downloads
  Download &Queue Order...|t||Downloads
  &Free Up Space|t||Downloads
  Run &Housekeeping Now|a||Downloads
&Listening Statistics...|t
&Carry My Place Between Machines...|t
-
Quic&k Actions...|a|customizing|Podcasts
My Co&mmands *|a|customizing|View
&Edit My Commands...|a|customizing|View
&Watched Folders...|a|watched_folders
&Global Hotkeys...|a|global_hotkeys
&Scribe for Documents +|a|scribe
Q&uillins *|a|quillins|Quillins
Manage Qu&illins...|a|quillins|Quillins
-
&AI Accounts and Privacy +
""",
    ),
    (
        "&AI",
        """
&Ask...|a|ai_features
Fr&ee AI Assistant...|a|ai_features
As&k About an Image...|a|ai_features
-
&This Episode >|a|ai_features
  Ask About These Show &Notes...|a|ai_features
  Is This Episode for &Me?|a|ai_features
  &Summarise This Episode|a|ai_features
  What &Did I Miss in This Episode?|a|ai_features
  Name These C&hapters...|a|ai_features
  Pre&view Speakers, Sections and Summary...|a|ai_features
My &Podcasts >|a|ai_features
  Find and Fo&llow...|a|ai_features
  &What Is This Podcast About?|a|ai_features
  &Organise My Podcasts...|a|ai_features
  T&idy the Podcasts I Follow...|a|ai_features
  &Build Me a Listening Run...|a|ai_features
  Smart Playlist from a Sen&tence...|a|ai_features
-
Which AI A&m I Using|a|ai_features
Choose You&r AI...|a|ai_features
Accounts and &Usage +|a|ai_features
""",
    ),
    ("&Window", ""),
    (
        "&Help",
        """
Command Pal&ette...
G&o To...
-
User Gui&de
&Tutorials...
&Keyboard Help >
  &Quick Key Card
  &Keyboard Shortcuts...
  Keyboard Shortcuts &Sheet...
&News and Changes >
  &What's New
  &Release Notes
  &Changelog
  &Family News...
-
&Messages and Progress >
  Repeat Last Res&ult
  Activit&y...|t
  &Progress...
  &Say Progress
  &Notifications...|t
&Support >
  Get Help from &Support...
  Recent &Problems...
Ad&vanced Help >|a
  &Media Tools|a|advanced_tools
  &Get FFmpeg...|a|advanced_tools
  &Product Requirements...|a|advanced_tools
  &Redeem Unlock Code...|a|advanced_tools
-
&Check for Updates...
Re&lease Channel...|a
&About QUILL Cast
""",
    ),
)


@dataclass(frozen=True, slots=True)
class Row:
    """One line of the table."""

    label: str
    level: str = "s"
    area: str = ""
    #: The old menu to take it from, or ``place:<id>`` for a place.
    source: str = ""
    #: "" a command, ">" a submenu made here, "+" moved whole, "*" whole if it has rows.
    kind: str = ""
    rows: tuple[Row, ...] = field(default=())

    @property
    def separator(self) -> bool:
        return self.label == "-"


@lru_cache(maxsize=2048)
def clean(label: str) -> str:
    """The words of a menu label: no letter, no key, no count."""
    text = label.partition("\t")[0].replace("&&", "\0").replace("&", "").replace("\0", "&")
    head, mark, tail = text.rpartition(" (")
    if mark and tail.endswith(")"):  # a key shown in words, and never anything else
        inside = tail[:-1]
        if inside.startswith(("Alt+", "Ctrl+", "Shift+")) or inside == "Escape":
            text = head
    return text.strip()


def _parse(text: str, menu: str) -> tuple[Row, ...]:
    top: list[tuple[Row, list[Row]]] = []
    for line in text.strip().splitlines():
        label, *fields = line.strip().split("|")
        level, area, source = ([*fields, "", "", ""])[:3]
        kind = label[-1] if label.endswith((" >", " +", " *")) else ""
        row = Row(
            label=label[:-2] if kind else label,
            level=level or "s",
            area=area,
            source=source or menu,
            kind=kind,
        )
        if line.startswith("  "):
            top[-1][1].append(row)
        else:
            top.append((row, []))
    return tuple(
        Row(row.label, row.level, row.area, row.source, row.kind, tuple(children))
        for row, children in top
    )


@lru_cache(maxsize=1)
def bar() -> tuple[tuple[str, tuple[Row, ...]], ...]:
    """Every menu in order, as (title, rows)."""
    return tuple((title, _parse(text, clean(title))) for title, text in MENUS)


def shows(profile: Any, level: str, area: str = "") -> bool:
    """Whether *profile* lists a row that starts at *level*.

    A feature somebody turned on for their profile brings all of its rows, whatever
    their level: asking for Backups in Simple means every backup row.
    """
    hidden = profile.get("hidden_areas", ()) if isinstance(profile, dict) else ()
    if not isinstance(hidden, (list, tuple, set, frozenset)):
        return True
    if area and area in hidden:
        return False
    if level == "s" or (ADVANCED_ROWS not in hidden and STANDARD_ROWS not in hidden):
        return True
    limited = STANDARD_ROWS in hidden if level == "t" else ADVANCED_ROWS in hidden
    if not limited:
        return True
    if not area:
        return False
    from quill.core.podcasts.interface_profiles import preset

    return area in preset("simple" if STANDARD_ROWS in hidden else "standard")["hidden_areas"]
