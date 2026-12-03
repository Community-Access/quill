"""What every Quill Converter window is *for* -- the F1 help's opening paragraph.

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

from quill.core.scribe.surface_help import SCRIBE_PREFIX_PURPOSES, SCRIBE_PURPOSES

#: Surface purposes by exact window title.
PURPOSES: dict[str, str] = {
    "Choose an image": (
        "Choose one image on this computer to convert. The original is never replaced."
    ),
    "Choose documents": (
        "Choose one or more local documents to convert with Pandoc. This does not send files "
        "online; unsupported files are reported individually."
    ),
    "Choose document output format": (
        "Choose an output format supported by the Pandoc installed on this computer. PDF input "
        "and output are not supported, and not every input and output format pair is supported."
    ),
    "Choose output folder for documents": (
        "Choose an existing folder for the converted document copies. Existing files are never "
        "replaced."
    ),
    "Convert documents locally": (
        "Convert documents on this computer with Pandoc, without sending files online. Its "
        "sandbox may omit linked images or other resources. PDF input and output are not "
        "supported; Scribe for Documents is a separate online alternative that sends files "
        "only after approval. Read each file's result and warnings in Conversion Report."
    ),
    "Choose image format": (
        "Choose an installed image output format. HEIC and HEIF need the optional pillow-heif "
        "plugin and an available encoder; some images cannot be saved in every format."
    ),
    "Save converted image as": (
        "Choose a new output name and folder. An existing file is never replaced."
    ),
    "Choose image frames": (
        "Keep all animation frames when possible, or choose only the first frame. "
        "Saving only the first needs your confirmation."
    ),
    "Use only the first frame?": (
        "Confirm that the other frames will be lost, or cancel without saving."
    ),
    "Flatten transparency?": (
        "Confirm that transparency will be replaced by a background color you choose, "
        "or cancel without saving."
    ),
    "Choose background color": (
        "Choose a named background color to replace transparency in this conversion."
    ),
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
        "Convert documents, images, audio and video between formats: sound to sound, video to "
        "sound, or video to video. Queue your files or folders, choose a "
        "format, a preset and any effects -- Preview lets you hear fifteen "
        "seconds of the result first -- and Convert. Everything runs on this "
        "computer, your originals are never touched, and existing outputs "
        "are never overwritten. Document conversion uses local Pandoc and "
        "does not do OCR; image conversion handles one image at a time and asks "
        "for a new filename; audio and video can use numbered names. The one "
        "exception is Process with Auphonic, which uploads only after you "
        "confirm."
    ),
    "Process with Auphonic": (
        "Send the queue's sound files to your own Auphonic account to be "
        "post-produced online, then save the results here. Choose separate "
        "productions or one multitrack production, check your account to load "
        "your presets, and pick the processing and the output format. Nothing "
        "is uploaded until you confirm on the next page."
    ),
    "Manage Personal Auphonic Presets": (
        "Manage the personal presets saved in your Auphonic account. Refresh and inspect "
        "are explicit; create saves only the current processing and output choices, and "
        "updates change only the fields you confirm. Other settings, including outgoing "
        "services, are left alone. Nothing is uploaded or produced here."
    ),
    "Send to Auphonic?": (
        "The last look before anything leaves this computer: every file to be "
        "uploaded and every file left out, the preset and processing, and where "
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
        "What your Auphonic productions carry besides their sound: a title, "
        "artist, album, subtitle, summary, episode number and website; a JPEG or "
        "PNG cover image uploaded with each production; and, for one production, its chapter "
        "marks typed one a line. OK keeps them for this submission; nothing is "
        "sent from here."
    ),
    "More Auphonic Options": (
        "Custom processing's own values -- loudness target, peak limit, leveling, "
        "filtering and noise reduction -- used when Processing is set to Custom, "
        "plus a second output format and captions with a transcript. OK keeps "
        "them for this submission; nothing is sent from here."
    ),
    "Auphonic Production History": (
        "Your local production history opens without contacting Auphonic; Refresh reads "
        "the newest 100 account productions and Load older History reads the next 100. "
        "Check Files lists a production's returned files so you can download one or all "
        "without replacing existing files; Stop Download or Close cancels incomplete "
        "downloads, and Production Report shows available measurements in Details. "
        "Download Again still fetches the production's supported audio and text results "
        "as a Converter job; Remove from List forgets one here only."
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
    "Make a YouTube video from a picture and sound": (
        "Make an MP4 video from one picture and one sound file on this computer. Choose "
        "a shape and optional zoom, waveform or recording markers. The original files "
        "are unchanged; the video uses H.264 and stereo AAC sound. Create a picture "
        "with AI lets you describe, review and choose a picture before returning here."
    ),
    "Make a picture with AI": (
        "Describe the picture and choose Make the picture. Review the separate AI "
        "description, ask questions, or request changes. Changes make new pictures "
        "rather than editing pixels. Select a version and choose Use this picture. "
        "Requests need your approval and an OpenAI or Gemini API key; audio is not sent."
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
        "message. The AI never hears the sound itself. Type in Your message and press "
        "Enter; the reply is read aloud and added to the conversation above. Quick "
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
        "plan, GitHub Copilot, Codex or your own key. Quill Converter signs in on its "
        "own, as QUILL Converter. The list says which is in use; Enter uses the "
        "selected one or signs in to it, and Delete signs a signed-in one out."
    ),
    "Sign In to Your AI": (
        "Sign in to the AI you chose. Open the Page takes you to its sign-in page; "
        "approve there, and this closes itself once you are signed in."
    ),
    "AI Usage": (
        "How much each AI you have set up has been used, one sentence each, and whose "
        "count it is. Manage Usage opens the selected one's own page. "
        "Open Billing opens its billing page where available."
    ),
}

#: Purposes for windows whose titles carry live data, matched by prefix.
PREFIX_PURPOSES: tuple[tuple[str, str], ...] = (
    (
        "Help:",
        "This is the help window itself: the purpose of the window you were "
        "in, then the control you were on. Escape returns you to it.",
    ),
    # "Chapter Workbench: Lecture Notes" -- the title names the book it holds.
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
