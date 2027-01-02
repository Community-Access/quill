"""What every QUILL Studio window is *for* -- the F1 help's closing paragraph.

Quill Radio authored the first catalogue (:mod:`quill.core.radio.surface_help`,
2026-08-23), QUILL Cast followed (2026-08-24), and the F1 engine has been
family-wide all along -- so every Audio Studio window already answered F1, but
only with the generic sentence, which is true and useless. This module is the
Studio's half: the wx-free catalogue of surface purposes keyed by window
title, composed by :mod:`quill.ui.app_context_help` exactly as Radio's and
Cast's are.

Keyed by **window title** for the same reasons the others are: the title is
the one identity a window already announces, and it is what a person quotes
back in a bug report. One Studio quirk: the home window and the Studio wizard
deliberately share the title "QUILL Studio", so that entry speaks to
both. Titles that carry live data ("Copy Sections -- interview.mp3") resolve
by prefix.

The catalogue is **gated** (GATE-STUDIO-HELP,
``quill/tools/studio_help_audit.py``): every ``wx.Frame``/``wx.Dialog`` title
constructed in the Audio Studio UI must resolve here, so a new surface cannot
ship without saying what it is for.

Wording rules, unchanged from Radio's, so the entries stay worth reading:

* One to three sentences. The first says what the window is for; the rest say
  what somebody actually does here or the one fact that saves a support email.
* Address the listener ("your books"), never the developer.
* No key-by-key tours -- the control section below the purpose covers the
  control under focus.
"""

from __future__ import annotations

# Re-exported so the Studio's help code and tests need one import, matching
# Radio and Cast.
from quill.core.control_help import (
    compose_control_body as compose_control_body,
)
from quill.core.control_help import (
    role_usage as role_usage,
)
from quill.core.family_backup_help import family_backup_purposes
from quill.core.scribe.surface_help import SCRIBE_PREFIX_PURPOSES, SCRIBE_PURPOSES

#: Surface purposes by exact window title.
PURPOSES: dict[str, str] = {
    "Capture screen": (
        "Choose a named window for a whole-window screenshot without entering sizes. "
        "Or choose a display, full desktop, delayed active window or guided region. "
        "For a guided region, choose a source and Whole source, top, bottom, left, "
        "right or middle. Review Capture plan and guidance before starting. "
        "Exact coordinates are optional advanced settings. Review local OCR or "
        "framing afterward. AI sharing requires approval or previously enabled automatic AI."
    ),
    "Picture alternative text": (
        "Choose purpose, optional context and length. Short is the default. Type reviewed text "
        "locally or request an AI draft with a billing-enabled API key. Use Ctrl+A and Ctrl+C "
        "in a text field to copy. Each length stays with these picture bytes for this session."
    ),
    "Review temporary screenshot": (
        "Choose Discard, Keep or Retake after reviewing the temporary desktop screenshot."
    ),
    "Inspect video frame": (
        "Enter a time in seconds. Studio extracts one video frame and opens it in Inspector."
    ),
    "Screenshot Inspector": (
        "Open picture in Inspector accepts a single still. Choose Suggest alt text for reviewed "
        "descriptions or Edit a copy to crop or flatten a redaction. Open the exported file "
        "before asking questions about the edited pixels. "
        "Review the saved screenshot's file evidence, read text locally, or "
        "explicitly send it to your configured AI provider. File checks prove "
        "decode and integrity; observations do not prove privacy or visual correctness."
    ),
    "Record a demonstration": (
        "Record a screen-and-sound demonstration as one video. Choose what to record, "
        "which sounds go in -- your screen reader and microphone start left out -- the "
        "camera, the picture and the folder, then press Check. The result is read once; "
        "Start recording is available when nothing stops it. Nothing you hear changes."
    ),
    "Recording status": (
        "The recording in progress: elapsed time, the sounds being recorded, whether "
        "your screen reader is in it, dropped frames and disk space. Pause, add a "
        "marker, mute the microphone, or stop and save. Closing this window hides it; "
        "recording continues."
    ),
    "Test recording": (
        "The result of a 5-second test with your exact settings: what the check found "
        "in the file. The test file is deleted when this window closes."
    ),
    "Check camera framing": (
        "The camera is open while this window is: Studio says whether your face is in "
        "view and centred, and which way to move. Face detection runs on this computer; "
        "nothing is recorded or saved."
    ),
    "Make a YouTube video from a picture and sound": (
        "Choose a picture and a sound file, the shape of the video, and optionally a slow "
        "zoom, a sound wave and chapters from the recording's markers. The sound is used "
        "exactly as it is. The video and its YouTube title and description are saved beside "
        "the sound."
    ),
    "Ask AI questions about a video": (
        "Choose a video and the whole of it or a stretch. Studio takes frames from that "
        "stretch, lays them out as one labelled picture with the transcript if there is one, "
        "and opens a conversation about it. Nothing is sent until you approve it there."
    ),
    "Ask": (
        "A conversation about your recording setup, on whichever AI is in use: the last "
        "pre-flight check and what it measured, the last recording check, the recording "
        "running now and the book open go with every message, never a picture or sound. "
        "Type in Your message and send it with Enter, or Control+Enter if you chose that; the "
        "reply is read aloud and added to the "
        "conversation above. Quick questions holds Is my setup ready? and a few more."
    ),
    "Choose Your AI": (
        "Choose where QUILL Studio's AI comes from: QUILL's free AI, your ChatGPT plan, "
        "GitHub Copilot or your own key. The list says which is in use; Enter uses "
        "the selected one or signs in to it, and Delete signs a signed-in one out. Every "
        "picture Studio asks about goes to the one in use. Choosing here changes nothing "
        "in the other apps."
    ),
    "Sign In to Your AI": (
        "Sign in to the AI you chose. Open the Page takes you to its sign-in page; "
        "approve there, and this closes itself once you are signed in."
    ),
    "AI Usage": (
        "How much each AI you have set up has been used, one sentence each, and whose "
        "count it is. Manage Usage opens the selected one's own page."
    ),
    "Describe a Picture": (
        "Choose a picture, or a video and then the moment in it. Studio takes that one "
        "picture on this computer, fits it to the AI in use and reads the description "
        "aloud. Asking about the same picture again sends nothing."
    ),
    "Describe from Camera": (
        "The AI's description of the one picture the camera took of what you held up. "
        "It is labelled with the AI that wrote it. Save the Picture saves the picture "
        "in a folder you choose; until you do, it is kept nowhere on this computer. "
        "Copy puts the description on the clipboard."
    ),
    "Describe a Folder": (
        "Choose a folder of pictures and a prompt style. Studio counts the pictures and asks "
        "once before sending any, then describes them one at a time and opens all the "
        "descriptions in QUILL. Pictures already described are never sent again, so running "
        "the same folder again carries on where it stopped."
    ),
    "Describe Again": (
        "Choose the last picture you described, or a folder you described or one picture from "
        "it, and a prompt style. The new description is kept beside the earlier ones, so you "
        "can compare them. To use another AI, choose it in Choose Your AI first."
    ),
    "Make a picture with AI": (
        "Choose a shape and approve text-only generation with a billing-enabled API key. "
        "Arrow through Versions. Inspect opens the selected picture. Compare measures pixel "
        "differences from the first version. For source-guided changes, enter instructions and "
        "choose Revise this copy to review the recipient, picture and cost."
    ),
    "Broadcast live": (
        "Stream to an Icecast or SHOUTcast server. Fill in the server, the show and the "
        "sound quality, choose what goes into the stream (your screen reader starts left "
        "out), and whether to save a copy. Press Check; Go live is available when nothing "
        "stops it. Test the connection privately first if you like."
    ),
    "Stream a call": (
        "Set up a call (Zoom, ClubDeck) and your soundboard for the stream without a virtual "
        "cable. Say which program is which, read what will happen, and follow the steps. "
        "Studio takes each program's sound from the program, and every sound is heard once."
    ),
    "Live broadcast": (
        "The show on air: its status, the now-playing title, Mute everything public (listeners "
        "hear silence at once) and Stop broadcasting. Closing this window hides it."
    ),
    "Screen reader in the stream": (
        "Confirm putting your screen reader's speech in the stream: listeners hear everything "
        "it says while you are live."
    ),
    "Studio Mixer": (
        "Every program's sound and every sound card in one window. Programs: each "
        "program's volume, mute and the sound card it plays on, as Windows Settings does. "
        "Devices: choose the default and communications devices, and set a microphone's "
        "level and mute. Ctrl+Tab moves between the tabs."
    ),
    "Add a program's sound": (
        "Choose a program that is playing sound to add as a sound source of its own."
    ),
    "Add marker": ("Type an optional label for this moment in the recording, then press Enter."),
    "Choose the save folder": "Choose the folder where demonstrations are saved.",
    "Discard this recording": (
        "Confirm deleting the recording in progress. It cannot be recovered."
    ),
    "Recover unfinished recordings": (
        "A recording interrupted by a crash or power cut, named by what it is, when "
        "it started and how much was recorded. Finish joins, checks and saves it; "
        "Discard deletes its recorded pieces after asking; Skip leaves it for later."
    ),
    "Discard an unfinished recording": (
        "Confirm deleting an unfinished recording's pieces. They do not go to the "
        "Recycle Bin and cannot be recovered."
    ),
    "Screen reader speech": (
        "Confirm putting your screen reader's speech in the recording: everything it "
        "says while you record will be in the file."
    ),
    "Choose screenshot control": (
        "Choose a specific part of the selected window by its name or role. "
        "Search filters real accessible controls without AI. Password and offscreen "
        "items are excluded. Use control selects a screenshot area; it does not press the control."
    ),
    "Screenshot editing and evidence": (
        "Edit a copy of your screenshot. Choose a plain-language action and a named area, "
        "then Add edit. Undo and Redo preserve the original. Find text to select offers "
        "recognized text as an anchor. More options reveals specialist geometry, layers, "
        "comparison and evidence exports. Review the edited result before sharing."
    ),
    "Screenshot visual preview": (
        "An optional magnified visual preview. Use scrolling keys to inspect it. "
        "The editing window retains a text plan and object list for nonvisual review."
    ),
    "Add a spoken screenshot note": (
        "Start explicitly opens the shared microphone. Stop and recognize uses an installed "
        "offline speech model. Review and correct the words before Use reviewed note. "
        "Closing stops recording; temporary audio is deleted. No cloud upload occurs."
    ),
    "Tag Editor": (
        "Every tag this audio file can carry, over five pages: the main "
        "fields, the details, publishing credits, sort-order fields, and the "
        "cover art. Control+Tab moves between pages. Nothing is written until "
        "you press OK and then save -- this window hands the edit back, it "
        "never touches the file itself. It is the same editor QUILL Audio "
        "Studio and podHarvest both show, from the same table, so a file "
        "edited in either reads back unchanged in the other."
    ),
    "Edit chapter": (
        "This chapter's title and its exact start and end, typed rather than "
        "set by ear, plus the optional link and image a Podcasting 2.0 player "
        "can show. Moving the start moves the end of the chapter before it, "
        "so the book stays gapless; the sentence at the top tells you the "
        "range this chapter is allowed to occupy."
    ),
    # -- the windows -------------------------------------------------------------
    "QUILL Studio": (
        "The home window and the Studio wizard share this name. The home "
        "window is three big buttons -- narrate documents, build from "
        "recordings, edit a book -- above Your books, the library tree where "
        "Enter opens a book and F6 reaches the status bar. The wizard walks "
        "one of those journeys page by page; answer each page, or Skip to "
        "summary when your saved defaults already fit."
    ),
    "QUILL Studio (Safe Mode)": (
        "The home window, running in Safe Mode: AI, publishing, translation, "
        "and downloading from links politely refuse until you restart "
        "normally. Narrating, building, converting, and editing books all "
        "still work."
    ),
    # -- the dialogs -------------------------------------------------------------
    "Sleep Timer": (
        "Stop playback by itself. Turn the timer on and give it a delay in "
        "minutes, or choose to stop at the end of the current chapter "
        "instead. It fires once and then turns itself off -- arming it again "
        "is a fresh visit here."
    ),
    "Play Queue": (
        "The books lined up to play in order. Add a book, jump to the next "
        "one, remove or clear entries -- Delete on the list removes the "
        "highlighted row. The current book is marked in words, and a row "
        "whose file has moved says missing rather than failing silently."
    ),
    "Chapter Workbench": (
        "One audiobook or any recording -- a lecture, a meeting -- open for "
        "surgery: listen with the "
        "chapter-aware player, rename chapters, split at the playhead, move "
        "a start, merge, or restore the original list. Book tags are "
        "editable below the player, and chapter lists import and export in "
        "Audacity, CUE, timestamp, JSON, and CSV forms. An MP3 saves its "
        "edits in place without touching the audio; an M4B saves as a new "
        "file, losslessly."
    ),
    "Propose chapters from silences": (
        "Two knobs for the silence scan: how quiet counts as silence (dB) "
        "and how long a pause must last (seconds). ffmpeg scans the "
        "recording and proposes chapters at the silences, titled Proposed "
        "chapter -- they land in the Workbench list for review, and Restore "
        "original undoes them. Pressing the button again while it runs stops it."
    ),
    "Chapters already here": (
        "This recording already has chapters of its own. Keep mine, add "
        "proposals keeps every one of them and adds only the boundaries that "
        "are new; Replace with the proposal swaps the whole list. Cancel "
        "changes nothing, and Restore original undoes either answer."
    ),
    "ACX check": (
        "The verdict of measuring this book against Audible's ACX submission "
        "window: loudness, true peak, and noise floor, each with its limit, "
        "plus plain recommendations for anything failing. Read-only -- "
        "Escape closes it and nothing was changed."
    ),
    "Folder Podcast Feed": (
        "One folder of finished audio treated as a whole show: name it, "
        "describe it, say where the audio will live online, and give any "
        "episode its own title or description. Write feed.rss builds the "
        "feed with every episode; everything here is local files -- "
        "uploading is your server's business."
    ),
    "Publish Audiobook": (
        "Three ways to send one finished book out, each behind its own "
        "explicit button: write a podcast feed file next to it, upload it "
        "over SFTP to a saved destination (the password lives in the "
        "system's credential store, never in settings), or send it to your "
        "own Auphonic account for post-production. Nothing happens until "
        "you press the button for it."
    ),
    "Convert Audio": (
        "Convert audio files or whole folders between formats, on this "
        "machine. Build the queue, pick the output format, preset, and "
        "destination folder, and Convert runs in the background with spoken "
        "progress. The Advanced options only override what you deliberately "
        "change; untouched controls leave the preset alone."
    ),
    "Export a Document to Translated Speech": (
        "One document, spoken in other languages: pick the output format, "
        "add each target language with the voice that will read it, and "
        "choose whether your AI provider or a local LibreTranslate does the "
        "translating. Each export lands beside the source, named for its "
        "language."
    ),
    "QUILL Studio Preferences": (
        "The Studio's own window behavior: whether launch checks for "
        "updates, whether Alt+F4 tucks the window into the tray with a run "
        "still going, whether long runs speak their 25, 50, and 75 percent "
        "milestones, and what the titlebar X does. Voices and speech "
        "defaults are not here -- they live in the Speech Hub, shared with "
        "QUILL."
    ),
    "Speech Settings": (
        "Choose an engine and voice for QUILL and Studio. Press Enter on a "
        "voice to preview it. If Phonon says not downloaded, Enter lets you "
        "review the size and licence; No keeps your current voice. If it "
        "says needs AVX2, choose Piper or the system voice instead."
    ),
    "Manage Voices & Reading Aloud": (
        "Choose an engine, filter the list and press Enter on a voice. "
        "For Phonon, review the download before it starts. To stop or retry "
        "a download after closing this dialog, press Ctrl+Shift+PageUp."
    ),
    **family_backup_purposes("QUILL Studio's"),
}

# Legacy names remain discoverable for old builds and documentation.
for _title in ("QUILL Studio", "QUILL Studio (Safe Mode)", "QUILL Studio Preferences"):
    PURPOSES[_title.replace("QUILL Studio", "QUILL Audio Studio")] = PURPOSES[_title]

#: Purposes for windows whose titles carry live data, matched by prefix.
PREFIX_PURPOSES: tuple[tuple[str, str], ...] = (
    ("Alternative text — ", PURPOSES["Picture alternative text"]),
    # "Chapter Workbench: Lecture Notes" -- the title names the book it holds.
    ("Chapter Workbench:", PURPOSES["Chapter Workbench"]),
    (
        "Demonstration",
        "The demonstration was saved and checked independently. Verified means every "
        "check passed; Needs review means it plays but something may be spoiled; Failed "
        "means a stream is missing or it does not decode. Play it, open its folder, copy "
        "its path or inspect a frame.",
    ),
    (
        "Video:",
        "The video was made and checked. Play it, open its folder or copy its path. The "
        "title and description for YouTube are in the text file beside it.",
    ),
    (
        "Recovered:",
        "An interrupted recording was finished and checked. Play it, open its folder, "
        "copy its path or inspect a frame.",
    ),
    (
        "Copy Sections",
        "Mark pieces of the file you are listening to and collect them into "
        "one new file. Mark a start and an end at the playhead, preview "
        "exactly what you marked, add it to the list, and keep going -- then "
        "save the collection as a new file or onto an existing one. The "
        "original recording is never changed.",
    ),
    (
        "Help:",
        "This is the help window itself: the control you were on first, then "
        "what the window you were in is for. Escape returns you to it.",
    ),
)

#: The honest fallback for a surface the catalogue does not know. The gate
#: keeps this from being reachable from any surface in the Audio Studio tree;
#: it exists so a shared or brand-new window still answers F1 with something
#: true rather than nothing.
GENERIC_PURPOSE = (
    "A QUILL Studio window. Tab moves between its controls, Escape "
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
