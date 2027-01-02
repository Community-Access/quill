"""Every feature QUILL Cast has, each with a switch (qc.md section 17).

Jeff: "all features should be configurable to turn them on or off."

Customize Features used to list eight areas. This is the complete inventory:
every capability, grouped, each a checkbox, each on by default -- only an
explicit *off* is stored (the rule :mod:`quill.core.app_features` follows), so
an area added later is on for everybody until they say otherwise. A
switched-off area is **absent**: its place is not in the Places list, its rows
are not in the menus, its cell is not in the status bar, its keys do nothing
(a key is a menu accelerator, and an absent row has none), and its window is
not in Go To. The palette still lists its command with "(off in Customize
Features)" so a listener who remembers the name learns where it went.

Two things make the list exhaustive rather than aspirational. Every command
id Cast registers or binds maps to exactly one area through
:func:`area_for_command` (the table is :mod:`.cast_command_areas`), and
``tests/unit/apps/test_cast_menus_follow_features.py`` asks the running app for
every id and fails on one the table does not place -- so a new command cannot
arrive without a switch. And the profiles
are written as what they take *away*, so a profile never hides a feature it
was written before.

The eight original ids (``downloads``, ``inbox``, ``queue``, ``transcripts``,
``statistics``, ``personal_audio``, ``sleep_timer``, ``backups``) are kept, so
nobody's saved choices change meaning.
"""

from __future__ import annotations

from quill.core.app_features import AppArea, AppProfile
from quill.core.podcasts.cast_command_areas import COMMAND_AREAS, area_for_command

__all__ = [
    "AREAS",
    "COMMAND_AREAS",
    "GROUPS",
    "PROFILES",
    "area_for_command",
    "area_ids",
    "areas_in_group",
    "group_of",
]

#: (group id, group label), in the order Customize Features shows them.
GROUPS: tuple[tuple[str, str], ...] = (
    ("places", "Places"),
    ("playing", "Playing"),
    ("library", "Library"),
    ("getting", "Getting podcasts"),
    ("keeping", "Keeping things"),
    ("telling", "Telling you"),
    ("data", "Listening data"),
    ("around", "Around the app"),
)


def _area(group: str, area_id: str, label: str, why: str) -> tuple[str, AppArea]:
    return group, AppArea(area_id, label, why)


_GROUPED: tuple[tuple[str, AppArea], ...] = (
    # -- Places ---------------------------------------------------------------
    _area(
        "places",
        "inbox",
        "Inbox",
        "The Inbox place, its folders and its caps: new episodes waiting to be "
        "triaged. Off, new episodes simply appear in their podcasts.",
    ),
    _area(
        "places",
        "queue",
        "Play Queue",
        "The Play Queue place and the queue run: a listening order built ahead of time.",
    ),
    _area(
        "places",
        "downloads",
        "Downloads",
        "The Downloads place, the Downloads menu, and the download and Copy Files rows. "
        "Off, episodes stream, and one you have already downloaded keeps its rows to "
        "show and remove it. Automatic downloads have their own setting in Preferences.",
    ),
    _area(
        "places",
        "personal_audio",
        "Personal Audio",
        "Your own recordings and audiobooks as a place: Add Personal Audio and watched folders.",
    ),
    _area(
        "places",
        "playlists",
        "Playlists",
        "Smart and hand-made playlists, as a place between Favorites and "
        "Personal Audio when any exist.",
    ),
    _area(
        "places",
        "notifications",
        "Notifications",
        "The Notifications place, its status bar count and its Help menu row. Off, Cast "
        "still keeps the list.",
    ),
    # -- Playing --------------------------------------------------------------
    _area(
        "playing",
        "now_playing",
        "Now Playing window",
        "The console for the playing episode: the slider, chapters, your note, the "
        "show notes. Off, the status bar and the Playback menu still play everything.",
    ),
    _area(
        "playing",
        "lineups",
        "QUILL Lineups",
        "Lists of anything to play, built by rules you write and arranged by hand, "
        "shared with Quill Radio. Off, the queue and playlists still do everything they did.",
    ),
    _area(
        "playing",
        "transcripts",
        "Transcripts and chapters",
        "The Transcript menu, the chapter and clip rows, and the chapter buttons. Clips "
        "you have already made stay under Clips, on the Episode menu.",
    ),
    _area(
        "playing",
        "notes",
        "Show notes and your notes",
        "The rows for show notes, About This Episode, bookmarking and writing notes. "
        "Bookmarks you have already made stay under Bookmarks, on the Episode menu.",
    ),
    _area(
        "playing",
        "sleep_timer",
        "Sleep timer",
        "The Sleep menu under Playback, and the sleep timer's status bar cell.",
    ),
    _area(
        "playing",
        "speed",
        "Speed controls",
        "The Speed menu under Playback, each podcast's Playback Speed row, and the "
        "speed in the status bar. The speed you have set still applies.",
    ),
    _area(
        "playing",
        "sound",
        "Sound Enhancements",
        "The equaliser, loudness, mono and output device rows under Playback, Sound. "
        "What you have set still applies.",
    ),
    _area(
        "playing",
        "skipping",
        "Skipping",
        "The Skip Forward, Skip Back and Skip Silence rows. What you have set still applies.",
    ),
    _area(
        "playing",
        "winamp_keys",
        "Winamp playback keys",
        "Nothing on the menus yet. To turn the letter keys off, use Winamp playback "
        "keys in Preferences.",
    ),
    _area(
        "playing",
        "global_hotkeys",
        "Global hotkeys",
        "The Global Hotkeys row under Tools. Hotkeys you have already set keep working.",
    ),
    # -- Library ---------------------------------------------------------------
    _area(
        "library",
        "folders",
        "Folders and custom order",
        "Making folders, moving podcasts into them, and putting rows in your own order. "
        "Folders you already have stay, and can still be renamed and deleted.",
    ),
    _area(
        "library",
        "find",
        "Find",
        "The Find row on the Go menu. The Find box itself stays above the places.",
    ),
    _area(
        "library",
        "feed_check",
        "Feed Check",
        "Feed Check, Review Feed Repairs and Find New Address. Off, Cast still repairs "
        "feeds on its own.",
    ),
    _area(
        "library",
        "filters",
        "Episode filters and smart playlists",
        "The rows that write Episode Filters and make smart playlists. A filter already "
        "written still applies, and its podcast keeps the row that changes it.",
    ),
    _area(
        "library",
        "customizing",
        "Quick Actions and Choose Columns",
        "The rows that reorder the context menus, choose columns and layouts, and edit "
        "My Commands. Everything you have already chosen stays as it is.",
    ),
    _area(
        "library",
        "caught_up",
        "Hide caught-up podcasts",
        "The View switch that hides podcasts with nothing unplayed. It stays while it "
        "is hiding some.",
    ),
    _area(
        "library",
        "watched_folders",
        "Watched folders",
        "The Watched Folders row under Tools. Folders you already watch are still watched.",
    ),
    # -- Getting podcasts --------------------------------------------------------
    _area(
        "getting",
        "directory",
        "Directory search and Add by address",
        "Add Podcast, Browse Podcasts, Open Episode Link, and adding an audiobook or "
        "podcast collection.",
    ),
    _area(
        "getting",
        "acb_media",
        "Follow ACB Media",
        "The one-key row that follows every ACB Media podcast.",
    ),
    _area(
        "getting",
        "backups",
        "Backups and OPML",
        "Backing up the library, your setup and the family's settings, restoring "
        "them, and importing or exporting a subscription list. This switches them "
        "off entirely.",
    ),
    _area(
        "getting",
        "credentials",
        "Private feeds and directory credentials",
        "The rows for a private feed's username and password and for a Podcast Index "
        "key. A podcast that is signed in keeps its row.",
    ),
    _area(
        "getting",
        "spotify",
        "Spotify podcasts",
        "Connecting to Spotify and browsing its podcasts (experimental).",
    ),
    # -- Keeping things ------------------------------------------------------------
    _area(
        "keeping",
        "auto_download",
        "Automatic downloads",
        "Nothing on the menus yet. How many new episodes Cast downloads by itself is "
        "set in Preferences and in Settings for This Podcast.",
    ),
    _area(
        "keeping",
        "retention",
        "Retention and housekeeping",
        "Free Up Space, Run Housekeeping Now and Episodes to Keep. The clean-up rules "
        "you have set still run; change those in Preferences.",
    ),
    _area(
        "keeping",
        "keep_episode",
        "Keep This Episode and Refresh Episode Audio",
        "Keeping one episode safe from automatic cleanup and fetching its audio again.",
    ),
    _area(
        "keeping",
        "export_data",
        "Export my data and Delete all data",
        "Export My Data, Clear All Podcast Data, and the Edit menu's listening queue "
        "and notes exports.",
    ),
    # -- Telling you ---------------------------------------------------------------
    _area(
        "telling",
        "toasts",
        "Toasts",
        "Nothing on the menus yet. To stop the pop-up notifications, use Desktop toasts "
        "in Preferences.",
    ),
    _area(
        "telling",
        "earcons",
        "Sounds",
        "Nothing on the menus yet. To turn Cast's sounds off, use App Sounds under "
        "Playback, Sound.",
    ),
    _area(
        "telling",
        "digest",
        "New-episode digest",
        "One sentence on launch about what arrived while Cast was closed.",
    ),
    _area(
        "telling",
        "feed_notices",
        "Feed failure and gone-quiet notices",
        "Nothing on the menus yet. What Cast tells you about a failing or quiet feed is "
        "set in Preferences.",
    ),
    _area(
        "telling",
        "feed_timer",
        "Automatic feed check",
        "The Change Schedule row on a podcast's menu. Checks still run on the schedules "
        "you have set; turn them off in Preferences.",
    ),
    _area(
        "telling",
        "transitions",
        "Dialog transition announcements",
        "Nothing on the menus yet. To stop Cast saying a window's name, use Announce "
        "dialog transitions in Preferences.",
    ),
    # -- Listening data --------------------------------------------------------------
    _area(
        "data",
        "statistics",
        "Statistics",
        "Listening statistics, streaks and Year in Review. Nothing here leaves this "
        "computer. Off, your listening is not counted, and the numbers you already have "
        "are kept.",
    ),
    _area(
        "data",
        "recently_played",
        "Recently played and Continue Listening",
        "The Continue Listening place and the Recently Played menu. Off, Cast still "
        "remembers where you stopped in each episode.",
    ),
    _area(
        "data",
        "sync",
        "Listening Places sync",
        "The Carry My Place Between Machines row under Tools. Off, a folder you have "
        "already set up still syncs; stop it there first.",
    ),
    # -- Around the app ------------------------------------------------------------------
    _area(
        "around",
        "status_bar",
        "Status bar",
        "The nine cells along the bottom, F6 away.",
    ),
    _area(
        "around",
        "tray",
        "Send to Tray",
        "The Send to Tray row under Podcasts, and sending Cast to the tray with "
        "Alt+F4. The tray icon and its menu stay either way.",
    ),
    _area(
        "around",
        "tutorials",
        "Tutorials",
        "The Tutorials row under Help.",
    ),
    _area(
        "around",
        "palette",
        "Command Palette and Go To",
        "The Command Palette and Go To rows under Help, with their keys.",
    ),
    _area(
        "around",
        "share",
        "Share and export audio",
        "Sharing a moment or a link, posting to WordPress or Mastodon, sending an "
        "episode to Auphonic, and saving an episode's audio as a file.",
    ),
    _area(
        "around",
        "scribe",
        "Scribe for Documents",
        "Converting a document an episode links to, and the Scribe for Documents menu under Tools.",
    ),
    _area(
        "around",
        "quillins",
        "Quillins",
        "The Quillins menu, for extensions.",
    ),
    _area(
        "around",
        "ai_features",
        "AI features",
        "The AI menu. Off, signing out and the privacy agreement move to Tools, AI "
        "Accounts and Privacy.",
    ),
)

AREAS: tuple[AppArea, ...] = tuple(area for _group, area in _GROUPED)
_GROUP_OF: dict[str, str] = {area.id: group for group, area in _GROUPED}


def area_ids() -> frozenset[str]:
    return frozenset(_GROUP_OF)


def group_of(area_id: str) -> str:
    return _GROUP_OF.get(area_id, "")


def areas_in_group(group_id: str) -> list[AppArea]:
    return [area for group, area in _GROUPED if group == group_id]


# -- profiles ---------------------------------------------------------------------- #

_JUST_LISTEN_OFF = frozenset(
    area.id
    for _group, area in _GROUPED
    if area.id
    not in {
        "inbox",
        "queue",
        "downloads",
        "now_playing",
        "sleep_timer",
        "speed",
        "skipping",
        "notes",
        "recently_played",
        "status_bar",
        "directory",
        "find",
        "folders",
        # In every set: it is how people find what a set took away (2027-01-01).
        "palette",
    }
)

_EARSHOT_LIKE_OFF = frozenset({
    "playlists",
    "notifications",
    "winamp_keys",
    "global_hotkeys",
    "feed_check",
    "customizing",
    "watched_folders",
    "acb_media",
    "credentials",
    "spotify",
    "export_data",
    "earcons",
    "digest",
    "feed_notices",
    "transitions",
    "statistics",
    "sync",
    "tray",
    "tutorials",
    "quillins",
    "ai_features",
    "share",
    "scribe",
    "toasts",
})

PROFILES: tuple[AppProfile, ...] = (
    AppProfile(
        "everything",
        "Everything",
        f"All {len(AREAS)} areas on, which is what a new install is. Choose it to "
        "get back to the shipped answer after experimenting.",
        frozenset(),
    ),
    AppProfile(
        "just_listen",
        "Just Listen",
        "Short menus for playing podcasts. Keeps the Inbox, Play Queue, Downloads, "
        "Continue Listening, Now Playing, the sleep timer, speed, skipping, notes and "
        "bookmarks, Find, folders, Add Podcast, the status bar and the Command Palette. "
        "Takes away the rows "
        "for every other feature, such as transcripts and chapters, playlists, Personal "
        "Audio, Lineups, sound settings, sharing, backups, statistics, tutorials, "
        "extensions and AI, in the menu bar and the context menus. "
        "Listening is no longer counted. Automatic checks, notifications and sounds "
        "carry on as you set them in Preferences.",
        _JUST_LISTEN_OFF,
    ),
    AppProfile(
        "earshot_like",
        "Earshot-like",
        "Close to the Earshot phone app. Keeps the Inbox, Play Queue, Downloads, "
        "Personal Audio, transcripts and chapters, filters, sound settings, backups and "
        "the Command Palette. Takes away the rows for every other feature, such as "
        "playlists, the Notifications list, global hotkeys, Feed Check, watched "
        "folders, ACB Media, Spotify, sharing, Scribe for Documents, statistics, "
        "tutorials, extensions and AI, in the menu bar and the context menus. Listening "
        "is no longer counted. Notifications, sounds and the Winamp keys carry on as "
        "you set them in Preferences.",
        _EARSHOT_LIKE_OFF,
    ),
)
