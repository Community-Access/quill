"""What every Quill Converter window is *for* -- the F1 help's closing paragraph.

Quill Radio authored the first catalogue (:mod:`quill.core.radio.surface_help`,
2026-08-23), QUILL Cast followed (:mod:`quill.core.podcasts.surface_help`,
2026-08-24), and the F1 engine has been family-wide since Radio's day one --
so Quill Converter answered F1 everywhere, but always with the generic
sentence. This module is the Converter's half: the wx-free catalogue of
surface purposes keyed by window title, composed by
:mod:`quill.ui.app_context_help` exactly as its siblings' are.

Keyed by **window title** for the same reasons the siblings are: the title is
the one identity a window already announces, and it is what a person quotes
back in a bug report. The Converter is three modules --
``quill/apps/converter.py`` (the window), ``converter_menu.py`` (the menu bar)
and ``converter_actions.py`` (what the commands do) -- plus its own windows in
``quill/ui/converter_dialogs.py``. The catalogue covers the main window, the
two shared conversion surfaces it opens, its own windows (Custom Effects, and
the read-only report window under three titles: File Properties, Conversion
Report and Keyboard Shortcuts), and the help window itself.

The catalogue is **gated** (GATE-CONVERTER-HELP,
``quill/tools/converter_help_audit.py``): every ``wx.Frame``/``wx.Dialog``
title constructed in ``quill/apps/converter.py`` must resolve here, so a new
surface cannot ship without saying what it is for.

Wording rules, unchanged from Radio's, so the entries stay worth reading:

* One to three sentences. The first says what the window is for; the rest say
  what somebody actually does here or the one fact that saves a support email.
* Address the listener ("your files"), never the developer.
* No key-by-key tours -- the control section below the purpose covers the
  control under focus, and the app's menus advertise their own keys.
"""

from __future__ import annotations

from quill.core.family_backup_help import family_backup_purposes
from quill.core.scribe.surface_help import SCRIBE_PREFIX_PURPOSES, SCRIBE_PURPOSES

#: Surface purposes by exact window title.
PURPOSES: dict[str, str] = {
    "Show and Hide Key": (
        "Choose one key that shows and hides Quill Converter from any program. Type it, "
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
    "Tag Editor": (
        "Every tag of one MP3, M4A, M4B or MP4 file, over five pages -- title, "
        "artist and album, the people, the dates and numbers, sorting, and the "
        "cover art. Control+Tab moves between pages. OK writes the tags into "
        "the file; the sound itself is not touched."
    ),
    "Chapter Workbench": (
        "Edit the chapters of an MP3, M4B or M4A: hear it, then add, rename, "
        "move, split and merge chapters at the playhead, find them at the "
        "pauses, or import and export a chapter list. Save writes them into "
        "the file itself, and every later conversion carries them."
    ),
    "Quill Converter": (
        "Convert audio and video between formats: sound to sound, video to "
        "sound, or video to video. Queue your files or folders, choose a "
        "format, a preset and any effects -- Preview lets you hear fifteen "
        "seconds of the result first -- and Convert. Everything runs on this "
        "computer, your originals are never touched, and a file already in "
        "the output folder is numbered around, never overwritten."
    ),
    "Process with Auphonic": (
        "Send the queue's sound files to your own Auphonic account to be "
        "post-produced online, then save the results here. A video is sent "
        "whole, picture and sound, as a separate production. Choose separate "
        "productions or one multitrack production, check your account to load "
        "your presets, and pick the processing, the output format and its bitrate. Nothing "
        "is uploaded until you confirm on the next page."
    ),
    "Send to Auphonic?": (
        "The last look before anything leaves this computer: every file to be "
        "uploaded and every file left out, each video's size and the credit it "
        "uses, the preset and processing, and where "
        "the results will be saved. Upload and Process sends them using your "
        "Auphonic credits; Cancel sends nothing."
    ),
    "Auphonic Work Waiting": (
        "Productions Auphonic accepted whose results have not been saved yet, "
        "remembered on this computer without contacting Auphonic. Resume waits "
        "for them and saves the results; Dismiss forgets one here, and it stays "
        "in your Auphonic account."
    ),
    "Tags, Cover and Chapter Marks": (
        "What your Auphonic productions carry besides their sound: programme "
        "information (an author, a series or album, a short and a long description, "
        "an episode number and a website), a JPEG or PNG cover image uploaded with "
        "each production, and, for one production, its chapter marks typed one a "
        "line. The programme information is kept for this submission only, never in "
        "a preset. OK keeps them for this submission; nothing is sent from here."
    ),
    "More Auphonic Options": (
        "Custom processing's own values -- loudness target, peak limit, leveling, "
        "filtering and noise reduction -- used when Processing is set to Custom, "
        "plus a second output format, captions with a transcript and, for a "
        "multitrack production, every processed track as separate files. OK keeps "
        "them for this submission; nothing is sent from here."
    ),
    "Multitrack Tracks": (
        "The tracks of one Auphonic multitrack production, in the order they are "
        "sent. Move them up and down, rename or remove them, add files, and open "
        "Track Settings for the selected tracks or Final Mix Settings for the whole "
        "mix. The summary at the bottom says in plain words what will be sent. OK "
        "keeps the work for this submission; nothing is sent from here."
    ),
    "Track Settings": (
        "How the selected tracks are mixed: role, gain, compression, leveler, "
        "filtering, noise, breath, hum, loop and trim, pan, speech or music and "
        "start offset, including whether to keep it when syncing. With several tracks "
        "selected the first one's values are shown, and only the settings you change "
        "are applied to all of them. Nothing is sent from here."
    ),
    "Final Mix Settings": (
        "What belongs to the whole multitrack mix: loudness normalization, how "
        "loudness is measured, the target, the peak limit, dual mono and whether the "
        "tracks already start together. Nothing is sent from here."
    ),
    "Auphonic Presets and Fields": (
        "Change your Auphonic preset's settings one at a time instead of replacing "
        "them all: for each field, use the preset's value, set your own, or turn it "
        "off, and every other field stays the preset's. Read Preset Settings shows "
        "what the preset says, Apply Multitrack Preset matches saved track names to "
        "your tracks, Save as Preset writes your choices to your account after asking, "
        "and Audition hears the first three minutes. Opening this sends nothing."
    ),
    "Save as Auphonic Preset": (
        "Name the preset and choose a new one or an update of the preset you read. "
        "Continue shows exactly what would be stored and asks before anything is "
        "written to your Auphonic account; Cancel saves nothing."
    ),
    "Save Preset to Auphonic?": (
        "The last look before a preset is written to your Auphonic account: its name, "
        "what it will hold and what it never holds. Save to Account writes it; Cancel "
        "saves nothing. Quill never deletes a preset."
    ),
    "Use Studio Voice (Beta)?": (
        "Asked when you set the voice filtering method to Studio Voice, which is "
        "still a beta at Auphonic: what it does to a voice, that it uses your "
        "account's credit like any production, and that its price could not be "
        "confirmed here. Use Studio Voice takes it; Cancel, the default, leaves the "
        "field as it was. Nothing is sent from here."
    ),
    "Audition with Auphonic?": (
        "The consent for an audition, which is a separate production that uses "
        "Auphonic credit: the first three minutes of each track are cut on this "
        "computer, uploaded and processed with your settings. Upload Samples and "
        "Audition starts it; Cancel sends nothing."
    ),
    "Split Selected Track Channels": (
        "Split the selected single-stream multichannel audio into separate mono WAV files. "
        "A new local folder keeps the source safe. Stop cancels incomplete work. Add Files "
        "to Mix adds each channel to the track list without removing the original."
    ),
    "Preview Selected Tracks": (
        "Hear up to fifteen seconds of the selected tracks only, with a local approximation "
        "of their gain and pan. Nothing is uploaded or saved. Play and Stop control the sample. "
        "It does not reproduce Auphonic, sync, ducking or final mix loudness."
    ),
    "Auphonic Audition": (
        "Watch an audition prepare, upload, process and download, then press Play to "
        "hear the result and Stop to stop it. Return to Settings closes this and "
        "deletes the temporary sound; it does not send the full production."
    ),
    "Auphonic Production History": (
        "Every production Quill Converter sent to Auphonic, newest first, kept on "
        "this computer: its status, its files and where its results went. Refresh "
        "from Auphonic brings the statuses up to date, Download Again fetches the "
        "results once more without replacing a file, and Remove from List forgets "
        "one here only."
    ),
    "Auphonic Account": (
        "Whether an Auphonic token is stored on this computer, and on Check "
        "Account, who the account is, the credits left and the plan. Sign In "
        "stores a token only after Auphonic accepts it; Sign Out removes it, for "
        "the Audio Studio too. Nothing is uploaded from here."
    ),
    "Convert Audio": (
        "The full conversion dialog, seeded with your queue: every format the "
        "main window offers, video included, plus exact settings -- bit rate, "
        "sample rate, channels, loudness -- and what to do when an output file "
        "already exists. It converts with its own settings, so the main "
        "window's effects do not apply here; anything you leave alone keeps "
        "the preset's answer."
    ),
    "Convert from URL": (
        "Paste a web link -- YouTube and many other sites -- and its audio "
        "is downloaded and handed to the converter. The page's best audio "
        "stream is fetched and nothing else about the page is kept; only "
        "download what you have the right to use. A playlist or a channel "
        "link asks how much of it to take. Unavailable in Safe Mode."
    ),
    "Download a Playlist or Channel": (
        "The link is a playlist or a YouTube channel. Choose how much of it to "
        "download -- the whole playlist or the first few, a channel's newest "
        "videos, Shorts or live streams, from any date or only recent ones. "
        "Every video's audio joins the queue in order, tagged as one album, "
        "and pasting the same link later fetches only what is new."
    ),
    "Custom Effects": (
        "Every effect on one page, starting from the effect recipe you had "
        "chosen: cleanup, tone, leveling, a loudness target, gain, speed, "
        "fades, and keeping only part of each file. OK makes these your "
        "Custom effects for the next conversion and for Preview; Cancel "
        "changes nothing."
    ),
    "File Properties": (
        "What is inside the file you highlighted, in plain words: its length "
        "and size, its tags, each video, audio and subtitle track, whether it "
        "has cover art, and its chapters. It is read-only, and Copy All puts "
        "it on the clipboard."
    ),
    "Conversion Report": (
        "Your last conversion, file by file: the settings used, where the files "
        "went, what converted, and why anything failed -- in plain words, then "
        "FFmpeg's own message. Copy All puts it on the clipboard, ready to "
        "paste into an email to support."
    ),
    "Keyboard Shortcuts": (
        "Every key in Quill Converter, grouped by menu, in one read-only list "
        "you can arrow through or copy. It is a reference; nothing here "
        "changes a key."
    ),
    "Ask": (
        "A conversation about your queued files, on whichever AI is in use: each "
        "file's details as File Properties gives them, by name and never its folder, "
        "the Convert to choice and the last conversion's report go with every "
        "message. The AI never hears the sound itself. Type in Your message and send it with "
        "Enter, or Control+Enter if you chose that; the reply is read aloud and added to the "
        "conversation above. Quick "
        "questions holds Will this play in my car?, Make this smaller without losing "
        "much, and a few more."
    ),
    "Will This Play on My Device?": (
        "First, type the device you mean, such as an iPhone, a car stereo or an Echo, "
        "or leave it empty for the usual ones; Cancel sends nothing. Then the AI's "
        "answer, from the queued files' details only: for each kind of file, yes or "
        "no and why, and what to choose in Convert to when it will not play. Copy puts "
        "the answer on the clipboard."
    ),
    "Choose Your AI": (
        "Choose where Quill Converter's AI comes from: QUILL's free AI, your ChatGPT "
        "plan, GitHub Copilot or your own key. Quill Converter signs in on its "
        "own, as QUILL Converter. The list says which is in use; Enter uses the "
        "selected one or signs in to it, and Delete signs a signed-in one out."
    ),
    "Sign In to Your AI": (
        "Sign in to the AI you chose. Open the Page takes you to its sign-in page; "
        "approve there, and this closes itself once you are signed in."
    ),
    "AI Usage": (
        "How much each AI you have set up has been used, one sentence each, and whose "
        "count it is. Manage Usage opens the selected one's own page."
    ),
    **family_backup_purposes("Quill Converter's"),
}

#: Purposes for windows whose titles carry live data, matched by prefix.
PREFIX_PURPOSES: tuple[tuple[str, str], ...] = (
    (
        "Help:",
        "This is the help window itself: the control you were on first, then "
        "what the window you were in is for. Escape returns you to it.",
    ),
    # "Chapter Workbench: Lecture Notes" -- the title names the book it holds.
    (
        "Compare pictures —",
        "Compare source and encoded frames, read their properties, or save a copy.",
    ),
    ("Alternative text —", "Review local text for this picture or approve one paid request."),
    (
        "Revise this copy with AI",
        "Review one non-sensitive frame edit, compare the candidate, or save a new PNG.",
    ),
    ("Review safe picture copy", "Review the selected pixels and approve optional descriptions."),
    ("Chapter Workbench:", PURPOSES["Chapter Workbench"]),
)

#: The honest fallback for a surface the catalogue does not know. The gate
#: keeps this from being reachable from any surface the Converter builds; it
#: exists so a shared or brand-new window still answers F1 with something
#: true rather than nothing.
GENERIC_PURPOSE = (
    "A Quill Converter window. Tab moves between its controls, Escape closes "
    "it, and F1 on any control explains that control."
)


# The Scribe for Documents windows, the same in every app (PRD 12).
PURPOSES.update(SCRIBE_PURPOSES)
PREFIX_PURPOSES = (*PREFIX_PURPOSES, *SCRIBE_PREFIX_PURPOSES)


#: Said after the main window's purpose only while File > Preferences >
#: Auphonic (beta) is checked: with it off, F1 does not mention Auphonic.
AUPHONIC_EXCEPTION = (
    " The one exception is Process with Auphonic, which uploads only after you confirm."
)


def purpose_for_title(title: str, *, auphonic: bool = False) -> str:
    """The purpose paragraph for a window titled *title* (never empty).

    *auphonic* is whether Auphonic (beta) is on; only the main window's
    paragraph changes with it.
    """
    stripped = title.strip()
    exact = PURPOSES.get(stripped)
    if exact:
        return exact + AUPHONIC_EXCEPTION if auphonic and stripped == "Quill Converter" else exact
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
