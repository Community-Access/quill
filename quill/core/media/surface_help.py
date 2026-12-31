"""What every QUILL Player window is *for* -- F1's closing paragraph.

Quill Radio authored the first catalogue (:mod:`quill.core.radio.surface_help`,
2026-08-23) and QUILL Cast the second (:mod:`quill.core.podcasts.surface_help`,
2026-08-24); the F1 engine has been family-wide since the first day, so the
Media Player answered F1 everywhere -- but with the generic sentence for every
surface, which is true and useless. This module is the Media Player's half:
the wx-free catalogue of surface purposes keyed by window title, composed by
:mod:`quill.ui.app_context_help` exactly as the other two are.

Keyed by **window title** for the same reasons the others are: the title is
the one identity a window already announces, and it is what a person quotes
back in a bug report.

The catalogue is **gated** (GATE-PLAYER-HELP,
``quill/tools/player_help_audit.py``): every ``wx.Frame``/``wx.Dialog`` title
constructed in the media UI must resolve here, so a new surface cannot ship
without saying what it is for.

Wording rules, unchanged from Radio's, so the entries stay worth reading:

* One to three sentences. The first says what the window is for; the rest say
  what somebody actually does here or the one fact that saves a support email.
* Address the listener ("your book"), never the developer.
* No key-by-key tours -- the control section below the purpose covers the
  control under focus.
"""

from __future__ import annotations

from quill.core.audiobookshelf import help_text as _abs_help

# Re-exported so the Media Player's help code and tests need one import,
# matching Radio and Cast.
from quill.core.control_help import (
    compose_control_body as compose_control_body,
)
from quill.core.control_help import (
    role_usage as role_usage,
)
from quill.core.mastodon.help_text import PURPOSES as _MASTODON_PURPOSES

#: Surface purposes by exact window title.
PURPOSES: dict[str, str] = {
    "Add to Playlist": (
        "Make a new local M3U8 from the Explorer selection, or copy an existing "
        "local playlist first. Both choices require a new destination. Existing "
        "playlists, audio and the current queue stay as they are."
    ),
    "Preparing Explorer selection": (
        "Player checks local audio without changing playback. Cancel leaves the playlist unchanged."
    ),
    "Relocate Missing Tracks": (
        "Select one missing reference or map a moved folder. Nothing is changed until "
        "you review the paths and confirm."
    ),
    "Choose Missing Track": ("Choose the exact reference you want to locate, not just its title."),
    "Original Folder Root": (
        "Enter the old folder root. It is used as a path prefix and is never searched."
    ),
    "Review Track Relocation": (
        "Read original and proposed track paths before applying changes. Unmatched files "
        "stay listed and original playlist files stay unchanged until you save separately. "
        "Remembered files require a matching content identity."
    ),
    "Play Checked Chapters": (
        "Open with Ctrl+Alt+Shift+F5. Choose any chapters of a local audio file, then "
        "finish your current chapter "
        "or play the checked chapters from the first. The listening plan ends after "
        "the final checked chapter and does not change the audio."
    ),
    "Move to Position": (
        "Move the selected row to the top, bottom, or a numbered position. "
        "Escape leaves the order unchanged."
    ),
    "Show and Hide Key": (
        "Choose one key that shows and hides the player from any program. Type it, "
        "for example with Ctrl, Alt and Shift held, or leave the box empty for "
        "no key. A key another QuillVille app already uses is refused, and you "
        "are told whose it is."
    ),
    "Find a Setting or Command": (
        "Every menu command in this app, searchable by name. Type part of a "
        "name; Down moves into the matches; Enter does the highlighted one, exactly "
        "as choosing it from its menu would. An option says whether it is on, and "
        "doing it switches it and says the new state."
    ),
    # -- the windows -------------------------------------------------------------
    "QUILL Player": (
        "The main window. Focus starts on the Deck, which is the player: its "
        "name is what is playing and its value is where you are, and the Winamp "
        "keys run it -- X play, C pause, V stop, Z and B the previous and next "
        "track, Left and Right to seek, Up and Down for the volume. Tab goes to "
        "the Playlist, then the transport buttons, then three pages -- Chapters, "
        "Bookmarks, and the Audio equalizer. Open a file, a folder, a web "
        "address, a DAISY book, or a free LibriVox title; your place is saved "
        "as you listen, so a book resumes where you left it. Preferences > Startup "
        "chooses whether the last local session opens paused, plays, or starts fresh. Nothing here "
        "needs an account, and playback stays on this computer."
    ),
    "Classic Playlist": (
        "An independent Classic playlist editor. Arrows navigate, Enter plays, "
        "and F1 opens its searchable command guide. Ctrl+F4 returns to the Deck."
    ),
    "Classic Equalizer": (
        "A keyboard-only equalizer. The band and boost keys adjust the real sound "
        "settings; F1 lists them, S opens presets and Escape closes this window."
    ),
    "Classic Keyboard Guide": (
        "Search the keys for the current window or show every classic context. "
        "Arrow through matching actions. Close returns to the window you came from."
    ),
    "Classic Bookmarks": (
        "Choose an existing bookmark, then jump to it without expanding normal layout."
    ),
    "Equalizer Presets": ("Choose a preset for the active Player equalizer."),
    "Add Location": ("Add an HTTPS address to the current playlist without starting playback."),
    "Audio Output Recovery": (
        "Choose what Player does if your selected audio output is unavailable. "
        "Pause keeps your place, Wait tries the same device when it returns, and "
        "System Default permits a different output. Press Play yourself to continue."
    ),
    "Mark Tracks": (
        "Choose non-adjacent playlist tracks with Space, review the checked summary, "
        "then choose an action. Filter changes visibility, not marks. Apply carries out "
        "the explicit action; Cancel changes nothing. Files are never deleted."
    ),
    "Set as Default Media Player": (
        "Open Windows Default apps to select QUILL Player for supported media types. "
        "Windows, not Player, changes your choice. The installed app must be registered."
    ),
    "Closing QUILL Player": (
        "What closing the window should do while something is playing: exit, "
        "saving your place, or keep playing with QUILL Player tucked into the "
        "system tray. Cancel leaves everything as it was. Don't ask me again "
        "remembers your answer, and Preferences > General can set it back to asking."
    ),
    "Open Location": (
        "Play a file or a stream from the web. Type or paste its address, "
        "which must start with https; an https link on the clipboard is "
        "already in the box, so Enter plays it. Nothing is downloaded or saved."
    ),
    "File Info": (
        "What is playing, as text you can review line by line and copy: the "
        "title, position and length, the file's name, folder, kind and size, "
        "its title, artist and album tags, its chapters and the effects in use. "
        "Copy puts it all on the clipboard. It changes nothing."
    ),
    "Winamp Keys": (
        "Every key QUILL Player answers, one to a line, made from the key map "
        "itself so it is always current. Review it with the arrow keys; Copy "
        "puts the list on the clipboard."
    ),
    "Mini Player": (
        "A small always-on-top window carrying just the transport -- "
        "Play/Pause and the chapter moves -- so the book stays in reach "
        "while you work somewhere else. It drives the same playback session "
        "as the main window; there is no second audio stream, and closing "
        "it stops nothing."
    ),
    # -- the AI windows (codex.md 10E.8) ------------------------------------------
    "Ask": (
        "A conversation about the book you are listening to, on whichever AI is in "
        "use: the book's title, the chapter, your place in it and the list of chapters "
        "go with every message, and the audio never does. Type in Your message and send it with "
        "Enter, or Control+Enter if you chose that; the reply is read aloud and added to the "
        "conversation above. "
        "Quick questions holds Remind me who this character is and a few more."
    ),
    "Chapter Summary": (
        "The AI's summary of the chapter you are in, in a sentence or two, made from "
        "the book's own text or a short transcript made on this computer. Copy puts "
        "it on the clipboard; asking again for the same chapter gives the same answer "
        "without sending anything."
    ),
    "Recap": (
        "The AI's reminder of what was happening up to your place in the book, with "
        "nothing from further on. It is made from the book's own text or a transcript "
        "of at most five minutes, made on this computer. Copy puts it on the clipboard."
    ),
    "Choose Your AI": (
        "Choose where QUILL Player's AI comes from: QUILL's free AI, your ChatGPT "
        "plan, GitHub Copilot, Codex or your own key. The player signs in on its own, as "
        "QUILL Media Player. The list says which is in use; Enter uses the selected one "
        "or signs in to it, and Delete signs a signed-in one out."
    ),
    "Sign In to Your AI": (
        "Sign in to the AI you chose. Open the Page takes you to its sign-in page; "
        "approve there, and this closes itself once you are signed in."
    ),
    "AI Usage": (
        "How much each AI you have set up has been used, one sentence each, and whose "
        "count it is. Manage Usage opens the selected one's own page."
    ),
    # -- the dialogs -------------------------------------------------------------
    "Go to Position": (
        "Jump to an exact place in the open file. The first line says how "
        "long the file is and where you are now. Give it hours, minutes "
        "and seconds, or type a single timecode such as 1:23:45 -- a typed "
        "timecode wins over the three fields -- or an amount from where you "
        "are, such as +5:00 or -30. A position beyond the end is moved back "
        "to the end and announced, never refused."
    ),
    "Jump By": (
        "Move by an amount from where you are, rather than to a time: +5:00 "
        "goes five minutes on, -30 thirty seconds back, and back 2:30 or "
        "forward 1:00:00 work too. Alt+J repeats the last jump without asking."
    ),
    "Plugin Chain": (
        "The VST3 plugins your sound plays through, top to bottom in the order "
        "it reaches them. Use plugins turns them on or off; Add, Remove, Move Up "
        "and Move Down edit the chain; Bypass lets the sound pass one by; "
        "Settings opens its settings as ordinary controls. A plugin that stops "
        "working is set aside and Player plays on without it."
    ),
    "Get Plugins": (
        "Free plugins for QUILL Player, each with what it does. Download and "
        "Install fetches one from its author when its licence allows, after "
        "asking; Open Download Page opens the author's page for the rest; Add a "
        "Plugin I Downloaded installs one you fetched yourself."
    ),
    "Play History": (
        "The last 50 items you played, newest first, each with when it last "
        "played. Enter, or Play, opens the item again at the place it was "
        "left; Delete, or Remove, takes one row off, and Clear History empties "
        "the list. A file that has moved or been deleted is said, not skipped."
    ),
    "Sleep Timer": (
        "When playback pauses on its own: after a number of minutes, at the end "
        "of this chapter (an item with chapters only) or at the end of this "
        "track. It fades out first, so you are not woken by a sudden stop, and "
        "keeps your place. Custom minutes takes any number from 1 to 720."
    ),
    "Book Library": (
        "Search LibriVox, the free public-domain audiobook catalog, and "
        "choose a book. Type a title, press Search, pick a result, and Play "
        "streams the book's sections here in order. No account is involved "
        "and nothing is saved to disk."
    ),
    "Player Information": (
        "What is playing, as one read-only report: title, position, chapter "
        "and the engine behind it. Arrow through it as many times as you "
        "like at your own pace -- reviewing it never touches playback -- "
        "and Copy takes the whole report to the clipboard."
    ),
    "Jump to File": (
        "Type any part of a track's title and the first track that matches "
        "starts playing. It searches the Playlist, nothing on disk."
    ),
    "Add Bookmark": (
        "A note to keep with the bookmark being added at the current "
        "position. The note is what the Bookmarks list shows for this "
        "bookmark, and what is read aloud when playback reaches it again."
    ),
    "Edit Bookmark": (
        "Change the note on the highlighted bookmark. Only the words "
        "change -- the bookmark keeps its position."
    ),
    "Quick Actions": (
        "Decide what pressing Enter on a row does, and the order of the "
        "row's right-click menu. The first action in each list is the "
        "default and the whole list is rearranged by position -- Move Up, "
        "Move Down, Make Default -- never by checkbox. Cancel leaves every "
        "list as it was."
    ),
    "Choose Columns": (
        "Decide what a row of the chosen list says, and in what order. A "
        "row is read out one column at a time, so hiding a column removes "
        "it from every spoken row, and the preview line reads exactly what "
        "one row will say. Cancel leaves every list as it was."
    ),
}

#: Purposes for windows whose titles carry live data, matched by prefix.
PREFIX_PURPOSES: tuple[tuple[str, str], ...] = (
    (
        "Choose audio from",
        "Choose a specific playlist in the folder or use its audio files in natural order. "
        "The choices are separate, and Cancel changes nothing.",
    ),
    (
        "Help:",
        "This is the help window itself: the control you were on first, then "
        "what the window you were in is for. Escape returns you to it.",
    ),
    (
        "Lyrics:",
        "The words of the song that is playing, from LRCLIB (lrclib.net), as "
        "text to arrow through and copy. When the words are timed, Current "
        "line shows the line being sung and Follow playback keeps the cursor "
        "on it; nothing is spoken unless you press Say Current Line. Escape "
        "closes it.",
    ),
)

#: The honest fallback for a surface the catalogue does not know. The gate
#: keeps this from being reachable from any surface in the media tree; it
#: exists so a brand-new window still answers F1 with something true rather
#: than nothing.
GENERIC_PURPOSE: str = (
    "A QUILL Player window. Tab moves between its controls, Escape "
    "closes it, and F1 on any control explains that control."
)


# Audiobookshelf: the windows Quill Radio opens too (core/audiobookshelf/help_text).
PURPOSES.update(_abs_help.PURPOSES)
# Post What's Playing to Mastodon opens these.
PURPOSES.update(_MASTODON_PURPOSES)
PREFIX_PURPOSES = (*PREFIX_PURPOSES, *_abs_help.PREFIX_PURPOSES)


def purpose_for_title(title: str) -> str:
    """The purpose paragraph for a window titled *title* (never empty)."""
    stripped = title.strip()
    exact = PURPOSES.get(stripped)
    if exact:
        return exact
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
