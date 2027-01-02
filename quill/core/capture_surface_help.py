"""What every QUILL Capture window is *for* -- the F1 help's closing paragraph.

The same shape as every other family app's catalogue (Quill Weather's and
QUILL Transcribe's are the templates): wx-free, keyed by **window title**
because the title is what a window already announces and what a person quotes
back, and composed by :mod:`quill.ui.app_context_help` -- the focused
control's own help first, then the purpose of the window.

Gated (GATE-CAPTURE-HELP, ``quill/tools/capture_help_audit.py``): every window
title constructed in ``quill/apps/capture*.py`` and in Capture's own dialogs
under ``quill/ui/capture_*.py`` must resolve here. The shared windows Capture
opens (Microphone sound, Check camera framing, Broadcast live, the AI windows,
Global Hotkeys) are listed too, so F1 in them says what they are for *here*.

Wording: one to three sentences, to the person, no key-by-key tours.
"""

from __future__ import annotations

from quill.core.family_backup_help import family_backup_purposes

__all__ = [
    "GENERIC_PURPOSE",
    "PREFIX_PURPOSES",
    "PURPOSES",
    "is_known_title",
    "purpose_for_title",
]

#: Surface purposes by exact window title.
PURPOSES: dict[str, str] = {
    # -- the window --------------------------------------------------------------
    "QUILL Capture": (
        "QUILL Capture records your screen, the apps you choose, your screen reader and "
        "your microphone, on this computer only. What to Record chooses the sources, "
        "Mix and Rehearse sets each one's level and lets you hear it first, Recordings "
        "holds the last result, and Options what you set once; Ctrl+Tab moves between "
        "the tabs. Check tests the sources, Record starts, and Stop and save writes the "
        "file."
    ),
    # -- its own windows ---------------------------------------------------------
    "Guided Setup": (
        "Four short steps to a first recording: what to record, the apps and screen "
        "readers, the microphone, then a five-second test. Your choices apply to "
        "Capture's main window as you make them, and Close keeps them."
    ),
    "QUILL Capture Preferences": (
        "Capture's settings, by category: choose a category in the list, then Tab to "
        "its settings, or press Ctrl+F to find one by name. OK applies the changes; "
        "Cancel leaves everything as it was."
    ),
    "Capture Device Visibility": (
        "Hide a microphone or camera you never use from Capture's lists, or show it "
        "again. This changes QUILL Capture only, never Windows or other apps; OK keeps "
        "the change and Cancel leaves the lists as they were."
    ),
    "Stereo position": (
        "Place each source, or each track, between left and right in the recording. "
        "Choose whether you are moving one source or a whole track, set the position, "
        "and press OK; only the mode you chose is applied."
    ),
    # -- the shared windows Capture opens ------------------------------------------
    "Microphone sound": (
        "Shape how your microphone sounds in Capture's recordings and broadcasts: gain, "
        "rumble filter, gate, compressor and limiter. Changes are heard at once; OK "
        "keeps them and Cancel puts back what was there when this window opened."
    ),
    "Check camera framing": (
        "The camera is open while this window is: Capture says whether your face is "
        "in view and centred, and which way to move. Face detection runs on this "
        "computer; nothing is recorded or saved."
    ),
    "Broadcast live": (
        "Stream to an Icecast or SHOUTcast server. Fill in the server, the show and the "
        "sound quality, choose what goes into the stream, and whether to save a copy. "
        "Press Check; Go live is available when nothing stops it."
    ),
    "Live broadcast": (
        "The show on air: its status, the now-playing title, Mute everything public "
        "(listeners hear silence at once) and Stop broadcasting. Closing this window "
        "hides it."
    ),
    "Stream a call": (
        "Set up a call (Zoom, ClubDeck) and your soundboard for the stream without a "
        "virtual cable. Say which program is which, read what will happen, and follow "
        "the steps."
    ),
    "Global Hotkeys": (
        "The keys that work from anywhere in Windows while Capture is running, such as "
        "starting a checked setup; only this safe list can go global. Choose a command, "
        "then Assign or Clear its key, and choose OK."
    ),
    "Family News": (
        "Messages from the QUILL family about QUILL Capture: new releases, changes and "
        "notices. Read one with the arrow keys; nothing here changes your recordings."
    ),
    "Ask": (
        "A conversation with whichever AI is in use about the last recording's check: "
        "the recording mode, the check's results and which words were found go with "
        "every message, never the recording, a picture or a file path. Type in Your message and "
        "send it with Enter, or Control+Enter if you chose that; the reply is read aloud and "
        "added above."
    ),
    "Choose Your AI": (
        "Choose where QUILL Capture's AI comes from: QUILL's free AI, your ChatGPT "
        "plan or your own key. The list says which is in use; Enter uses the selected "
        "one or signs in to it."
    ),
    "Sign In to Your AI": (
        "Sign in to the AI you chose. Open the Page takes you to its sign-in page; "
        "approve there, and this closes itself once you are signed in."
    ),
    "Use My ChatGPT Subscription": (
        "Use your own ChatGPT plan for QUILL Capture's AI, including Ask About a "
        "Moment, which needs no API key on the plan."
    ),
    "Use My Own AI Key": (
        "Use QUILL Capture's AI on your own account with an AI provider. Choose the "
        "provider, paste the key it gave you, and test it; Remove the Saved Key puts "
        "you back on the free service."
    ),
    "AI Usage": (
        "How much each AI you have set up has been used, one sentence each, and whose "
        "count it is. Manage Usage opens the selected one's own page."
    ),
    "QUILL Capture User Guide": (
        "The QUILL Capture User Guide: every tab, command and choice, with what each "
        "one records. Read it with your screen reader's reading keys."
    ),
    "QUILL Capture Keyboard Reference": (
        "Every key QUILL Capture answers to, in the main window and from any program."
    ),
    "QUILL Capture Release Notes": ("What changed in each version of QUILL Capture."),
    "Check for Updates": (
        "Whether a newer signed QUILL Capture release is available, and what it brings. "
        "Nothing is downloaded until you say so."
    ),
    **family_backup_purposes("QUILL Capture's"),
}

#: Surface purposes by title prefix, for titles that carry a name.
PREFIX_PURPOSES: tuple[tuple[str, str], ...] = (
    (
        # "Check Last Recording: demo.mp4".
        "Check Last Recording",
        "Did the last recording hold what it was set up to record? Read its check: "
        "the picture and sound streams, its length and sound levels, a few moments of "
        "the picture read on this computer, and whether the words you look for appear. "
        "Ask About This Moment is the only part that can send anything, and it asks "
        "first; the recording is never changed.",
    ),
    (
        # "Effects for Microphone", "Effects for Firefox".
        "Effects for ",
        "Effects for one source, before it is mixed with the others. Compression, gate, "
        "bass cut and limiter are heard while you rehearse; equalization, de-esser, "
        "noise reduction, hum removal and loudness are applied when the recording is "
        "saved. Cancel leaves the effects exactly as they were.",
    ),
    (
        # "Windows from Firefox".
        "Windows from ",
        "Choose which of this app's windows are recorded. A window you leave out is "
        "black in the recording whenever it is in front.",
    ),
    (
        # "Assign hotkey: Start recording a checked setup".
        "Assign hotkey: ",
        "Press the key you want for this command, which then works from anywhere in "
        "Windows while Capture is running.",
    ),
    (
        "Help:",
        "This is the help window itself: the control you were on first, then what "
        "the window you were in is for. Escape returns you to it.",
    ),
)

#: The honest fallback for a surface the catalogue does not know. The gate
#: keeps it from being reachable from any window Capture builds itself.
GENERIC_PURPOSE = (
    "A QUILL Capture window. Tab moves between its controls, Escape closes it, and "
    "F1 on any control explains that control."
)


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
