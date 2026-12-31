"""What every Quill Radio window is *for* -- the F1 help's closing paragraph.

QUILL's editor answers F1 with two things: what the window you are standing in
is for, and what the control under focus does. Quill Radio models that here
(2026-08-23, requested directly: "every control and every surface having great
help when F1 is pressed"). This module is the wx-free half: a catalogue of
surface purposes keyed by window title, and the pure text helpers the F1
dialog composes with. The wx half -- finding the focused control, showing the
dialog -- lives in :mod:`quill.ui.radio.context_help`.

Keyed by **window title** rather than by class or module: the title is the one
identity a window already announces to the listener, it is stable (the
raise-if-open guards key on it too), and it is what a person would quote back
in a bug report. Dynamic titles ("Now Playing: WQXR") resolve by prefix.

The catalogue is **gated** (GATE-RADIO-HELP, ``quill/tools/radio_help_audit.py``):
every ``wx.Frame``/``wx.Dialog`` title constructed in the radio UI must
resolve here, so a new surface cannot ship without saying what it is for.

Wording rules, so the entries stay worth reading:

* One to three sentences. The first says what the window is for; the rest say
  what somebody actually does here or the one fact that saves a support email.
* Address the listener ("your favorites"), never the developer.
* No key-by-key tours -- the control section below the purpose covers the
  control under focus, and the Keyboard Shortcuts Sheet covers the rest.
"""

from __future__ import annotations

from quill.core.audiobookshelf import help_text as _abs_help
from quill.core.control_help import (
    compose_control_body as compose_control_body,
)
from quill.core.control_help import (
    role_usage as role_usage,
)
from quill.core.lineups.help_text import LINEUP_PREFIX_PURPOSES, LINEUP_PURPOSES
from quill.core.mastodon.help_text import PURPOSES as _MASTODON_PURPOSES
from quill.core.podcasts.artwork import ARTWORK_PURPOSE
from quill.core.public_collection_help import RADIO_COLLECTION_PURPOSES
from quill.core.windows_dictation.surface_help import PROGRESS_PREFIX_PURPOSES

PURPOSES: dict[str, str] = {
    "Publisher Artwork": ARTWORK_PURPOSE,
    **RADIO_COLLECTION_PURPOSES,
    "Move to Position": (
        "Move the selected row to the top, bottom, or a numbered position. "
        "Escape leaves the order unchanged."
    ),
    # -- the windows -------------------------------------------------------------
    "Quill Radio": (
        "The main window: your favorite stations as a folder tree you play "
        "from. The line at the top says what is playing, the tree is yours to "
        "arrange, and Mute and Volume sit below it. Everything else is one "
        "key away: Ctrl+B browses, Ctrl+G opens the Go To list of places, and "
        "F6 reaches the status bar's transport buttons."
    ),
    "Radio Receivers": (
        "Browse remote radio receivers by place, country, call sign or name, "
        "and see how each can be reached. Nothing plays until you ask: Listen "
        "plays an FM-DX, KiwiSDR or OpenWebRX receiver inside Radio after you confirm the "
        "connection, and Up and Down in the Frequency box then tune it. Preview reviews a "
        "tuning change without touching the audio, Apply makes it, and Save "
        "Preset keeps a frequency, mode and filter for that receiver. For OpenWebRX, "
        "Open Receiver Website lets you choose a different profile if its operator allows it; "
        "changing the profile may interrupt other listeners. UberSDR and PhantomSDR directory "
        "rows open their websites; only an explicitly approved manual Kiwi bridge can listen "
        "natively, and Radio cannot confirm or change its frequency."
    ),
    "Operator-confirmed Kiwi bridge": (
        "Confirm the operator-published guest bridge and permitted initial frequency. "
        "Native listening cannot verify tuning."
    ),
    "Initial bridge frequency": (
        "Enter the initial frequency the operator permits you to request. "
        "It does not confirm what is actually received."
    ),
    "Bridge receive mode": (
        "Choose the operator-permitted mode for this one guest listening session. "
        "Radio does not send subsequent tune commands."
    ),
    "Connect to Receiver": (
        "A question before Radio first connects to a remote receiver. It says "
        "who can see your internet address and what is sent. Connect starts "
        "listening; Don't Connect, the default, sends nothing. Check Remember my "
        "choice to stop being asked for that one receiver."
    ),
    "Quill Radio Tutorials": (
        "Guided lessons, one step at a time, that can run the step for you and "
        "notice when you have done it. The contents list is grouped by track "
        "and remembers where you stopped; typing 'here' in the filter box "
        "narrows it to the tutorials about the window you came from. Follow me "
        "watches what the app is doing -- never which key you pressed -- and "
        "moves you on by itself."
    ),
    "Ask": (
        "A conversation about what is playing, on whichever AI is in use: the "
        "station and the title the stream is announcing go with every message, "
        "so 'what is this song' needs no names typed. Type in Your message and send it with "
        "Enter, or Control+Enter if you chose that; the reply is read aloud and added to the "
        "conversation "
        "above. The Quick questions list holds Radio's nine questions and a few "
        "more: arrow freely and press Enter on one to put it in the message box. "
        "The ones that send something about you say so before anything goes."
    ),
    "Choose Your AI": (
        "Choose where Quill Radio's AI comes from: QUILL's free AI, your ChatGPT plan, "
        "GitHub Copilot, Codex or your own key. The list says which is in use; "
        "Enter uses the selected one or signs in to it, and Delete signs a "
        "signed-in one out. Choosing here changes nothing in the other apps."
    ),
    "Sign In to Your AI": (
        "Sign in to the AI you chose. Open the Page takes you to its sign-in page; "
        "approve there, and this closes itself once you are signed in."
    ),
    "AI Usage": (
        "How much each AI you have set up has been used, one sentence each, and "
        "whose count it is. Manage Usage opens the selected one's own page."
    ),
    "Browse Stations": (
        "A search-free tree for wandering: every source Quill Radio knows -- "
        "your favorites, world directories, podcasts, audiobooks, NOAA "
        "weather, free music -- as branches you expand to reveal stations. "
        "Enter plays the highlighted row, Shift+F10 offers everything else "
        "you can do to it, and Ctrl+F finds within the folder you are in."
    ),
    "Internet Radio": (
        "Field-based station search across every enabled directory at once. "
        "Type a name, narrow by country, language or genre, and play or save "
        "what comes back. Browse Stations (Ctrl+B) is the wandering "
        "counterpart; this window is for when you can already name what you "
        "want."
    ),
    "Search Stations": (
        "Field-based station search across every enabled directory at once. "
        "Type a name, narrow by country, language or genre, and play or save "
        "what comes back. Clear Recent Searches... in the Station menu forgets "
        "the searches remembered in the name box."
    ),
    "Manage Favorite Stations": (
        "Your whole favorites collection in one place: search it, play from "
        "it, rename, remove, and arrange stations into folders. Changes save "
        "immediately and the main window's tree follows along."
    ),
    "Schedule Recording": (
        "Record a station at a time you choose, once or on repeat. Add an "
        "entry with a station, a start time and a length; Quill Radio wakes "
        "for it, captures it, and files the recording where the Recordings "
        "window will list it."
    ),
    "Radio Recordings": (
        "Everything you have recorded, live: the capture being written right "
        "now with its size growing, every finished file newest first, and "
        "upcoming scheduled recordings. Enter plays a finished recording; "
        "the Winamp letter keys (X, C, V, B, Z) drive playback if you have "
        "them on. With QUILL Transcribe installed, select one finished local "
        "recording, press Shift+F10 and choose Transcribe Recording. Choose a "
        "model in Transcribe. Nothing starts or uploads when the dialog opens."
    ),
    "Downloads": (
        "The download queue, and everything you can do to it. Finished rows "
        'stay until you clear them so "did that actually download?" always '
        "has an answer, and Enter on a saved row opens the folder it landed "
        "in."
    ),
    "YouTube Comments": (
        "The comments people left on a YouTube video, one per row, with "
        "replies right after the comment they answer. Type in Search comments "
        "to narrow the list, change Sort by for the newest, read the selected "
        "comment in full in Full text, and use Load More for the next hundred. "
        "Keys: Alt+M Search comments, Alt+B Sort by, Alt+C the list, Alt+T Full "
        "text, Alt+L Load More, Alt+P Copy Comment. Escape closes it and takes "
        "you back where you were."
    ),
    # The Live Chat window and its neighbours (youtube_live_chat_window,
    # youtube_video_window, youtube_sponsorblock_ui, youtube_search_filters_ui).
    "YouTube Live Chat": (
        "A YouTube live stream's chat, or a finished stream's replay, oldest at "
        "the top and newest at the bottom. New messages are added without "
        "moving you. Keys: Home and End, Ctrl+Up and Ctrl+Down for the same "
        "person's previous or next message, Ctrl+J the newest, Ctrl+L read the "
        "newest without moving, Ctrl+T when the selected one was sent, Space "
        "pause, Ctrl+S speak new messages on or off, F6 between the list, Full "
        "text and the filter. Escape closes it."
    ),
    "YouTube Video": (
        "Everything about one YouTube video apart from playing it: whether it "
        "is live or when a premiere starts, its description, the moments the "
        "description lists (Enter jumps there while it plays), Live Chat, Save "
        "Audio, and a reminder for a premiere. Escape closes it."
    ),
    "About This Channel": (
        "A YouTube channel's name, subscriber count and the description it "
        "wrote about itself, to read with the arrow keys. Escape closes it."
    ),
    "Skip Sponsor Segments": (
        "Whether Quill Radio jumps over the parts of YouTube videos that "
        "SponsorBlock's volunteers have marked as sponsor reads, self-promotion "
        "and the like, and which kinds. Off until you turn it on here."
    ),
    "Search YouTube with Filters": (
        "Search YouTube with the filters YouTube's own Filters menu offers -- "
        "type, upload date, length and sort order -- or search YouTube Music's "
        "songs. The answers land in Browse Stations' Search Results."
    ),
    "Song History": (
        "What each station has played while you listened: every title the "
        "stream reported, newest first, with the time it was heard. From a "
        "song you can copy it, keep it in the Clip Library, or ask for "
        "background on it."
    ),
    "Player": (
        "The whole transport in one small window: what is playing, where you "
        "are in it, and buttons for play, stop, skipping, speed, chapters and "
        "volume. Ctrl+Shift+G opens it from anywhere -- or brings it to the "
        "front if it is already open -- and Escape puts you back where you "
        "came from."
    ),
    "Quill Radio Captions": (
        "The captions for what is playing, as text you can read at your own "
        "pace. Each line joins the ones already spoken and the line being "
        "spoken now is marked with a greater-than sign, so arrowing up "
        "re-reads what you missed. It never announces itself. Turn off Follow "
        "Playback to hold the view still while you read back; Escape closes "
        "the window and turns captions off."
    ),
    "Quill Radio Video": (
        "The picture, when what is playing has one. The audio and every "
        "transport key keep working whether or not this window is open; F11 "
        "fills the screen and Escape leaves full screen."
    ),
    # -- the dialogs -------------------------------------------------------------
    "Add Custom Station": (
        "Add a station Quill Radio's directories do not know, by pasting its "
        "own stream address. Name it what you like; it lands in your "
        "favorites as a custom station and plays like any other."
    ),
    "Audio and Described Audio": (
        "Choose which audio track plays when what you are watching or "
        "listening to carries more than one -- the described-audio track, a "
        "different language, a commentary. For described video, this is where "
        "the description lives."
    ),
    "Audio Health": (
        "Can this installation play and record? Each row names one piece of "
        "the media machinery -- the playback engine, the recorder, the "
        "converters -- and says plainly whether it is present, with a button "
        "to fetch anything missing."
    ),
    "Browse Sources": (
        "Choose which sources appear in the Browse Stations tree. A source "
        "that is off is not merely hidden -- it is never contacted at all."
    ),
    "Caption Settings": (
        "How captions look when a video shows them: size, colors, and "
        "placement. Changes apply to the caption display, not to the video "
        "itself."
    ),
    "Chapters": (
        "The chapter list of what is playing. Enter jumps straight to the "
        "highlighted chapter; the player keeps playing from there."
    ),
    "Closing Quill Radio": (
        "A recording is being written right now, and exiting would stop it. "
        "Exit finishes the file and quits; Minimize to Tray keeps recording "
        "with the window tucked away; Cancel returns to the app. The "
        "checkbox makes your answer permanent -- changeable later in "
        "Preferences."
    ),
    "Download Audiobook List": (
        "Asked once, while Project Gutenberg's audiobook list is not on this "
        "computer yet. Download fetches it in the background, and you can keep "
        "listening; Not now leaves it and does not ask again. Refresh Audiobook "
        "List on the Station menu fetches it at any time."
    ),
    "Download Preferences": (
        "Where downloads land, how they are filed, and whether the queue "
        "keeps going when the window closes. These settings govern every "
        "download, from any source."
    ),
    "Find Streams from a Website": (
        "Point Quill Radio at a web page you know carries a stream, and it "
        "scans the page for playable stream links. Useful for the station "
        "whose website plays fine in a browser but appears in no directory. "
        "In the list, Shift and the arrow keys or Ctrl+A select several, Ctrl+F "
        "finds a stream, and the Applications key opens a menu to sort, filter, "
        "copy links, or add them all to Favorites. The address box remembers "
        "the last ten sites that found a live stream; Clear Recent Searches... "
        "in the Station menu forgets them. Reopen Last Results shows the streams "
        "from your last scan again, as you left them, without scanning or playing "
        "anything; Alt+Shift+O plays a random stream from the rows shown."
    ),
    "Go To": (
        "Every place in Quill Radio, one keystroke away: a numbered list of "
        "destinations that never renumbers itself. Press an entry's number "
        "to go there -- open or not, it opens or comes to the front. Go To "
        "Settings chooses what is listed and in what order."
    ),
    "Go To Settings": (
        "Arrange the Go To menu: which places are in it, in what order, ten "
        "at most -- numbered 1 to 9 then 0, which is why ten. What you use "
        "most belongs at 1, because you will press Ctrl+G then 1 without "
        "reading anything."
    ),
    "Edit Station Tags": (
        "Your own words for a station, so a search finds it by them: a team it "
        "carries, a show you like, anything. Type them in Your tags, separated "
        "by commas, and press Enter. The directory's own tags are listed below, "
        "read-only, because they are searched too. Empty the box to remove your "
        "tags; Escape leaves everything as it was."
    ),
    "Import Stations": (
        "Bring stations in from a playlist file -- M3U, PLS -- or another "
        "player's export. What arrives lands in your favorites; nothing "
        "already there is touched."
    ),
    "What Was Left Out": (
        "Everything a backup, a restore or a setup file left out, one row per "
        "item, each with the reason -- stored only in OneDrive, in use by "
        "another program, a path too long for Windows. Nothing listed here was "
        "deleted. What to do about it is under the list, and Copy List takes "
        "the whole thing with you."
    ),
    "Keyboard Shortcuts Sheet": (
        "Every key Quill Radio answers to, in one filterable list, built by "
        "reading the menus in front of you -- so it shows the keys you "
        "actually have, including anything you rebound. Type to filter; "
        "Copy All takes the list with you."
    ),
    "Listening Statistics": (
        "A report of your listening: which stations, how long, and when. It "
        "reads your own local history and nothing leaves this computer."
    ),
    "Community Picks": (
        "Stations and podcasts the community recommends, kept as a list on the "
        "web so it grows without waiting for an update. It works the same way "
        "as ACB Media Podcasts: choose from the left, arrange on the right, and "
        "Add These puts them in your Favorites and Subscriptions in that order. "
        "When the list cannot be fetched the window says so and shows the copy "
        "that came with the app, so it always opens. Anything you have already "
        "added says so, and an entry the curators retire simply stops being "
        "offered -- nothing you added is ever removed for you."
    ),
    "Suggest a Station or Podcast": (
        "Tell us about something worth adding to the Community Picks list. It "
        "goes by email to support@community-access.org, where a person at "
        "Community Access reads it: press Send Suggestion and your own mail "
        "program opens with it written, then press Send there. No account and "
        "no website. It is checked first, so a missing address or something "
        "already on the list is caught here. With no mail program, the whole "
        "suggestion goes on your clipboard to paste into any email. Nothing is "
        "sent at all in Safe Mode."
    ),
    "ACB Media Podcasts": (
        "Everything ACB Media publishes, so you can choose what to keep. The "
        "list on the left is the whole lineup, alphabetically; arrow it and the "
        "Description box reads what each show is. Add moves one across, Add All "
        "takes everything you do not already have. The list on the right is what "
        "you are about to add: it stays alphabetical however you add to it, "
        "until you use Move Up or Move Down, and from then on it stays exactly "
        "as you arranged it. Add These subscribes to them and puts them in a "
        "Favorites folder in that same order; a podcast there opens straight "
        "into its episodes. Shows you already have are listed and say so."
    ),
    "ACB Media Schedule": (
        "What is on the ten ACB Media channels this week, Sunday to Saturday, "
        "with a heading before each day. Enter tunes in to the highlighted "
        "programme's channel; the buttons and the context menu also offer "
        "Schedule a Recording, Set a Reminder, Add to the Play Queue and Copy "
        "Details. Search narrows the week in place, and the channel box "
        "narrows it to one. The schedule is kept on this computer, so it opens "
        "with no connection and says how old it is when it does."
    ),
    "Set a Reminder": (
        "Be told about this at a time you choose -- a programme in the "
        "schedule, a station, a recording. Pick how much warning you want, "
        "add a note if there is something to say with it, and choose High "
        "priority if it should come through quiet hours. A reminder only "
        "tells you: it never starts, records or queues anything by itself."
    ),
    "Upcoming": (
        "Everything Quill Radio has planned -- reminders and scheduled "
        "recordings together, soonest first, with the kind on every row. "
        "Snooze and Dismiss work on a reminder; a recording is cancelled in "
        "Schedule Recording, where it was made, because Dismiss on the wrong "
        "row would mean a very different morning."
    ),
    "Quiet Hours": (
        "The window in which this app stops speaking on its own: check ticks, "
        "new-episode notices, download notices. Feeds are still checked and "
        "downloads still run -- only the announcements wait -- and anything "
        "you press a key for still answers. The window is shared with the "
        "other Quill listening apps."
    ),
    "Undo History": (
        "The last ten things you can take back, newest first, each saying what "
        "undoing it brings back. Undo This One takes back the highlighted step "
        "alone and leaves the rest; Ctrl+Z always takes the newest."
    ),
    "Recent Problems": (
        "Everything that has failed recently, in one list that outlives the "
        "announcement: feeds that could not be read, downloads that died, "
        "streams that dropped -- each with its reason and the time it "
        "happened. Retry tries the highlighted row again; nothing here is "
        "sent anywhere."
    ),
    "Record Station": (
        "Record the chosen station, starting now, for a length you set -- or "
        "open-ended with a safety cap. The capture runs in the background; "
        "the Recordings window and the status bar both show its progress."
    ),
    "Recording Settings": (
        "How recordings are made: where the files go, how they are named, "
        "the format they are kept in, and the safety limits that stop an "
        "open-ended capture from filling the disk."
    ),
    "Resume Recording": (
        "Quill Radio closed while this recording was still being written -- "
        "a crash, a shutdown, a log-off. The message says which recording, how "
        "much it recorded and where that is kept. Resume records the remaining "
        "time on the same station as a separate file; Skip records nothing more. "
        "Neither deletes what was recorded. Don't ask me again remembers the "
        "answer; Preferences can change it."
    ),
    "Resume Recordings": (
        "Quill Radio closed while these recordings were still being written. "
        "The list gives each one's station, start, how much it recorded and how "
        "much is left. Resume All records the remaining time of each as a "
        "separate file; Skip All records nothing more. Neither deletes what was "
        "recorded."
    ),
    "Search Sources": (
        "Choose which directories Find Stations asks. Fewer sources answer "
        "faster; a source that is off is never contacted."
    ),
    "Sleep Timer": (
        "Stop playback by itself after a time you choose, so the radio does "
        "not play to an empty room all night. The status bar's Sleep timer "
        "cell counts it down; setting a new time replaces the old one."
    ),
    "Station Catalog Status": (
        "Where browsing's answers come from: which sources are stored in the "
        "local station catalog, how fresh each one is, and which are "
        "live-only and why. The catalog is derived data -- it can be rebuilt "
        "from here at any time without touching your favorites."
    ),
    "Station Details": (
        "Search stations by name, call sign, frequency, slogan or place, and "
        "read what the signed station pack knows about each one, with where "
        "each fact came from. Each result says why it matched. Read only; "
        "nothing here changes your favorites."
    ),
    "Wake-Up Timer": (
        "Start a station playing at a time you choose -- an alarm clock that "
        "wakes you to radio. Quill Radio must be running (or in the tray) at "
        "the set time; the status readout here says what is scheduled."
    ),
    "Add from YouTube Playlist": (
        "Bring the entries of a YouTube playlist in as playable items. Pick "
        "the ones you want; each arrives as its own row in your favorites."
    ),
    "Quill Radio Preferences": (
        "Every setting in one place: launch behaviour, closing behaviour, "
        "the playback engine and output device, favorites ordering, "
        "logging, the station catalog, and the shared data folder. Each "
        "setting applies the moment you save."
    ),
    # -- the first-run screens ---------------------------------------------------
    "Welcome to Quill Radio": (
        "A three-screen tour for a first launch. Nothing here is a setting "
        "you can get wrong: read, press Next, and Skip leaves at any point."
    ),
    "Find something to listen to": (
        "The second first-run screen: the two doors to stations -- Browse "
        "Stations for wandering by category, Find Stations for searching by "
        "name -- and the button that opens Browse right now."
    ),
    "Keep the ones you like": (
        "The last first-run screen: how a found station becomes a favorite, "
        "and where favorites live afterwards -- the tree on the main window."
    ),
    # -- small utility prompts ---------------------------------------------------
    "Jump to Time": (
        "Type a position -- 90, 1:30, or 1:02:03 -- and playback moves straight there."
    ),
    "Jump By": (
        "Move by an amount from where you are, rather than to a time: +5:00 "
        "goes five minutes on, -30 thirty seconds back, and back 2:30 or "
        "forward 1:00:00 work too. Alt+J repeats the last jump without asking."
    ),
    "Jump to File": ("Type any part of a recording's name and the list jumps to the first match."),
    "Local Media": (
        "Your own music, audiobooks and video, in playlists you make. Playlists "
        "are on the left and the selected one's items on the right; Enter plays "
        "from an item and carries on through the playlist, Shift+F10 opens "
        "everything a row can do, and Ctrl+O adds files. Removing an item never "
        "touches the file on your computer."
    ),
    "Add a Folder": (
        "Type or paste the path of a folder, or choose Browse to pick one, and "
        "Quill Radio adds every song, audiobook and video in it. Include "
        "Subfolders looks inside the folders within it too; Keep Up with the "
        "Folder adds files that appear there later, whenever the playlist opens."
    ),
    "Local Media Item Properties": (
        "Everything known about one file in a playlist: its title, artist and "
        "album, its length, where it is on your computer and whether it is still "
        "there. Read it with the arrow keys, or copy any of it."
    ),
}

# Release channels: the shared windows (quill/ui/updates) take their titles and
# purposes from one place, so a title can never ship without its F1 paragraph.
from quill.core.updater.wording import window_titles as _channel_windows  # noqa: E402

PURPOSES.update(_channel_windows("Quill Radio"))
# QUILL Lineups: one window, one help text, in both apps (core/lineups/help_text).
PURPOSES.update(LINEUP_PURPOSES)
PURPOSES.update(_MASTODON_PURPOSES)  # Post What's Playing to Mastodon
# Audiobookshelf: shared windows, shared words (core/audiobookshelf/help_text).
PURPOSES.update(_abs_help.PURPOSES)

#: Purposes for windows whose titles carry live data, matched by prefix.
PREFIX_PURPOSES: tuple[tuple[str, str], ...] = (
    (
        "Now Playing",
        "Everything known about what is playing, as reviewable, copyable "
        "text: the station's own details, the current track, and the live "
        "playback status. It is a snapshot -- open it again for fresh facts.",
    ),
    (
        "Details:",
        "One station's details -- source, stream address, format, country -- "
        "as reviewable, copyable text, exactly as the search results show "
        "them.",
    ),
    (
        "Song History",
        "What each station has played while you listened: every title the "
        "stream reported, newest first, with the time it was heard.",
    ),
    (
        "Help:",
        "This is the help window itself: the control you were on first, then "
        "what the window you were in is for. Escape returns you to it.",
    ),
    (
        "Chapters",
        "The chapter list of what is playing. Enter jumps straight to the highlighted chapter.",
    ),
    (
        "What the Station Played",
        "What the station says it played, from the playlist it publishes "
        "itself, newest first, with the time each song started when the "
        "station gives one. It is the station's own record, not Song History, "
        "which is what Quill Radio heard while you listened. Copy, Send to Clip "
        "Library, Song Details and Lyrics work on the highlighted song.",
    ),
    (
        "Lyrics:",
        "The words of a song the station played, from LRCLIB (lrclib.net), "
        "as plain text to arrow through and copy. A radio stream does not say "
        "where in the song it is, so the words do not follow along. Escape "
        "closes it.",
    ),
)
PREFIX_PURPOSES = (*PREFIX_PURPOSES, *LINEUP_PREFIX_PURPOSES, *_abs_help.PREFIX_PURPOSES)

#: The honest fallback for a surface the catalogue does not know. The gate
#: keeps this from being reachable from any surface in the tree; it exists so
#: a Quillin-contributed or brand-new window still answers F1 with something
#: true rather than nothing.
GENERIC_PURPOSE = (
    "A Quill Radio window. Tab moves between its controls, Escape closes it, "
    "and F1 on any control explains that control."
)

# The Progress window, titled "Progress - <app>" (transcription plan 6).
PREFIX_PURPOSES = (*PREFIX_PURPOSES, *PROGRESS_PREFIX_PURPOSES)


def purpose_for_title(title: str) -> str:
    """The purpose paragraph for a window titled *title* (never empty)."""
    exact = PURPOSES.get(title.strip())
    if exact:
        return exact
    stripped = title.strip()
    for prefix, purpose in PREFIX_PURPOSES:
        if stripped.startswith(prefix):
            return purpose
    return GENERIC_PURPOSE


def is_known_title(title: str) -> bool:
    """True when *title* resolves to an authored purpose (the gate's check)."""
    stripped = title.strip()
    if stripped in PURPOSES:
        return True
    return any(stripped.startswith(prefix) for prefix, _p in PREFIX_PURPOSES)
