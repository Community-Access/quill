"""What every QUILL Lite window is *for* -- the F1 help's closing paragraph.

Every app in the family answers F1 the same way: what this window is for, then
what the control you are on does. The engine is shared
(:mod:`quill.ui.app_context_help` + :mod:`quill.core.control_help`); this module
is QUILL Lite's half of it, the wx-free catalogue of window purposes, keyed by
window title exactly as Radio's, Cast's, Converter's and Inkwell's are.

Keyed by **title** for the reason the siblings are: the title is the one
identity a window already announces, and it is what somebody quotes back in a
bug report. QUILL Lite adds one wrinkle none of the siblings have -- its main
window is titled after the *document*, not after the app ("3: Notes.txt -
QUILL Lite (plain text)"), because the number and the file name are what a
listener needs from the one string a reader announces on arrival. So the
document window is matched by the ``" - QUILL Lite"`` that every one of those
titles contains, and the fixed windows are matched exactly.

The catalogue is **gated** (GATE-LITE-HELP,
:mod:`quill.tools.lite_help_audit`): every ``wx.Frame`` / ``wx.Dialog`` title
constructed in QUILL Lite's modules must resolve here, so a new surface cannot
ship without saying what it is for.

Wording rules, unchanged from Radio's, so the entries stay worth hearing:

* One to three sentences. The first says what the window is for; the rest say
  what somebody actually does here, or the one fact that saves a support email.
* Address the listener ("your document"), never the developer.
* No key-by-key tours. The control section below the purpose covers the control
  under focus, the menus advertise their own keys, and Ctrl+F1 lists them all.
"""

from __future__ import annotations

from quill.core.editor_tools_surface_help import SHARED_TOOL_PURPOSES
from quill.core.windows_dictation.surface_help import (
    PROGRESS_PREFIX_PURPOSES,
    TRANSCRIPTION_PURPOSES,
)

__all__ = [
    "CONTAINS_PURPOSES",
    "GENERIC_PURPOSE",
    "PREFIX_PURPOSES",
    "PURPOSES",
    "SHARED_WITH_QUILL",
    "is_known_title",
    "purpose_for_title",
]

#: Surface purposes by exact window title.
PURPOSES: dict[str, str] = {
    "Export to Speech Audio": (
        "Save the selected text or document as speech. Choose an engine, voice and output "
        "format; preview with a neutral sentence. Offline voices keep text on this "
        "computer. Online voices require your own key and explicit approval for each "
        "preview or export. Missing local components can be downloaded on request."
    ),
    "Speech audio progress": "Wait for the current speech operation. Cancel requests a safe stop.",
    "Save speech audio": "Choose the output audio file. The source document is never changed.",
    "Speech API key": "Enter the chosen provider's key. Save it securely only if you choose to.",
    "Choose installed speech component": "Select your licensed DECtalk DLL or custom Piper model.",
    "Load ElevenLabs voices": (
        "Retrieve the voice list from your selected account without sending document text."
    ),
    "Download speech component": (
        "Download the selected optional voice or encoder. Cancel requests a safe stop."
    ),
    "Preview speech voice": "Listen to a neutral sample; Cancel stops at a safe boundary.",
    "Generating speech audio": (
        "Export speech in the background. Cancel requests a safe stop; no partial audio "
        "replaces a previous file."
    ),
    # -- The AI windows. Off until somebody turns the area on, so most people
    # will never meet these; the ones who do are meeting them for the first
    # time, which is what the wording is for.
    "AI Assistant": (
        "Ask QUILL's free AI to summarize, rewrite, proofread or explain the "
        "passage shown here, or to answer a question about this document. "
        "What you see in 'What will be sent' is exactly what leaves your "
        "computer -- nothing else from the document goes with it. Each answer "
        "uses one of your free requests, and you keep typing while it works."
    ),
    "QUILL AI Sign-In": (
        "Connect this computer to QUILL's free AI. There is no account, no "
        "password and no email address. The window opens on an eight-character "
        "code: choose Open the Connect Page to confirm it in your browser with "
        "the code already filled in, or type it into the web page on any other "
        "device. This window says when you are connected."
    ),
    "AI Usage": (
        "How much each AI you have set up has been used, one sentence each, and "
        "whose count it is. Manage Usage opens the selected one's own page."
    ),
    "Choose Your AI": (
        "Choose where your AI comes from: QUILL's free AI, your ChatGPT plan or "
        "your own key. The list says which is in use; Enter uses the selected one "
        "or signs in to it, and Delete signs a signed-in one out."
    ),
    "Sign In to Your AI": (
        "Sign in to the AI you chose. Open the Page takes you to its sign-in page; "
        "approve there, and this closes itself once you are signed in."
    ),
    "ChatGPT Plan Options": (
        "Whether your ChatGPT plan may search the web, and Forget on This Computer."
    ),
    "Do a Document Task": (
        "Review each change before applying; the task ends with a summary. In View (F10), M "
        "minimizes it and keeps it running. Return by its task command; Close stops it."
    ),
    "Allow This Step?": "Whether the document task may take its next step.",
    "Use My ChatGPT Subscription": (
        "Use the ChatGPT plan you already pay for instead of QUILL's free AI or "
        "an API key. Continue with ChatGPT opens your browser to sign in and "
        "allow it; once signed in, choose the model from your plan's own list "
        "and whether web search is allowed. Sign Out and Forget on This "
        "Computer appear only while you are signed in."
    ),
    "Ask About an Image": (
        "Choose a picture and, if you like, a question about it. The picture "
        "goes to OpenAI on your ChatGPT subscription and the description comes "
        "back in a window you can read, copy or insert into your document."
    ),
    "Tidied Dictation": (
        "The dictated text with the recogniser's mistakes corrected -- misheard "
        "words, punctuation, fillers -- and nothing else changed. Replace My "
        "Selection puts it where the dictated text was; Control Z takes it back."
    ),
    "Image Description": (
        "What the model saw in the picture, read-only. Insert Below puts it "
        "under the paragraph you are in, Copy puts it on the clipboard, and "
        "Control Z takes an insert back."
    ),
    # Keyed by the value of quill.core.ai.gateway_privacy.AGREEMENT_TITLE. The
    # window sets its title from that constant rather than from a literal, so
    # the title and the agreement text cannot drift apart -- and so this key
    # has to be kept in step by hand if the constant ever changes, which is
    # what the TITLE_EXEMPT note in lite_help_audit.py says out loud.
    "QUILL AI: what is sent, and what is kept": (
        "The agreement, in full, before anything is sent. Read it with the "
        "arrow keys. I Agree turns AI help on; No Thanks leaves it off and "
        "changes nothing else. You can read this again, or withdraw it, from "
        "Tools, AI, Privacy Agreement at any time."
    ),
    "Summary": (
        "What the AI sent back. It is read-only on purpose: nothing goes into "
        "your document until you choose Replace My Selection or Insert Below, "
        "and either of those is a single edit that Control Z takes back."
    ),
    "QUILL Lite": (
        "Your document. This is the whole editor: type, and Control S saves. The "
        "title bar leads with this document's number, then its name, whether it "
        "is plain text or rich text, and whether there is anything unsaved. "
        "Control N opens another document beside this one, numbered; Alt+1 to "
        "Alt+9 go straight to one, Control Tab and Control F6 move to the next, "
        "and the Window menu lists them all. Documents live inside one QUILL Lite "
        "window, so Alt+Tab will not step between them -- those four are how you "
        "move. Press F6 for the status bar, which carries the position, the word "
        "count, the encoding and the line endings."
    ),
    "Find": (
        "Find text in this document. Enter finds the next match and Shift Enter "
        "the previous one; the search wraps around the end and says so when it "
        "does. The window stays open while you work, so F3 and Shift F3 keep "
        "moving through the matches after you have gone back to the text."
    ),
    "Replace": (
        "Find text and put something else in its place. Replace changes the match "
        "you are on and moves to the next; Replace All changes every one and tells "
        "you how many. In a rich text document Replace All asks first, because "
        "replaced text takes the formatting of the run it lands in."
    ),
    "Insert Special Character": (
        "Put in a character the keyboard has no key for. Search by name -- dash, "
        "quote, euro, acute, arrow -- or by Unicode code point, or clear the search "
        "box and browse one of the fifteen groups: whitespace, dashes, quotes, "
        "invisibles, typography, marks, currency, maths, fractions, superscripts, "
        "arrows, accented letters, Greek and punctuation from other languages. "
        "Arrow through the characters to hear each one described and press Enter to "
        "insert the one you are on. QUILL Lite reads back what it put in, because "
        "most of this list is invisible on the page. QUILL has the same picker on "
        "the same key, Ctrl+Shift+F2."
    ),
    "Go to line": (
        "Jump straight to a line by number. The prompt says how many lines the "
        "document has, and a number past the end takes you to the last line "
        "rather than refusing."
    ),
    "Headings": (
        "Every heading in this document, in the order they appear. Choose one and "
        "the cursor lands at the start of it. Headings exist in rich text only: "
        "they are the bold-plus-point-size ladder QUILL uses, so this list is "
        "also what Word will show in its navigation pane."
    ),
    "Recent Documents": (
        "Every document you opened recently, pinned ones first. Enter opens the "
        "one you are on; pin the ones you come back to and they stay at the top. "
        "Removing a row or clearing the list never touches the files themselves."
    ),
    "Clear Recent Documents": (
        "Asks before the recent list is emptied. No is the default, so Enter "
        "keeps the list; pinned documents stay either way."
    ),
    "Preferences": (
        "Every setting QUILL Lite has, in one window. Two of them live only here: "
        "what Control N creates, and how often unsaved work is copied aside. The "
        "rest -- theme, word wrap, and the editor font -- are also on the View "
        "menu, where you will reach them faster."
    ),
    "Inline Notes": (
        "Every note in this document: what it says, the line it is on, the text "
        "it is about, and whether it is private or written into the file. A note "
        "whose text was deleted is listed last, so you can still read or remove "
        "it. Enter goes to a note, Delete deletes one, F2 edits one; Remove All, "
        "Copy All and Export are buttons."
    ),
    "Highlighted Passages": (
        "Every highlighted passage in this document, in order: its words, its "
        "highlight colour, and the paragraph around it. In a Word document opened "
        "as text the highlights come from the file itself. Enter goes to the "
        "passage and closes the list; Escape closes it and leaves the cursor "
        "where it was. Alt Page Down and Alt Page Up walk the passages without it."
    ),
    "Add Inline Note": (
        "Write a note about the line or selection you were on. Note on shows the "
        "start of that text, so you can check you are in the right place. In "
        "Markdown and HTML, Write this note into the file keeps the note inside "
        "the document where others can read it; otherwise it stays private."
    ),
    "Edit Inline Note": (
        "Change what this note says, or delete it. The text the note is about is "
        "never changed. A note written into the file is changed in the file, so "
        "Undo takes the change back."
    ),
    "Dictionary Status": (
        "How many words each of your spelling dictionaries holds, where each "
        "file is kept, and whether the thesaurus data is present. A reading, "
        "not a setting: nothing here changes anything. Add words from the "
        "Spelling Actions submenu on a word, or with Ctrl+Alt+F9; Preferences "
        "chooses whether QUILL Lite shares QUILL's dictionary."
    ),
    "Spelling Announcements": (
        "How a misspelled word is reported to you. A misspelling is the one "
        "thing an editor cannot convey by speech alone -- receive and recieve "
        "sound identical -- so the letters are the answer, and this window "
        "decides when you get them and how they are said. Three groups: what "
        "happens while you type, how letters are spoken, and how long each "
        "pause is before the spelling follows."
    ),
    "Document language": (
        "Which markup this document is written in. It decides what Bold writes, "
        "what the heading keys write, which of the two tag pickers the Insert "
        "menu offers, and whether the cursor can tell you what list you are in. "
        "QUILL Lite reads it from the file name; this is where you say otherwise. "
        "Nothing in your document changes -- only what the keys write from now "
        "on. The choice lasts as long as this window is open."
    ),
    "Insert Markdown Tag": (
        "Every piece of Markdown QUILL Lite can write, in one searchable list: "
        "bold, italic, code, the six heading levels, bullet, numbered and task "
        "lists, blockquote, link, image, table and footnote. Type to narrow it. "
        "Anything selected in your document is wrapped; with nothing selected "
        "the markup goes in empty and the cursor lands in the middle of it."
    ),
    "Insert HTML Tag": (
        "Forty HTML tags, searchable by what they do as well as by what they are "
        "called -- dropdown finds select, checkbox finds input, collapsible "
        "finds details. Choose the tag, then give it attributes if it needs any, "
        "or press Enter on the empty box to skip that. Anything selected in your "
        "document is wrapped by the tag."
    ),
    "Insert Link": (
        "Where the link points. Leave the address as it is to put a placeholder "
        "in and fill it in later -- the link text is whatever you had selected."
    ),
    "Insert Image": (
        "Where the image lives. Leave the address as it is to put a placeholder "
        "in and fill it in later -- the description is whatever you had selected, "
        "and it is what somebody using a screen reader will hear instead of the "
        "picture, so it is worth writing."
    ),
    "File format": (
        "How this document will be written back to disk: which character "
        "encoding, and which line endings. QUILL Lite normally writes back "
        "exactly what it read, so these only change when you change them here -- "
        "and the change happens at the next save, not now."
    ),
    "Bookmarks": (
        "The places you marked in this document, in the order they appear. "
        "Choose one and press Enter to go there; Remove takes one out of the "
        "list without touching the document. Bookmarks last for the session and "
        "move with the text as you edit around them."
    ),
    "Copy Tray": (
        "Twelve numbered clipboard slots that outlive a restart. Copy into a "
        "slot, and paste from it an hour later -- the system clipboard holds one "
        "thing, and this is what to do when that is one fewer than you need."
    ),
    "Clip Library": (
        "Everything you have copied recently, newest first, whether or not you "
        "decided at the time that it mattered. Choose one and press Enter to "
        "paste it back."
    ),
    "Character at the cursor": (
        "Exactly which character the cursor is on: its name, its code point, "
        "and what it does to a search. A screen reader says 'space' for four "
        "different characters, and this is how you tell which one you have."
    ),
    "Marks": (
        "The places you have passed through, newest first, with the line each "
        "one is on. Choose one and press Enter to go there. A mark is not a "
        "bookmark: a bookmark is somewhere you meant to keep, a mark is where "
        "you were standing before you went to look something up."
    ),
    "Spelling Review": (
        "Every word in this document that is not in the dictionary, one at a "
        "time, with suggestions you can arrow through. Change it, change every "
        "one like it, ignore it, or add it to your dictionary so it is never "
        "questioned again."
    ),
    "Spelling Suggestions": (
        "Better spellings for the word the cursor was in, closest first. Choose "
        "one and press Enter to replace the word; press Escape to leave it as "
        "you wrote it. Alt F7 adds it to your dictionary instead, if it was "
        "right all along."
    ),
    "Manage Abbreviations": (
        "Your abbreviations: type the short form and a space, and the long form "
        "appears. This is QUILL Lite's own list unless you asked it, in "
        "Preferences, to share the one QUILL and Quill Inkwell use."
    ),
    "AutoCorrect Entries": (
        "Every correction AutoCorrect makes as you type, built in and your own, "
        "one per row: teh becomes the. Type in Find to narrow the list. Add makes "
        "a correction of your own, Edit changes the one you are on, Turn Off "
        "stops one without deleting it, and Remove deletes one of yours or puts a "
        "built-in one back. QUILL has the same window on the same key."
    ),
    "AutoCorrect Entry": (
        "One correction: the word as you mistype it, and what it should become. "
        "Leave Match case exactly unchecked unless the case of the word matters; "
        "unchecked, a capital at the start of a sentence is kept."
    ),
    "Customize QUILL Lite Features": (
        "Turn whole parts of QUILL Lite on or off. Unchecking an area removes its "
        "menu and its keys entirely, which is how this stays a small editor "
        "without being a poor one. Type in the search box to narrow the list, or "
        "choose a profile -- Notepad, WordPad, Recommended, Everything -- to set "
        "them all at once. Three areas start switched off and are found here "
        "rather than hidden: autocorrect, timestamped backups, and Go To "
        "Anything."
    ),
    "Keyboard Manager": (
        "Every command QUILL Lite has, with the key it answers to. Type part of a "
        "command's name to find it, or press Record a Key and press a "
        "combination to be told what that key already does. Assigning a key "
        "somebody else has names them and asks before moving it. Insert is never "
        "bindable: it is the key NVDA and JAWS use as their own modifier."
    ),
    "Command Palette": (
        "Every command QUILL Lite has, searchable, with its key beside it. A menu "
        "answers 'what is under Format?'; this answers 'how do I sort lines?', "
        "which is the question you actually have."
    ),
    "Go to Anything": (
        "One box that searches commands, headings and bookmarks together. Type "
        "part of what you want; a hash sign at the front restricts the results "
        "to headings."
    ),
    "Keyboard shortcuts": (
        "Every key QUILL Lite binds, menu by menu. It is generated from the same "
        "table that builds the menus, so it cannot drift from what is actually "
        "bound. Read it with the arrow keys; Escape closes it."
    ),
    "About QUILL Lite": (
        "What this copy is, and where it keeps your settings and your recovered "
        "work. QUILL Lite is a small companion to QUILL for All, not a replacement "
        "for it: conversion, comparison, publishing and the rest of QUILL's AI "
        "live in QUILL."
    ),
}

#: Purposes for windows whose titles carry live data, matched by prefix.
# The result window is titled after what was asked for, so every one of its
# titles needs an entry. Same sentence for all five: the window is the same
# window, and a different paragraph per verb would be five things to keep in
# step for no gain to anybody listening.
# The titles come from the table that names the window, so a new writing tool
# cannot ship a result window that answers F1 with the generic paragraph (ten
# of them did until 2026-10-04: Shorter, Plain Language, Translation and the
# rest). The two with a purpose of their own above keep it.
from quill.core.ai.writing_tools import ACTION_TITLES as _AI_RESULT_TITLES  # noqa: E402

for _result_title in (*_AI_RESULT_TITLES.values(), "AI Result"):
    PURPOSES.setdefault(_result_title, PURPOSES["Summary"])

# Windows QUILL Lite shares with QUILL: the hosted-AI windows and the Windows
# dictation ones. Their wording names neither editor, because QUILL answers F1
# in them from this same paragraph (quill.ui.context_help).
PURPOSES.update({
    "AI Conversation": (
        "Talk back and forth with the AI. Type in the message box and send it with Enter, or "
        "Control+Enter if you chose that; the reply is read aloud when it arrives and stays in the "
        "conversation above, so you can read it again. Nothing goes into your "
        "document until you choose to put it there."
    ),
    # 2026-10-15: QUILL's saved conversations, Prompt Library and word-level
    # review, reached from the free AI in both editors.
    "Saved AI Conversations": (
        "Your saved AI conversations, pinned, active, settled, then snoozed, newest "
        "first within each group. Enter opens one; Delete removes one after asking. "
        "Placement lets you pin, settle, or snooze a closed saved conversation when available."
    ),
    "Delete Conversation": (
        "Asks whether to delete the saved conversation. Yes deletes it from this "
        "computer for good; No keeps it."
    ),
    "Prompt Library": (
        "Prompts you keep for the AI: QUILL's own and the ones you write. Choose "
        "one and Run with AI to send it with your selection filled in where it "
        "says {selection}. New, Edit, Disable and Delete manage the list; Import "
        "and Export share prompts as a prompt pack file."
    ),
    "New Prompt": (
        "Write a prompt to keep: its name, its category and the instruction itself. "
        "Type {selection} where the text you run it on should go."
    ),
    "Edit Prompt": (
        "Change a prompt's name, category or instruction. Save keeps the change; "
        "Cancel leaves the prompt as it was."
    ),
    "Review AI Changes": (
        "The AI's answer compared with the text it would replace, one change per "
        "line, with the words that differ and the sentence they are in. Uncheck a "
        "change to keep the original there. When one change holds several word "
        "edits, Alt+W goes to their list, where Space keeps or drops each one on "
        "its own. Then apply; it goes in as one edit Control Z takes back. "
        "Nothing changes until you apply."
    ),
    "Use My Own AI Key": (
        "Use AI help on your own account with OpenAI, Google Gemini, Anthropic "
        "Claude, OpenRouter, Ollama Cloud or a custom service, or on Ollama on "
        "this computer, which needs no key and sends nothing. Choose the provider, "
        "paste the key it gave you, and test it; with a saved key there is no "
        "daily limit. Remove the Saved Key puts you straight back on the free service."
    ),
    "Dictation Settings": (
        "How dictation works for you: the speech engine, the microphone, the "
        "language you speak, and what you hear as it goes. Test Microphone "
        "checks the microphone before you rely on it. Nothing changes until "
        "you choose OK."
    ),
    "Dictation Commands": (
        "Every phrase dictation acts on, and what each one does, as text you "
        "can read line by line. The same list is in the user guide."
    ),
    "Recent Phrases": (
        "What you have dictated since the app started, newest first, then words "
        "kept from before: phrases that were not written, a review that did not "
        "finish, and with a dictation history on, earlier phrases. Insert Again "
        "writes the phrase you are on at the cursor, Copy puts it on the clipboard, "
        "and Discard deletes kept words without writing them. This session's "
        "phrases are forgotten when you close the app."
    ),
    "My Words and Phrases": (
        "Everything dictation has been taught: words spelled your way, phrases "
        "that write something longer, and corrections. Each change is saved at "
        "once. Import adds the new entries from a Markdown or CSV file after "
        "showing them, and Export saves the list to a file."
    ),
    "Import Words": (
        "What the file would add to your word list, with the counts as the "
        "list's name. Add Them adds them and keeps a copy of your list as it "
        "was; nothing you already have is replaced. Cancel changes nothing."
    ),
    "Use the Shared Word List": (
        "Which of your words will be added to the list QUILL and QUILL Transcribe "
        "share, before QUILL Lite starts using it. Use the "
        "Shared List goes ahead; Cancel keeps QUILL Lite's own list."
    ),
    "More Dictation Settings": (
        "The finer dictation choices: holding the key to talk, the quiet "
        "preview of what is being heard, profiles for writing and for talking "
        "to the AI, and My Dictation Instructions. Nothing changes until you "
        "choose OK."
    ),
    "Speech Providers": (
        "Use a speech service you already have an account with -- Azure, Google, "
        "Amazon, Deepgram and others -- for dictation. Choose one to see what it can "
        "do and what it needs, enter that, test it, and save it; keys go to Windows "
        "Credential Manager. Then choose it as the speech engine in Dictation Settings."
    ),
    "Speech Models": (
        "Optional speech models you can download for better accuracy, with "
        "each one's size, languages and what it suits. Your voice never "
        "leaves the computer with these models; Download asks first, and "
        "Remove frees the space again."
    ),
    "Review Dictation": (
        "Dictated words wait here before they are inserted. Read them, type or keep "
        "dictating to change them, ask the AI to change them if AI is on, and hear "
        "what changed. Control Enter inserts them where they were going; nothing is "
        "written before that."
    ),
    "Review with AI": (
        "Before the first change is asked for, this says who receives the words "
        "being reviewed and what is sent. No is the default and sends nothing."
    ),
    "Discard These Words": (
        "The AI has changed these words. Yes throws them away and writes nothing; "
        "No keeps the review open."
    ),
    **TRANSCRIPTION_PURPOSES,
})

#: Titles of the windows QUILL opens from the same shared modules. QUILL's F1
#: takes their window paragraph from here rather than keeping a second copy.
SHARED_WITH_QUILL: frozenset[str] = frozenset({
    "AutoCorrect Entries",
    "AutoCorrect Entry",
    "AI Assistant",
    "AI Conversation",
    "Saved AI Conversations",
    "Delete Conversation",
    "Prompt Library",
    "New Prompt",
    "Edit Prompt",
    "Review AI Changes",
    "AI Usage",
    "Choose Your AI",
    "Sign In to Your AI",
    "ChatGPT Plan Options",
    "Do a Document Task",
    "Allow This Step?",
    "Ask About an Image",
    "QUILL AI Sign-In",
    "QUILL AI: what is sent, and what is kept",
    "Use My ChatGPT Subscription",
    "Use My Own AI Key",
    "Spelling Announcements",
    "Dictation Settings",
    "Dictation Commands",
    "Recent Phrases",
    "My Words and Phrases",
    "Import Words",
    "More Dictation Settings",
    "Speech Models",
    "Speech Providers",
    *TRANSCRIPTION_PURPOSES,
    "Review Dictation",
    "Review with AI",
    "Discard These Words",
    "Recent Documents",
    "Clear Recent Documents",
    "Inline Notes",
    "Highlighted Passages",
    "Add Inline Note",
    "Edit Inline Note",
    *_AI_RESULT_TITLES.values(),
    "AI Result",
}) | frozenset(SHARED_TOOL_PURPOSES)

# Release channels: the shared windows (quill/ui/updates) take their titles and
# purposes from one place, so a title can never ship without its F1 paragraph.
from quill.core.updater.wording import window_titles as _channel_windows  # noqa: E402

PURPOSES.update(_channel_windows("QUILL Lite") | SHARED_TOOL_PURPOSES)

PREFIX_PURPOSES: tuple[tuple[str, str], ...] = (
    *PROGRESS_PREFIX_PURPOSES,
    # Titled "Key for <command>". It sat in PURPOSES as an exact "Key for"
    # until 2026-10-04, which no real title ever equals, so the window answered
    # F1 with the generic paragraph; the audit's prefix check hid it.
    (
        "Key for ",
        "Press the key combination you want, and it appears in the box. Pressing "
        "another replaces it. Escape leaves the command on the key it has now.",
    ),
    (
        "Help:",
        "This is the help window itself: the control you were on first, then "
        "what the window you were in is for. Escape returns you to it.",
    ),
)

#: Purposes for windows titled after their content. QUILL Lite's document window
#: is titled "<file> - QUILL Lite (<mode>)", so the app's own name inside the
#: title is what identifies it -- there is no fixed prefix to match on.
CONTAINS_PURPOSES: tuple[tuple[str, str], ...] = ((" - QUILL Lite", PURPOSES["QUILL Lite"]),)

#: The honest fallback for a surface the catalogue does not know. The gate keeps
#: this unreachable from any window QUILL Lite builds; it exists so a shared or
#: brand-new window still answers F1 with something true rather than nothing.
GENERIC_PURPOSE = (
    "A QUILL Lite window. Tab moves between its controls, Escape closes it, and "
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
    for marker, purpose in CONTAINS_PURPOSES:
        if marker in stripped:
            return purpose
    return GENERIC_PURPOSE


def is_known_title(title: str) -> bool:
    """True when *title* resolves to an authored purpose (the gate's check)."""
    stripped = title.strip()
    if stripped in PURPOSES:
        return True
    if any(stripped.startswith(prefix) for prefix, _purpose in PREFIX_PURPOSES):
        return True
    return any(marker in stripped for marker, _purpose in CONTAINS_PURPOSES)
