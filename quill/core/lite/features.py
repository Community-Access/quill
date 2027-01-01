"""What QUILL Lite can be, and what it is by default.

QUILL Lite stays small by being *switchable*, not by being poor. Somebody who
wants Notepad can turn the Format menu off and never see rich text again;
somebody who wants WordPad-with-tools can turn everything on. The mechanism is
QUILL's own :mod:`quill.core.app_features`, the same one Radio and Cast use for
their menus, and the dialog is the shared
:class:`~quill.ui.app_features_dialog.AppFeaturesDialog`.

Two rules, and the second is the one that needed adding.

**Everything unknown is on.** ``AppFeatureSettings`` stores only what a user
explicitly turned *off*, so an area added in a later version is enabled for
everyone who never said otherwise. That is the right default for a feature
somebody would miss.

**Except the ones that start off.** :data:`DEFAULT_OFF` is the small set that
would be *wrong* on by default rather than merely unused -- autocorrect
rewriting a config file's quotes, backups quietly filling a folder, a second
"go to" front door before anyone asked for one. They are seeded as disabled on
first run and are otherwise ordinary areas: one checkbox each, in the same
dialog, discoverable rather than hidden. A feature nobody can find is a feature
that does not exist, so the answer is a checklist, not a config file.

**The areas stay coarse, and the dialog got a search box and profiles instead.**
That was the open question and this is the answer. An area here is a whole menu
or submenu that can be removed cleanly (``MENU_AREA`` in
:mod:`quill.core.lite.commands`), so splitting one changes what an area *is*
rather than how many there are -- and what a listener actually complained about
was not the granularity but having to *walk* the list. So the list is filtered
by typing (:class:`~quill.ui.app_features_dialog.AppFeaturesDialog`), and
:data:`PROFILES` is there for somebody who wants to say "the small one" rather
than check eighteen boxes. Where the coarseness genuinely *hid* something --
Matches, Back/Forward, the Command Palette, Describe Character and text size all
belonged to no area at all -- the answer was more areas, not finer ones.

wx-free. The areas are data; honouring them is the menu builder's job.
"""

from __future__ import annotations

from pathlib import Path

from quill.core.app_features import (
    AppArea,
    AppFeatureSettings,
    AppProfile,
    load_app_features,
    save_app_features,
)

__all__ = [
    "AREAS",
    "APP_ID",
    "DEFAULT_OFF",
    "PROFILES",
    "area_ids",
    "load_features",
    "save_features",
]

#: The key this app's areas are stored under. Shared store, keyed per app, so
#: turning the Format menu off here can never touch Quill Radio.
APP_ID = "quilllite"

AREAS: tuple[AppArea, ...] = (
    AppArea(
        "rich_text",
        "Rich text and the Format menu",
        "Bold, italic, headings, alignment, bullets and line spacing. Turn this "
        "off to make QUILL Lite a plain text editor and nothing else.",
    ),
    AppArea(
        "headings",
        "Heading navigation",
        "Move between headings, and list every heading in the document. Rich "
        "text only; it goes with the Format menu.",
    ),
    AppArea(
        "markup",
        "Markdown and HTML",
        "Insert > Markdown Tag and Insert > HTML Tag, and Format > Document "
        "Language. With this on, Bold, Italic, Underline and the heading keys "
        "write markup in a .md or .html file instead of refusing -- two "
        "asterisks, or a <strong>. Turn it off to keep those keys meaning rich "
        "text and nothing else. With it on, Enter in a Markdown list starts the "
        "next item. The caret still says what list you are in either way: that "
        "is a separate switch, on Ctrl+Alt+F5.",
    ),
    AppArea(
        "bookmarks",
        "Bookmarks",
        "Nine numbered places you can jump back to, and the list that shows them.",
    ),
    AppArea(
        "tools",
        "Line tools and change case",
        "Edit > Lines: move, duplicate, join and delete whole lines, sort and "
        "reverse and number them, remove blanks and duplicates, trim trailing "
        "spaces, and Tools > Change Case. Indenting stays either way -- an "
        "editor that cannot indent is broken rather than small, and so is one "
        "that cannot choose an encoding, which is why File Encoding and Line "
        "Endings stays too.",
    ),
    AppArea(
        "clipboard",
        "Copy Tray, clip library and snippets",
        "Edit > Clipboard: numbered clipboard slots, a collector that gathers "
        "several copies into one, and a library of clips you have kept. Tools > "
        "Snippets, text you save once and insert again, goes with it. "
        "Preferences can also have it keep every copy automatically, which is "
        "off until you ask. Cut, Copy, Paste and Paste Text Only stay available "
        "either way.",
    ),
    AppArea(
        "printing",
        "Printing",
        "Page Setup and Print.",
    ),
    AppArea(
        "abbreviations",
        "Abbreviations",
        "Type a short form and a space, and get the long one. Uses QUILL Lite's "
        "own list unless you ask it to share QUILL's in Preferences. This is "
        "the same switch as Tools > Expand Abbreviations (Alt+Shift+A), which "
        "is the quick way to reach it while you are typing.",
    ),
    AppArea(
        "selection",
        "The Selection submenu",
        "Edit > Selection: mark and extend with F8, select a whole word, line, "
        "paragraph, sentence or block in one keystroke, grow and shrink a "
        "selection, and drop marks you can bounce back to. Select All keeps its "
        "own place in the Edit menu, so it is still here when this is off.",
    ),
    AppArea(
        "spelling",
        "Spell check",
        "Tools > Spelling: check as you type, and review the whole document "
        "with F7. "
        "Uses QUILL Lite's own dictionary of taught words unless you ask it to "
        "share QUILL's in Preferences. Stays quiet in source and configuration "
        "files, where every identifier would be a false alarm.",
    ),
    AppArea(
        "dictionary",
        "Dictionary, thesaurus and word prediction",
        "Tools > Look Up Word (Alt+F10) and Tools > Thesaurus (Shift+F7), and "
        "the two submenus on the word you are on: every sense of the word, "
        "replacements already in the form the sentence needs, opposites, and a "
        "spoken summary. Works offline from the word list that ships with QUILL "
        "Lite. Look Up can also ask three free online services for definitions "
        "and an encyclopedia summary, but only after you switch that on in its "
        "window, and then it sends the word alone. Edit > Word Prediction goes "
        "with them.",
    ),
    AppArea(
        "autoformat",
        "Autocorrect while typing",
        # It said "and a capital at the start of a sentence", which QUILL Lite
        # has never done: _autoformat implements quotes and dashes and nothing
        # else. A feature list that describes a rule the code does not have is
        # worse than one that describes nothing -- somebody turns the area on to
        # get the capitals and concludes the app is broken (bad.md T2).
        "Curly quotes, em dashes, and correcting common misspellings such as teh "
        "as you type, each with its own checkbox in Preferences. Welcome in prose "
        "and actively wrong in a configuration file, which is why it starts "
        "switched off. It does not capitalise sentences.",
    ),
    AppArea(
        "backups",
        "Timestamped backups",
        "Keep a dated copy of each file every time you save it, separate from "
        "the recovery of unsaved work. Reassuring, and it fills a folder, which "
        "is why it starts switched off.",
    ),
    AppArea(
        "go_to_anything",
        "Go To Anything",
        "One box that searches commands, headings and bookmarks together. The "
        "Command Palette, the headings list and the bookmark list each already "
        "do their own part of this, so it starts switched off.",
    ),
    AppArea(
        "matches",
        "Matches and wider searches",
        "Edit > Matches: list every occurrence of what you searched for in one "
        "window, and count them. With them go Find in Open Documents, Search in "
        "Files, Replace Across Files and Replace Jobs, which are in the Edit menu. "
        "Find, Find Next and Replace stay available either way -- this is the "
        "part that answers 'how many' and 'where else' rather than 'take me to "
        "the next one'.",
    ),
    AppArea(
        "history",
        "Go Back and Go Forward",
        "A trail of the places you jumped from, so Go Back returns you after a "
        "heading jump, a bookmark or a Go To Line. Notepad has no such thing; "
        "it is here because a listener cannot glance back at where they were.",
    ),
    AppArea(
        "command_palette",
        "The Command Palette",
        "Ctrl+Shift+P: type part of a command's name and run it without finding "
        "it in a menu. Every command it lists is in a menu as well, so this is "
        "a faster front door rather than the only one.",
    ),
    AppArea(
        "character_info",
        "Describe Character",
        "Say what the character under the cursor is -- the difference between a "
        "hyphen, an en dash and a minus sign, or which of the several spaces "
        "this one is -- and a details window with its name and code point. A "
        "screen reader reads most of these identically, which is why the "
        "editor has to be able to tell you.",
    ),
    AppArea(
        "zoom",
        "Text size",
        "Make the text bigger or smaller, and reset it. This is the on-screen "
        "size only; it changes nothing about the file and nothing about what a "
        "screen reader says.",
    ),
    AppArea(
        "tables",
        "Tables",
        "Insert > Table, and Navigate > Table: read a table cell by cell with the "
        "arrow keys, add and delete rows and columns, and tidy the text of one. "
        "Turning it off changes no table you already have.",
    ),
    AppArea(
        "notes",
        "Inline notes and highlighted passages",
        "Tools > Inline Notes: leave yourself a note at a place in the document, "
        "and move between notes. Navigate > Highlighted Passages moves between "
        "highlights. Notes you have already made stay where they are, and come "
        "back when you turn this on again.",
    ),
    AppArea(
        "code_tools",
        "Code tools and folding",
        "Navigate > Code and View > Problems: move by block and indent, check a "
        "file for mistakes, and hear parameter hints. Folding sections goes with "
        "them. No AI is used. Project tasks with an AI are a separate feature, "
        "called Coding.",
    ),
    AppArea(
        "share",
        "Sharing to Mastodon, blogs and Ghost",
        "Tools > Share: post what you wrote to Mastodon, or publish it to "
        "WriteFreely, Micro.blog or Ghost. Nothing is sent until you choose to. "
        "Turning this off does not sign you out: to do that, use Sign Out in the "
        "same menu first.",
    ),
    # The description is the consent notice. Somebody arriving on this row in
    # the features list hears the whole trade before anything is switched on,
    # rather than meeting it later in a dialog they have to get past to reach
    # the feature they already decided they wanted.
    AppArea(
        "hosted_ai",
        "AI help (sends your text to QUILL's servers)",
        "Summarize, rewrite, proofread or explain the passage you have "
        "selected, and ask questions about the document you have open. The "
        "text you select is sent over the internet to QUILL, and on to "
        "OpenAI, which writes the answer. QUILL records how many requests you "
        "made and how big they were -- never the text itself, and never the "
        "answer. It is free, with a monthly allowance. Off until you turn it "
        "on.",
    ),
    # Like AI help, the description is the consent notice (PRD 8.2): somebody on
    # this row hears what is sent and to whom before anything is switched on.
    AppArea(
        "scribe",
        "Scribe for Documents (sends the documents you choose to Pneuma Solutions)",
        "File > Scribe for Documents: send a document you choose to Pneuma "
        "Solutions' Scribe for Documents service, which rebuilds scans and badly "
        "made files into accessible Word, HTML, tagged PDF, EPUB, DAISY, MP3 audio "
        "and braille. A document goes over the internet only when you press Send "
        "and Convert, after QUILL Lite has shown what will be sent and where. You "
        "sign in with your own Scribe account and pay Scribe for your own pages; "
        "QUILL Lite never takes payment. Off until you turn it on.",
    ),
    AppArea(
        "dictation",
        "Dictation",
        "Tools > Dictation: speak into the document, choose the microphone, and "
        "turn a recording into text. Your speech stays on this computer unless you "
        "set up an online service and choose it. The microphone is open only while "
        "Dictation On is checked.",
    ),
    AppArea(
        "coding",
        "Coding: project tasks with an AI",
        "Tools for writing code, in the Developer profile: Open Project Folder, "
        "Do a Project Task with Ctrl+3 on a folder rather than one document, "
        "Review Changes across several files, commands and tests the agent runs "
        "only after you allow them, Undo Last Turn, Stop Agent, and coach mode, "
        "where the agent teaches and you type. Off in every other profile, "
        "Everything included, because Everything means every writing area.",
    ),
)

#: Areas that start disabled. Everything else starts enabled, because
#: AppFeatureSettings stores only explicit "off".
#: ``hosted_ai`` is here for a different reason from the other three. They start
#: off because they would be *wrong* on -- autocorrect rewriting a config file's
#: quotes, backups quietly filling a folder. This one starts off because it
#: sends the user's writing to a third party, and that is not a default anybody
#: gets to choose on their behalf. A switched-off area owns nothing, so until
#: somebody turns it on there is no menu, no status cell, no token on disk and
#: no network call of any kind.
DEFAULT_OFF: frozenset[str] = frozenset({
    "autoformat",
    "backups",
    "coding",
    "go_to_anything",
    "hosted_ai",
    # Sends documents to a third party, as AI help sends text: nobody chooses
    # that on another's behalf (PRD 8.2, and Datalab OCR is off in QUILL too).
    "scribe",
})

#: Areas added to :data:`DEFAULT_OFF` after people already had a seeded store,
#: each with the marker that seeds it once. Without this an upgrade would leave
#: the new area on, because the first seeding has already happened.
_LATER_DEFAULT_OFF: tuple[tuple[str, frozenset[str]], ...] = (
    ("_seeded_coding", frozenset({"coding"})),
    ("_seeded_scribe", frozenset({"scribe"})),
)

#: Named starting points, so somebody can ask for "the small one" without
#: checking eighteen boxes. Applying one sets every box and then the boxes are
#: the truth again -- there is no mode to escape from, and the next change is an
#: ordinary override. Written as what each profile takes *away*, so an area
#: added later is on in all four until somebody says otherwise.
#:
#: The two named after other people's programs are named after them on purpose.
#: "Notepad" and "WordPad" say in one word what a paragraph of feature names
#: cannot, and they are the two products somebody arriving at QUILL Lite is most
#: likely to be replacing.
#:
#: They are also the only two that carry a *setting*, and for the same reason:
#: those names promise what the thing you type in **is**, not merely which menus
#: exist. A Notepad profile that removed the Format menu and still made a rich
#: text document on Ctrl+N would keep the letter of its name and break its
#: promise, and the user would find out one document later -- at the Save As
#: dialog, offering a format they thought they had turned off. Recommended and
#: Everything claim nothing here, because they are statements about which areas
#: exist and have no opinion about the rest.
PROFILES: tuple[AppProfile, ...] = (
    AppProfile(
        "recommended",
        "Recommended",
        "What a new install is: 21 of the 27 areas on. Five of the six "
        "left off are the ones that would be wrong on by default rather than "
        "merely unused -- autocorrect rewriting a configuration file's quotes, "
        "backups quietly filling a folder, a second 'go to' front door "
        "before anyone asked for one, AI help, which would send what you "
        "write to a server before you had agreed to it, and Scribe for "
        "Documents, which would send your documents to Pneuma Solutions. The "
        "sixth is coding, which belongs to the Developer profile. Everything else is "
        "here, including rich text, spell check, the line tools and the "
        "clipboard. Choose this to get back to the shipped answer after "
        "experimenting.",
        frozenset(DEFAULT_OFF),
    ),
    AppProfile(
        "everything",
        "Everything",
        "26 of the 27 areas on: every writing area, including the five a new "
        "install leaves off. Coding stays off; that is the Developer profile. "
        # Not "and capitalise your sentences": the area description three
        # hundred lines up was corrected for saying so and this one was
        # missed, which left the same wrong rule in the sentence somebody
        # reads *while choosing the profile that turns it on*.
        "Autocorrect will straighten your quotes and turn two hyphens into a "
        "dash, every save keeps a dated copy, and Go To Anything joins the command "
        "palette and the two lists as a fourth way to jump. It also switches on "
        "AI help, which sends the passage you ask about to QUILL's servers, and "
        "Scribe for Documents, which sends a document you choose to convert to "
        "Pneuma Solutions -- the two areas here that send your writing outside "
        "this computer, so choose this only if that is what you meant. Choose it "
        "if you would rather turn things off as they "
        "annoy you than find them one at a time.",
        # Every *writing* area: coding is the Developer profile's (code.md 6.4).
        frozenset({"coding"}),
    ),
    AppProfile(
        "developer",
        "Developer",
        "Everything in Recommended, plus tools for writing code: project tasks "
        "with an AI, running commands and tests, and undo for every change an "
        "AI makes. Open a folder as a project and Ctrl+3 works on the whole "
        "project instead of one document. Nothing the agent proposes is written "
        "until you accept it, no command runs until you allow it, and Undo Last "
        "Turn puts every file back. 22 of the 27 areas: Recommended's "
        "21 and Coding, which no other profile has.",
        frozenset(DEFAULT_OFF - {"coding"}),
    ),
    AppProfile(
        "wordpad",
        "WordPad",
        "What WordPad was: rich text you can format, print and check the "
        "spelling of -- bold, italic, headings, alignment, bullets and line "
        "spacing -- and none of the writing tools behind them. No line "
        "operations, no clipboard history, no bookmarks, no abbreviations. "
        "Ctrl+N makes a rich text document, which is the half of this name a "
        "list of menus cannot say. Tables stay too. 7 of the 27 areas, with a spell checker "
        "WordPad never had, and the command palette, which every profile "
        "keeps because it is how a command is found.",
        frozenset({
            "abbreviations",
            "autoformat",
            "backups",
            "bookmarks",
            "character_info",
            "clipboard",
            "code_tools",
            "coding",
            "dictation",
            # WordPad has never had a dictionary or thesaurus, and the
            # profile's promise is the feature list of the program it is
            # named after.
            "dictionary",
            "go_to_anything",
            "history",
            # Neither of these profiles is named after a program that had
            # anything of the sort, and the promise each makes is about what
            # it does *not* have. "WordPad, but it sends your writing to a
            # server" is a profile whose name has stopped being true.
            "hosted_ai",
            # Neither program had a way to publish to a website.
            # Nor sent a document anywhere to be rebuilt (PRD 8.2).
            "scribe",
            # Neither program ever made a form, or took a payment through one.
            "markup",
            "matches",
            "notes",
            "selection",
            "share",
            "tools",
        }),
        # Rich text is what WordPad is, so Ctrl+N makes one.
        settings=(("default_mode", "rich"),),
    ),
    AppProfile(
        "notepad",
        "Notepad",
        "The smallest QUILL Lite gets, and the one most people are replacing "
        "something with. 3 of the 27 areas: printing, text size and the "
        "command palette, which every profile keeps because it is how a "
        "command is found. Almost "
        "no Format menu, no headings, no bookmarks, no line tools, no clipboard "
        "history, no spell check, no tables, notes, code tools or sharing. "
        "Ctrl+N makes a plain text document. What stays "
        "that Notepad users will not expect: File Encoding and Line Endings, "
        "because getting a file to save back exactly as it arrived is most of "
        "what a Notepad replacement is for, and Find, Replace and Go To Line, "
        "which Notepad has had since 1985.",
        frozenset({
            "abbreviations",
            "autoformat",
            "backups",
            "bookmarks",
            "character_info",
            "clipboard",
            "code_tools",
            "coding",
            "dictation",
            "dictionary",
            "go_to_anything",
            "headings",
            "history",
            "hosted_ai",
            # Neither program had a way to publish to a website.
            # Nor sent a document anywhere to be rebuilt (PRD 8.2).
            "scribe",
            # Neither program ever made a form, or took a payment through one.
            # Markdown bold in a .md would be a genuine improvement on Notepad,
            # which is exactly why it is off here: this profile's promise is
            # to leave the extras out, and a profile that quietly keeps
            # the good extra is a profile whose name has stopped being true.
            # Recommended has it on, and is one click away.
            "markup",
            "matches",
            "notes",
            "rich_text",
            "selection",
            "share",
            "spelling",
            "tables",
            "tools",
        }),
        # Turning the Format menu off is only half of "Notepad": the other half
        # is that what Ctrl+N makes is a plain text file. Without this the
        # profile would remove every way to *apply* formatting and still create
        # documents that carry it, and the Save As dialog would go on offering
        # rich text formats to somebody who chose Notepad.
        settings=(("default_mode", "plain"),),
    ),
)

#: Written into the store the first time so the seeding happens exactly once. A
#: user who turns autocorrect *on* must not have it turned off again next launch.
_SEEDED_MARKER = "_seeded"


def area_ids() -> frozenset[str]:
    """Every area id, for a test that the command table names only real ones."""
    return frozenset(area.id for area in AREAS)


def load_features(data_dir: Path) -> AppFeatureSettings:
    """This app's area settings, seeding the default-off set on first run.

    The marker is stored as a disabled "area" that no menu ever asks about, so
    seeding happens once and a later change of mind sticks. Storing it in the
    same set rather than in a second file keeps the whole thing one small JSON
    object that a person can read.
    """
    settings = load_app_features(data_dir, APP_ID)
    changed = False
    if _SEEDED_MARKER not in settings.disabled:
        settings.disabled |= set(DEFAULT_OFF)
        settings.disabled.add(_SEEDED_MARKER)
        changed = True
    for marker, areas in _LATER_DEFAULT_OFF:
        if marker not in settings.disabled:
            settings.disabled |= set(areas)
            settings.disabled.add(marker)
            changed = True
    if changed:
        save_app_features(data_dir, settings)
    return settings


def save_features(data_dir: Path, settings: AppFeatureSettings) -> None:
    """Persist the settings, keeping the seeded marker whatever the dialog did."""
    settings.disabled.add(_SEEDED_MARKER)
    settings.disabled.update(marker for marker, _areas in _LATER_DEFAULT_OFF)
    save_app_features(data_dir, settings)
