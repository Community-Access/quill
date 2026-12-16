"""What every QUILL Player window is *for* -- F1's opening paragraph.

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

# Re-exported so the Media Player's help code and tests need one import,
# matching Radio and Cast.
from quill.core.control_help import (
    compose_control_body as compose_control_body,
)
from quill.core.control_help import (
    role_usage as role_usage,
)
from quill.core.scribe.surface_help import SCRIBE_PREFIX_PURPOSES, SCRIBE_PURPOSES

#: Surface purposes by exact window title.
PURPOSES: dict[str, str] = {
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
        "keys run it -- X play, C pause, V stop, Shift+V fade then stop, "
        "Z and B the previous and next "
        "track, Left and Right to seek, Up and Down for the volume. Tab goes to "
        "the Playlist, Up Next, the transport buttons, then three pages -- Chapters, "
        "Bookmarks, and the Audio equalizer. Open a file, a folder, a web "
        "address, a DAISY book, or a free LibriVox title. Books resume where "
        "you stopped. Short songs start at the beginning. File > Preferences "
        "lets you set the length that counts as a book. Sound offers quick speeds, "
        "pitch on supported engines and Remember for speed and volume. "
        "Use Audio Track to choose described audio. "
        "Alt+G edits effects. Alt+3 reports the saved choices. Sound also "
        "offers ReplayGain, Gapless Audio and an optional Crossfade between local "
        "songs. The sleep timer fades "
        "before pausing. Nothing here "
        "needs an account, and playback stays on this computer. Press F1 again "
        "for the keyboard reference."
    ),
    "Find Plugin Tracks": "Enter search words for the selected plugin. Leave blank to browse.",
    "Plugin Tracks": (
        "Choose a track with the arrows. Enter reviews its address or playlist row. "
        "Only Yes starts playback. Escape cancels."
    ),
    "Play Plugin Track": "Check the address or file. No cancels. Yes starts playback.",
    "Share Now Playing": "Set up a Mastodon account in QUILL to share your current track.",
    "Include the Episode Link": (
        "Choose Yes for a public episode link, No to share words alone or Cancel to stop."
    ),
    "Post to Mastodon": (
        "Edit your draft. Check the account and audience. Send posts the text. "
        "Escape cancels without sharing."
    ),
    "Player Effects": (
        "Choose an effect and press Add. Use Alt+U and Alt+D to move the selected "
        "effect up or down. Enter opens Settings. Delete removes an effect. "
        "Choose who the effects are for before you save. Escape cancels the preview. "
        "Alt+J in Player opens Plugins. Plugin settings apply wherever you use that plugin."
    ),
    "Effect Settings": "Choose a value. Enter applies it. Escape keeps the old setting.",
    "Save Effect Preset": "Name your effects. Use Save in Player Effects to keep the new preset.",
    "Saved Effect Preset": "Find a preset for this item. Escape leaves the sound alone.",
    "Open Location": (
        "Play a file or a stream from the web. Type or paste its address, "
        "which must start with https; an https link on the clipboard is "
        "already in the box. Enter plays it. Player asks before sending a feed "
        "or station to another app. The local library skips temporary links."
    ),
    "Player Library": (
        "Use Up and Down to choose an item, then Enter to play. In Playlists, Ctrl+N "
        "names the list, F2 renames and Delete removes it. In other lists, Q queues "
        "your selection and Shift+Q puts it first. Escape returns to Player."
    ),
    "Playlists": (
        "Enter plays a saved Playlist in its own order. Ctrl+N saves the current Playlist "
        "under a new name. F2 renames it and Delete removes the selected name. "
        "Changes to the active Playlist save automatically."
    ),
    "New Playlist": "Type a unique name to keep this Playlist. Enter saves it. Escape cancels.",
    "Rename Playlist": "Type a new name. The items and their play order will stay the same.",
    "Delete Playlist": "Remove this name and its list. The files will stay on disk.",
    "Recently Played": (
        "Choose an item you opened recently. Enter plays, Q queues and Shift+Q plays next."
    ),
    "In Progress": "Enter resumes a book. Q queues it at its saved place. Shift+Q puts it first.",
    "Favourites": "Enter plays. Q queues. Shift+Q puts the chosen favourite first in Up Next.",
    "Folders": "Enter opens a folder as a book. Q queues its files and Shift+Q puts them first.",
    "Clear Recently Played": "Clear recent items only. Positions, playlists and favourites stay.",
    "Open in Cast": (
        "Choose Yes to open a subscription list in Cast or copy a feed address for Ctrl+N."
    ),
    "Open in Radio": (
        "Choose Yes to open a station list in Radio or copy a link for Add Custom Station. "
        "Choose No to keep the item in Player."
    ),
    "Audio Track": (
        "Use the arrows to choose a language, title or described audio track. "
        "Enter remembers it for this local file. Automatic forgets the choice. "
        "Escape leaves the track alone."
    ),
    "Make Clip": (
        "Name a new file with the same extension. Existing files stay unchanged. "
        "In the Deck, use brackets to mark a range and P to preview it."
    ),
    "Clips": (
        "Up and Down choose a clip. Enter previews. F2 renames. Delete removes the saved range "
        "after confirmation. Renaming and deleting leave audio files alone."
    ),
    "Rename Clip": "Type a new name for the list, then press Enter. Escape cancels.",
    "Delete Clip": "Yes removes only this marker pair. No keeps the clip.",
    "Rename Chapter": "Type a chapter name, then Enter. Ctrl+S on Chapters saves it.",
    "Open Timed Transcript": "Choose a local VTT, SRT or JSON transcript with times.",
    "Preview Suggested Chapters": (
        "Choose Yes to try these chapter breaks. Enter previews, F2 renames and Ctrl+Z "
        "returns to your own list. Only Save Chapters writes changes."
    ),
    "Save Chapter Changes": (
        "Choose Yes to save all changed chapters or No to discard them. Cancel keeps Player open."
    ),
    "Chapter Save Results": "Review files that could not be saved. The edits are still in Player.",
    "Edit Player Tags": (
        "Check Apply to all selected beside a field to change it for a batch. "
        "A checked blank field clears that tag. Save writes your edits. Escape cancels."
    ),
    "Tag Results": "Review files that could not be updated. Copy saves the list to the clipboard.",
    "Clear Tags": "Choose Yes to clear only the listed tags. No returns to the editor.",
    "Keep Edited Copy": "Player kept the edited file separately. Your original was left alone.",
    "File Info": (
        "What is playing, as text you can review line by line and copy: the "
        "title, position and length, the file's name, folder, kind and size, "
        "its title, artist and album tags, its chapters and the effects in use. "
        "Copy puts it all on the clipboard. Edit Tags opens the fields for a local recording."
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
        "go with every message, and the audio never does. Type in Your message and "
        "press Enter; the reply is read aloud and added to the conversation above. "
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
        "Jump to an exact place in the open file. Give it hours, minutes "
        "and seconds, or type a single timecode such as 1:23:45 -- a typed "
        "timecode wins over the three fields. A position beyond the end is "
        "moved back to the end and announced, never refused."
    ),
    "Book Library": (
        "Search LibriVox, the free public-domain audiobook catalog, and "
        "choose a book. Type a title, press Search, pick a result, and Play "
        "streams the book's sections here in order. No account is involved "
        "and nothing is saved to disk."
    ),
    "Move To": (
        "Move the selected Playlist or Up Next item to another place. Type a "
        "number, top, last, or part of a title -- after storm, before storm -- "
        "and the matching places are listed below. Enter moves it to the first; "
        "Down goes into the list to choose another. Ctrl+Z puts it back."
    ),
    "Player Information": (
        "What is playing, as one read-only report: title, position, chapter "
        "and the engine behind it. Arrow through it as many times as you "
        "like at your own pace -- reviewing it never touches playback -- "
        "and Copy takes the whole report to the clipboard."
    ),
    "Voice Command": (
        "Say or type one natural command -- 'skip back thirty', 'next "
        "chapter', 'go to 1:20:00', 'bookmark this', 'sleep in twenty' -- "
        "and OK carries it out. The same grammar answers the hands-free "
        "Listen for a Command toggle; this field is the way to use it "
        "without a microphone."
    ),
    "Jump to File": (
        "Type part of a title or a row number to narrow the Playlist. "
        "Enter plays the first match. Use Down to review matches and Enter "
        "to play one, or Escape to leave playback unchanged."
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
        "Help:",
        "This is the help window itself: the purpose of the window you were "
        "in, then the control you were on. Escape returns you to it.",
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


# The Scribe for Documents windows, the same in every app (PRD 12).
PURPOSES.update(SCRIBE_PURPOSES)
PREFIX_PURPOSES = (*PREFIX_PURPOSES, *SCRIBE_PREFIX_PURPOSES)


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
