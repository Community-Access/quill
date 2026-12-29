"""What every Quill Inkwell window is *for* -- the F1 help's closing paragraph.

Quill Radio authored the first catalogue (:mod:`quill.core.radio.surface_help`,
2026-08-23), QUILL Cast followed (:mod:`quill.core.podcasts.surface_help`,
2026-08-24), and the F1 engine has been family-wide since Radio's day one --
so Inkwell already answered F1 everywhere, but with the generic sentence,
which is true and useless. This module is Inkwell's half: the wx-free
catalogue of surface purposes keyed by window title, composed by
:mod:`quill.ui.app_context_help` exactly as Radio's and Cast's are.

Keyed by **window title** for the same reasons the others are: the title is
the one identity a window already announces, and it is what a person quotes
back in a bug report. Inkwell is a small app -- one manager window and a
handful of dialogs -- so almost every entry here is exact.

The catalogue is **gated** (GATE-INKWELL-HELP,
``quill/tools/inkwell_help_audit.py``): every ``wx.Frame``/``wx.Dialog``
title constructed in ``quill/apps/inkwell.py`` must resolve here, so a new
surface cannot ship without saying what it is for.

Wording rules, unchanged from Radio's, so the entries stay worth reading:

* One to three sentences. The first says what the window is for; the rest say
  what somebody actually does here or the one fact that saves a support email.
* Address the writer ("your abbreviations"), never the developer.
* No key-by-key tours -- the control section below the purpose covers the
  control under focus.
"""

from __future__ import annotations

#: Surface purposes by exact window title.
PURPOSES: dict[str, str] = {
    "Show and Hide Key": (
        "Choose one key that shows and hides the Inkwell window from any program. Type it, "
        "for example with Ctrl, Alt and Shift held, or leave the box empty for "
        "no key. A key another QuillVille app already uses is refused, and you "
        "are told whose it is."
    ),
    "Quick Insert Key": (
        "Choose one key that opens Quick Insert from any program, so an entry "
        "you only insert by hand is always a keystroke away. There is none until "
        "you choose one. Type it, or leave the box empty for no key; a key "
        "another QuillVille app already uses is refused, and you are told whose it is."
    ),
    "Expand Word Key": (
        "Choose one key that expands the word you just typed, in any program, "
        "without waiting for a space or punctuation. There is none until you "
        "choose one. Type it, or leave the box empty for no key; a key another "
        "QuillVille app already uses is refused, and you are told whose it is."
    ),
    "Find a Setting or Command": (
        "Every menu command in this app, searchable by name. Type part of a "
        "name; Down moves into the matches; Enter does the highlighted one, exactly "
        "as choosing it from its menu would. An option says whether it is on, and "
        "doing it switches it and says the new state."
    ),
    # -- the window --------------------------------------------------------------
    "Quill Inkwell": (
        "The manager window for a service that lives in the system tray: "
        "type an abbreviation in any application -- a browser, a mail "
        "client, a form -- and Inkwell replaces it with the text you saved. "
        "The list shows your library, which is the same library QUILL's "
        "editor expands from, so an abbreviation added in either works in "
        "both immediately. Enter on an entry edits it, and the Applications "
        "key opens a menu of what you can do with it. Closing this window "
        "keeps expansion running in the tray unless you turn that off in "
        "Preferences. Right after an expansion, in any program, Backspace "
        "puts back what you typed."
    ),
    "Quill Inkwell Preferences": (
        "Every Quill Inkwell setting, in six pages: General, Expansion, "
        "Excluded Applications, Sound and Speech, Clipboard, and Keys. Arrow through the "
        "list of pages, Tab into one, or type in Find a setting. OK keeps your "
        "changes; a key chosen on the Keys page takes effect at once."
    ),
    # -- the dialogs -------------------------------------------------------------
    "Manage Abbreviations": (
        "Your whole abbreviation library in one place: create, edit, delete, "
        "and switch entries on or off, with search and a category filter to "
        "find the one you mean. The Applications key on an entry opens a menu "
        "to edit, copy, duplicate, switch off or delete it. Import brings a "
        "library in from another program or from Word's AutoCorrect, with a "
        "preview first, and Undo Last Import takes it back; Export saves yours "
        "as a file. Groups switches whole groups on or off. Every change "
        "saves immediately and reaches QUILL's editor "
        "too, because both apps read the same library."
    ),
    "New Abbreviation": (
        "Create one abbreviation: the trigger word you will type, and the "
        "expansion that replaces it. Insert Variable, Alt V, puts in questions, "
        "dates, sections, other entries and keys without typing any syntax. "
        "Expand after chooses which keys fire it, including never, for Quick "
        "Insert only, and Programs where it works. OK says any problem or "
        "conflict first, then saves it into the shared library."
    ),
    "Edit Abbreviation": (
        "Change one abbreviation: its trigger words, its expansion, or how it "
        "behaves -- which keys fire it, what is spoken, whether a sound "
        "plays, which programs it works in. Insert Variable, Alt V, adds any "
        "piece of template syntax. OK says any problem or conflict first, then "
        "saves the change into the shared library."
    ),
    "Quick Insert": (
        "Pick an abbreviation and Inkwell types its expansion into the "
        "window you were just working in -- the way to use an entry set to "
        "expand only manually, or one whose trigger you cannot recall. "
        "Each row says how many lines it types and what it asks; Review shows "
        "exactly what will be typed first. "
        "Filter, choose, press Enter; focus returns to where you were and "
        "the text is typed there, and only there. If there is nowhere to type, the "
        "expansion is copied to the clipboard instead."
    ),
    "Text Not Typed": (
        "The text was kept, not typed, because the focus is not in the field "
        "you started in, or that field refused it. Insert goes back to that "
        "field and types it there; Copy puts it on the clipboard; Escape lets "
        "it go."
    ),
    "Duplicate Abbreviation": (
        "A copy of the abbreviation you chose, to change before it is saved: "
        "give it its own trigger word. OK adds it to the shared library; "
        "Cancel adds nothing."
    ),
    # -- the abbreviation windows QUILL and QUILL Lite share (quill/ui/abbreviation_*)
    "Insert Variable": (
        "Name the part of the expansion you are inserting, such as what a box is "
        "called or how far from today a date starts. Each box starts with a "
        "suggestion; Insert puts it in the expansion at the caret."
    ),
    "Programs": (
        "The programs this abbreviation, or every abbreviation in a group, expands "
        "in: type a name or pick one that is running, then Add. An empty list means "
        "every program."
    ),
    # -- subscribed libraries (IW-LIB, quill/ui/abbreviation_librar*_dialog.py)
    "Abbreviation Libraries": (
        "The libraries you subscribe to, in the order they are used after your own "
        "abbreviations: a file you were sent, a folder on a share, a web address checked "
        "once a day, or one of Inkwell's own. Subscribed entries are read-only; your own "
        "always win, and a library higher in the list wins over one below it."
    ),
    "Library Entries": (
        "Every entry in one subscribed library, read-only. Copy to My Abbreviations makes "
        "an editable copy that is yours and wins from then on; in a team library on a "
        "folder you can write to, Edit Shared Entry changes it for everybody without "
        "ever overwriting somebody else's change."
    ),
    "Subscribe to File": (
        "Choose the library file to subscribe to, such as one in a shared OneDrive or "
        "Dropbox folder. Inkwell watches it and says what changed when it does."
    ),
    "Subscribe to Folder": (
        "Choose the library folder to subscribe to: the one holding inkwell-library.txt "
        "and abbreviations.json, such as a folder on the office network share."
    ),
    "Subscribe to Web Address": (
        "Type the https address of the library. Inkwell asks before it fetches anything, "
        "then checks it once a day and whenever you press Check Now."
    ),
    "Check This Address?": (
        "Inkwell asks before its first request to a library's web address: Yes subscribes "
        "and checks it once a day; No fetches nothing."
    ),
    "Allow Keys": (
        "Some entries in this library press keys or wait. They stay off until you allow "
        "them for this library, because a key such as Enter can send a form."
    ),
    "Built-in Libraries": (
        "Choose one of Inkwell's own libraries to add: Markdown, HTML, or Folders, which "
        "types the real paths of your Downloads, Documents and other folders."
    ),
    "Community Libraries": (
        "The reviewed libraries on the QUILL site. Inkwell asks before fetching the list; "
        "the one you pick is checked once a day and must be signed by QUILL."
    ),
    "Edit Shared Entry": (
        "Change what this entry types in the shared team library, for everybody "
        "subscribed. If somebody changed it since you opened the list, nothing is "
        "overwritten and you are told what it says now."
    ),
    "Export Group as Library": (
        "Choose the group to share as a library. Next you name it, choose a folder and "
        "give it a version; raising the version later updates everybody subscribed."
    ),
    "Library Name": "The name people see for this library when they subscribe to it.",
    "Folder to Export the Library Into": (
        "Choose where the library is written, such as a shared folder; Inkwell makes a "
        "folder named after the library inside it."
    ),
    "Library Version": (
        "The library's version, numbers and dots such as 1.4.0. Raise it each time you "
        "export, so everybody subscribed is told what changed."
    ),
    "Abbreviation Groups": (
        "Every group, which is the Category you give an abbreviation, with whether it "
        "is on and where it works. Space turns a whole group off or on without "
        "deleting anything; Programs sets where every entry in it works. Conflicts "
        "lists every trigger two abbreviations share, or that starts another."
    ),
    "Import Abbreviations": (
        "Choose where to import from: any supported file, a Quill Inkwell or QUILL "
        "backup, one of the listed programs, or Microsoft Word's AutoCorrect list. "
        "A program marked needs a sample file cannot be imported yet, and says why. "
        "Nothing changes until you press Import on the preview."
    ),
    "Import Preview": (
        "What the import will do before it does it: the summary first, then every "
        "entry left out and why, and every trigger you already have. Choose the group "
        "they go into and what to do about a trigger you already use, then Import. "
        "Undo Last Import in Manage Abbreviations takes it all back in one step."
    ),
    "Inkwell Statistics": (
        "How much Quill Inkwell has typed for you, as plain text to read line by line: "
        "this week's expansions and the minutes of typing they saved at 50 words a "
        "minute, your most-used abbreviations, and those not used in 90 days, to tidy "
        "a long library. It stays open while you work; it keeps counts only, never "
        "what was typed."
    ),
    "Suggestions from Your Typing": (
        "The phrases you type often, each typed at least 5 times in 14 days, the most "
        "often first. Choose one, change the proposed abbreviation if you like, then "
        "Make Abbreviation to add it to the library QUILL shares, Not This One so it is "
        "never suggested again, or Not in This Program to stop learning where it was "
        "typed. Close leaves the rest for later. This window never opens by itself: a "
        "new suggestion only plays a sound."
    ),
    "What Inkwell Has Learned": (
        "Everything Quill Inkwell keeps from your typing, as plain text: where it "
        "learns, whether it is paused, every phrase kept in words with how often and "
        "where you typed it, how many phrases are only scrambled numbers, and where the "
        "encrypted file is. Nothing here is sent anywhere. Forget Everything Learned, in "
        "the same menu, empties it."
    ),
    "Forget Everything Learned": (
        "Whether to forget every phrase and answer Quill Inkwell learned from your "
        "typing. No is the default and forgets nothing; Yes empties the store and "
        "learning starts again from nothing."
    ),
    "Review Before Typing": (
        "The abbreviation you chose, exactly as it will be typed: dates worked out, "
        "and keys, waits and the cursor said in brackets. Insert types it, asking any "
        "questions first; Back returns to the list with nothing typed."
    ),
    # -- the Template Builder (quill/ui/template_builder_*.py) --------------------
    "Template Builder": (
        "Build a template step by step, without typing any template code. Type the "
        "words that stay the same; where something changes each time, put the cursor "
        "there and choose Add something that changes each time. Each piece shows in "
        "square brackets and in the Pieces list, and the Preview shows what it would "
        "type with sample answers and today's date. Finish shows the result before "
        "the template is used."
    ),
    "Add Something That Changes": (
        "Choose the kind of piece to add: a question, the date or time, a section, a "
        "calculation, repeated rows, another entry, keys, formatting, or something "
        "from elsewhere. Each says what it does, with an example below. Enter goes on "
        "to that kind's questions."
    ),
    "Question to Ask": (
        "A question the fill-in form asks each time the entry is used: name it, and "
        "choose one line, several lines, a number, a date, or a choice from a list "
        "you write. It can start with an answer, or with the answer given last time."
    ),
    "Date or Time": (
        "Today's date, the time, or both, worked out when the entry is used: today, "
        "a day some days, weeks or workdays away, or a weekday such as next Monday. "
        "Write it as shows each way of writing it, including 12-hour and 24-hour time."
    ),
    "Optional Section": (
        "A section typed only when its check box is checked in the fill-in form. Name "
        "the check box and say whether it starts checked; the text you type inside the "
        "section afterwards is what it includes."
    ),
    "Section That Depends on an Answer": (
        "A section typed only when a question has a particular answer, or is answered "
        "at all, with other text for any other answer if you want it."
    ),
    "Calculation": (
        "A number worked out from answers in the fill-in form: one answer times, "
        "plus, minus or divided by another, the total of an answer over every row, "
        "or a formula you write."
    ),
    "Repeated Rows": (
        "A block the fill-in form can add again and again with Add another, such as "
        "invoice lines or attendees. Questions put inside it are asked for each row."
    ),
    "Another Abbreviation or Snippet": (
        "Puts another abbreviation's or snippet's text here, with its questions, so "
        "something like a signature is kept in one place and used in many."
    ),
    "Keys to Press": (
        "A key to press, such as Tab, Shift+Tab or Enter, or a moment to wait, so one "
        "entry can fill several boxes of a form. An entry that presses keys is used "
        "from Quick Insert only, and Backspace does not take it back."
    ),
    "Formatting": (
        "Bold, italic, underline, a link or a list, pasted where a program can take "
        "formatting, such as mail and Word; elsewhere the words are typed plainly."
    ),
    "Something From Elsewhere": (
        "Where the cursor is left after typing, the text on the clipboard, or your "
        "Windows user name, put in when the entry is used."
    ),
    "Template Code": (
        "A piece written in template code the builder has no step for, shown exactly "
        "as the template has it, to change by hand."
    ),
    "Finish the Template": (
        "The template before it is used: a one-line summary, what it types with "
        "sample answers, the template read in words, any problems, and its code. "
        "Use This Template returns it; Back goes back to the builder."
    ),
    "Try With My Own Answers": (
        "The fill-in form the template asks, to answer as you would when using it. "
        "Insert shows what your answers would type; nothing is typed anywhere, and "
        "no answer is remembered."
    ),
    "Result With Your Answers": (
        "Exactly what your answers would type, keys said in words. Close goes back to "
        "the Template Builder."
    ),
    # -- moving computers (quill/apps/inkwell_family.py) -------------------------
    "Back Up Family Settings": (
        "Choose where to save one zip file with the settings of every QUILL app on "
        "this computer, Quill Inkwell's and your abbreviations among them. Caches, "
        "logs and recordings are left out, and so are passwords and keys."
    ),
    "Restore Family Settings": (
        "Choose a family settings backup to read back. You are told which apps it "
        "changes and asked to close any other QUILL app first; No is the default, and "
        "even after Yes nothing is written until a QUILL app next starts with no other open."
    ),
    # -- the AI (codex.md Phase 3, quill/apps/inkwell_ai.py) ---------------------
    "Ask": (
        "A conversation about your abbreviations, on whichever AI is in use: each "
        "abbreviation by name and expansion, most used first, goes with every "
        "message, and nothing you type in other programs ever does. Type in Your message and send "
        "it with Enter, or Control+Enter if you chose that; the reply is read aloud and added to "
        "the "
        "conversation above. Quick questions holds What do I type most? and a few more."
    ),
    "Choose a Document": (
        "Pick the document Suggest Abbreviations reads: plain text, Markdown, Word "
        "or rich text. Nothing is sent yet; you are asked first, and Cancel sends nothing."
    ),
    "Send the Document?": (
        "Whether the text of the document you picked goes to the AI in use, and how "
        "much of it. The file's name and folder stay on this computer. No is the "
        "default and sends nothing."
    ),
    "Suggest Abbreviations": (
        "The abbreviations the AI suggested from your document, one check box each, "
        "all starting cleared. Check the ones you want and press OK to add them to "
        "the library QUILL shares; Cancel adds none. An abbreviation you already "
        "have is never suggested, so nothing here can replace one of yours."
    ),
    "Choose Your AI": (
        "Choose where Quill Inkwell's AI comes from: QUILL's free AI, your ChatGPT "
        "plan, GitHub Copilot, Codex or your own key. Quill Inkwell signs in on its "
        "own, as QUILL Inkwell. The list says which is in use; Enter uses the selected "
        "one or signs in to it, and Delete signs a signed-in one out."
    ),
    "Sign In to Your AI": (
        "Sign in to the AI you chose. Open the Page takes you to its sign-in page; "
        "approve there, and this closes itself once you are signed in."
    ),
    # -- the clipboard -----------------------------------------------------------
    "Clipboard History": (
        "What you copied in any program, newest first, kept while the clipboard "
        "history is on. Type in Search to narrow the list. On an entry, Enter pastes "
        "it where you were working, Space marks it, full stop unmarks it and slash "
        "clears every mark; Paste in Order then pastes the marked entries one per "
        "Ctrl+V, and Combine joins them. Ctrl+K opens a web address in your browser "
        "and Ctrl+E shows a file or folder in File Explorer. Pictures are listed by "
        "their size and shape. When Clipman is on this computer, its entries follow "
        "Inkwell's, read from Clipman as the window opens; F5 reads them again, and "
        "nothing is written back. The Applications key lists everything else."
    ),
    "Name Entry": (
        "A name for a clipboard history entry. The name is said instead of the "
        "entry's first words. Leave it empty to remove the name."
    ),
    "Combine Marked Entries": (
        "Choose what goes between the marked entries when they are joined into one. "
        "The joined text is copied to the clipboard."
    ),
    "Clear the Clipboard History": (
        "Confirms deleting every entry in the clipboard history. Pinned entries are "
        "kept. No is the default."
    ),
    "Turn Off Clipboard History": (
        "Confirms turning off the clipboard history, which deletes everything it "
        "kept, pinned entries too. No is the default."
    ),
    "Clipman Is Running": (
        "Clipman already keeps a clipboard history on this computer. Keep Using "
        "Clipman leaves the history to Clipman, so you are not keeping two; Let "
        "Inkwell Keep It Too turns on Inkwell's history as well."
    ),
    "Clipman Password": (
        "Clipman keeps its history behind a password. Type it to import Clipman's "
        "history into Inkwell's, or to see Clipman's entries in Clipboard History. "
        "Inkwell does not keep it: an import uses it once, and the history window "
        "holds it only until it closes."
    ),
    "Clipman Entries": (
        "Entries you copied inside Clipman are on the clipboard. Make Abbreviations "
        "turns the named ones into Quick Insert abbreviations; Add to History adds "
        "them all to Inkwell's clipboard history."
    ),
    "Choose a Clip Slot": (
        "The twelve clip slots, the same ones as QUILL's Copy Tray, each with its "
        "name and first words or empty. Choose one and press Enter."
    ),
    "AI Usage": (
        "How much each AI you have set up has been used, one sentence each, and whose "
        "count it is. Manage Usage opens the selected one's own page."
    ),
    "Update downloaded": (
        "A new Quill Inkwell is on disk and ready. Install and restart now "
        "applies it and relaunches -- your abbreviations and settings are "
        "kept -- or Open folder shows you the installer to run later."
    ),
}

PURPOSES.update({
    # The tools for the text in any program (IW-SPELL, IW-SEL, IW-WRITE, IW-CMD).
    "Symbols and Emoji": (
        "Every emoji and symbol, found by name: type part of a name, such as check, "
        "arrow or euro, and Enter inserts the highlighted one where you were typing. "
        "With the search empty, your favourites and the symbols you used last."
    ),
    "Insert by Alt Code": (
        "Type an Alt code, such as 0233 for e acute, and Enter inserts its character "
        "where you were typing. The list holds your favourites, your own codes and "
        "the usual ones, each with its character's name."
    ),
    "Notes for Programs": (
        "Your own note for each program, by its file name. The Inkwell key and F, "
        "in that program, shows the note: what its keys are, or how you set it up."
    ),
    "Ask Inkwell How To": (
        "Ask how to do something in your own words. The answer comes from Quill "
        "Inkwell's user guide on this computer, under the name of its section."
    ),
    "Review Each Change": (
        "Every change the AI made to your text, word by word, each accepted or "
        "rejected. Space switches the highlighted one; Apply puts back your text "
        "with only the accepted changes."
    ),
    "Saved Prompts": (
        "Your own AI prompts, by name: add, edit or delete them. Each can be run on "
        "a selection in any program with the Inkwell key and R."
    ),
    "Change Case": (
        "The case to give the text you selected: UPPERCASE, lowercase, Title Case or "
        "Sentence case. Enter changes it in place, in the program you were in."
    ),
    "Copy a Table": (
        "What to copy from the table you were in, as plain text: the whole table, "
        "your row, your column, your cell, or the column headers."
    ),
    "AI on the Selection": (
        "What the AI should do with the text you selected: a rewrite, a summary, a "
        "translation, a reply, one of your saved prompts, or your own words."
    ),
    "Letters After the Inkwell Key": (
        "Every command after the Inkwell key with its letter now. Enter gives the "
        "highlighted command another letter, digit, function key or Delete."
    ),
    "Inkwell Key": (
        "Type the key that starts an Inkwell command, or press Record Key and press "
        "it. Any key or combination, such as F12 or the grave accent; leave the box "
        "empty for none."
    ),
})

#: Purposes for windows whose titles carry live data, matched by prefix.
PREFIX_PURPOSES: tuple[tuple[str, str], ...] = (
    (
        "Viewing ",
        "One abbreviation's text, read-only, in a window that stays open while you "
        "work in other programs. Read it line by line, copy all or part of it, and "
        "close it: viewing it again from Quick Insert opens it at the line you left.",
    ),
    (
        "Word: ",
        "The word just before your cursor in the program you were in: its letters, "
        "its phonetic spelling, its syllables, whether it is spelled right and what "
        "it means, from the dictionary and thesaurus on this computer. The second "
        "list holds its synonyms and opposites; Enter puts the highlighted one in "
        "place of your word.",
    ),
    (
        "Quick Note, ",
        "A note, titled with the date and time it was started. Type it and choose "
        "Save: it is kept as a text file in Quill Notes in your Documents folder, "
        "which QUILL opens. Escape closes it without saving.",
    ),
    (
        "AI: ",
        "What the AI in use wrote for the text you selected, read-only. Replace the "
        "Selection puts it in place of yours, Review Each Change goes through it "
        "word by word, and Copy copies it. Nothing changes until you choose.",
    ),
    (
        "Help:",
        "This is the help window itself: the control you were on first, then "
        "what the window you were in is for. Escape returns you to it.",
    ),
)

#: The honest fallback for a surface the catalogue does not know. The gate
#: keeps this from being reachable from any surface in Inkwell's own tree; it
#: exists so a brand-new window -- or the fill-in prompt, whose title is the
#: abbreviation being expanded -- still answers F1 with something true rather
#: than nothing.
GENERIC_PURPOSE = (
    "A Quill Inkwell window. Tab moves between its controls, Escape closes "
    "it, and F1 on any control explains that control."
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
