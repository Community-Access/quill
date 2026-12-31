"""What every QUILL Scan window is *for* -- the F1 help's opening paragraph.

Quill Radio authored the first of these catalogues (2026-08-23) and every
QuillVille app followed, but QUILL Scan activated the shared F1 engine with no
resolver, so every Scan window answered F1 with the generic sentence. This is
Scan's half: the wx-free catalogue of surface purposes keyed by window title,
composed by :mod:`quill.ui.app_context_help` exactly as the siblings' are.

Keyed by **window title**, for the same reasons as the siblings: the title is
the one identity a window already announces, and it is what a person quotes
back in a bug report. A title with live data in it ("Edit scanner profile:
Letters", "Compare OCR models, page 3") resolves through
:data:`PREFIX_PURPOSES`.

The catalogue is **gated** (GATE-SCAN-HELP, ``quill/tools/scan_help_audit.py``):
every ``wx.Frame``/``wx.Dialog`` title constructed in ``quill/apps/scan*.py``
must resolve here, so a new Scan window cannot ship without saying what it is
for.

Wording rules, unchanged from Radio's:

* One to three sentences. The first says what the window is for; the rest say
  what somebody actually does there, or the one fact that saves a support email.
* Address the person ("your pages"), never the developer.
* No key-by-key tours: the control section below the purpose covers the
  control under focus, and the menu labels carry every shortcut.
"""

from __future__ import annotations

#: Surface purposes by exact window title.
PURPOSES: dict[str, str] = {
    # -- the main window ---------------------------------------------------------
    "QUILL Scan": (
        "QUILL Scan turns paper, photos and PDFs into text you can read, correct and "
        "save. Choose a scanner and press F5 to scan, or add pages from a camera, a "
        "phone or a file; each page is read on this computer and its text appears "
        "beside the page list. Every command is on the menu bar, by what it works on: "
        "File, Edit, View, Scan, Page, Read and Batch."
    ),
    "About QUILL Scan": (
        "Which version of QUILL Scan is running, and where it comes from. Close returns "
        "you to your pages."
    ),
    "QUILL Scan status": (
        "What Scan is doing now, which reading model is chosen, and which one read the "
        "current page. Copy Text puts the current page's text on the clipboard."
    ),
    "QUILL Scan Preferences": (
        "Choose the OCR model that reads your pages, and set up or remove the optional "
        "ones. Reading stays on this computer, and nothing downloads until you choose "
        "Set Up Model. The Tesseract and Docling settings below say where those engines "
        "are and which languages they read."
    ),
    "Library and processing settings": (
        "Where saved sessions are kept, how much disk space Scan leaves free, how many "
        "threads reading uses, and how Braille files are laid out. None of these change "
        "or delete your originals."
    ),
    "Experimental Features": (
        "Enable or disable optional features that are still being tested. "
        "Business Cards to Contacts reads locally and requires review before saving."
    ),
    "Business Cards to Contacts (Experimental)": (
        "Choose a card source, read and review the contacts, then explicitly export vCard files. "
        "Nothing is sent to AI or an address book."
    ),
    "Rescan business card": (
        "Replace only the selected contact review image from a flatbed or a picture. "
        "The original Scan page and other contacts are unchanged."
    ),
    "Choose business card image": "Select a new photograph of one business card for review.",
    "Read card text": (
        "Compare the recognized text, field sources and uncertainty with your editable contacts."
    ),
    "Save contacts": "Choose a new vCard file. Existing files are never overwritten.",
    "Choose contact export folder": "Choose an existing folder for one file per reviewed contact.",
    # -- getting pages -----------------------------------------------------------
    "Capture from camera": (
        "Take pages, or a picture of your face, with a camera connected to this "
        "computer. Choose the camera and what to capture; Scan guides you until the "
        "page is in view, then straightens it, adds it and reads it."
    ),
    "Receive from phone": (
        "Send photos and files from your phone to Scan over your Wi-Fi. Open the address "
        "shown, or scan its QR code, in the phone's browser, then take or choose pictures "
        "and send them. They arrive as pages here; the code changes each time this "
        "window opens."
    ),
    "Read selected pages": (
        "Check any pages to read locally, including non-contiguous completed pages. "
        "Retry text is held for review without replacing existing OCR or corrections."
    ),
    "Export page images": (
        "Choose pages by checking them and review the summary. Images are exported "
        "in their original order with the working image orientation."
    ),
    "Export page text": (
        "Check pages and review the selection. Export includes corrected text "
        "in original page order, retaining blank page positions."
    ),
    "Connected phone photos": (
        "Import photos from a phone connected to this computer by cable. Unlock the "
        "phone and allow access, find the device, then check the photos you want. "
        "Originals on the phone are never changed."
    ),
    "Perspective Connect jobs": (
        "Pages and text waiting for you in Perspective Connect. Sign in, choose a "
        "workspace, and open a job to bring its pages into Scan, or send the current "
        "text back."
    ),
    "Scanner profiles": (
        "Named sets of scanner and reading choices, so a kind of document always scans "
        "the same way. Choose a profile to edit, copy, rename, delete or use it; Save "
        "current as new keeps the scanner and choices you have now."
    ),
    "Add watch folder": (
        "Choose a folder for Scan to watch, such as a synced phone camera folder, and "
        "what happens to the files that arrive in it. Delivery is manual unless you "
        "turn on automatic delivery; source files always stay where they are."
    ),
    "Scan watch folders \N{EM DASH} staging preview": (
        "The folders Scan watches and the files it has found in them. Add or remove "
        "folders, pause or resume watching, and deliver a ready item to your pages. "
        "Nothing is read automatically, and source files stay where they are."
    ),
    "Separate document import results": (
        "What happened to each file you imported as a separate document: saved, "
        "skipped or failed, and why. Close returns you to Scan."
    ),
    "Add a folder": (
        "The folder you chose has folders inside it with files Scan can read. Choose "
        "whether to add those too."
    ),
    # -- the page ----------------------------------------------------------------
    "Page labels": (
        "Choose what each row of the page list says after its page number, and in what "
        "order. Add an item, move it up or down, or remove it."
    ),
    "Check this PC": (
        "A report of what this computer has for Scan: its reading models, Tesseract, "
        "scanners and camera access, one fact to a line. Copy All puts it on the "
        "clipboard for a support message."
    ),
    "Page metadata and bookmark": (
        "The current page's title, author, description, language, category, tags and "
        "bookmark. They are saved with the session and go into exported files that "
        "carry them."
    ),
    "Review mail fields": (
        "Fields Scan found in the page's text, such as who a letter is from, a due date "
        "or an amount. Check and correct every value; none is accepted automatically, "
        "and Show source in page text finds the words each came from."
    ),
    "Review safe copy": (
        "Check a shareable copy of the page before it is saved: its size, what is "
        "blacked out, and the alternative text it will carry. Cancel saves nothing."
    ),
    "Review table": (
        "Move through the table Scan found on this page one cell at a time, and correct "
        "a cell's text. The row and column of the cell you are on are shown above it."
    ),
    "Clean up image": (
        "Lighten, straighten or raise the contrast of the page's picture so it reads "
        "better. "
        "Changes go to a working copy on this computer; the original scan is kept."
    ),
    "Local border diagram": (
        "How much margin the page has on each side, worked out on this computer. It "
        "describes framing only, not blur, glare or text, and nothing is sent anywhere."
    ),
    "Adjust proposed mask": (
        "Set where the blacked-out area on a card side goes in the share copy, in "
        "percent of the side. Accept keeps it; Cancel leaves the copy unmade."
    ),
    "Description wording": (
        "Change what Scan asks for when it describes a page as each type, such as a "
        "photo or a chart. Reset This Type puts back Scan's own wording."
    ),
    "Diagnose blank page": (
        "Why Scan judged this page blank, from its measurements, and what to try next. "
        "You can copy or save the report, or read the page anyway."
    ),
    "Save diagnostic files": (
        "Save the blank-page report and its measurements to a folder you choose, to "
        "send with a support message. The page picture is left out unless you check it; "
        "nothing is sent anywhere."
    ),
    "Failed recognition jobs": (
        "Pages that background reading could not read after three tries. Retry queues a "
        "page again; Remove forgets the job and keeps the page."
    ),
    "Export as PDF": (
        "Choose what kind of PDF to make from your pages, such as searchable text over "
        "the picture or the pictures alone, then choose its file name."
    ),
    "Scan session library": (
        "Search, open, back up and restore the sessions you have saved. Searches cover "
        "corrected page text and page details; trash can be emptied only here."
    ),
    "Misspellings": (
        "Every word on this page the dictionary does not know, in reading order. Choose "
        "one to go to it in the page text."
    ),
    "Spelling suggestions": (
        "Spellings for the word at the caret. Choose one to replace the word in the page "
        "text; Escape leaves it as it is."
    ),
    "Picture Maker": (
        "Make a picture from a description, or a new version of a page, with your own "
        "OpenAI or Gemini key, and have each version checked. Add as a page keeps the "
        "one you want; nothing replaces a page, and every send is approved first."
    ),
    # -- the online and AI reviews ----------------------------------------------
    "Review online OCR request": (
        "Check the pixels that would be sent for online reading, beside the text Scan "
        "already read locally. Nothing leaves this computer until you check the approval "
        "box and send; Cancel keeps the page local."
    ),
    "Compare online OCR": (
        "The text Scan has now beside what the online service read. Choose whether the "
        "online reading replaces it; Cancel keeps your current text."
    ),
    "Review AI quality check": (
        "Check the masked card picture before it goes to an AI for a quality check. "
        "Only the picture shown is sent, and only after you approve it; Cancel sends "
        "nothing."
    ),
    "Check redacted copy with AI": (
        "Have an AI check a card side's masked copy for framing: upright, cut-off "
        "corners, glare and blur. Choose what to send; nothing goes until you approve "
        "it, and the answer says nothing about what the card says."
    ),
    "Suggest Table Structure with AI": (
        "The AI's suggestion for how the table on this page is laid out. Read it, then "
        "correct the table yourself in Review table."
    ),
    "Verify Mail Fields with AI": (
        "The AI's check of the fields Scan found on this letter or bill. Use it to "
        "decide what to correct in Review mail fields."
    ),
    "Ask AI Across Saved Sessions": (
        "The AI's answer to your question about the sessions in your library, from "
        "their saved text."
    ),
}

# Release channels: the shared windows (quill/ui/updates) take their titles and
# purposes from one place, so a title can never ship without its F1 paragraph.
from quill.core.updater.wording import window_titles as _channel_windows  # noqa: E402

PURPOSES.update(_channel_windows("QUILL Scan"))

#: Titles with live data after a fixed start, checked in order after an exact
#: match fails.
PREFIX_PURPOSES: tuple[tuple[str, str], ...] = (
    (
        # "Edit scanner profile: Letters".
        "Edit scanner profile:",
        "Change one scanner profile's acquisition and recognition choices, such as its "
        "kind, colour, book sides, languages and reading model. OK saves the profile; "
        "Cancel leaves it as it was.",
    ),
    (
        # "Compare OCR models, page 3".
        "Compare OCR models",
        "Read what each OCR model made of this page, side by side with the differences. "
        "Nothing changes unless you choose Use This Result, or use a single line.",
    ),
    (
        # "Compare OCR Results with AI, page 3".
        "Compare OCR Results with AI",
        "The AI's comparison of what the OCR models read on this page, and which reading "
        "it thinks is right. Your page text is not changed.",
    ),
    (
        # "Ask About This Page, page 3".
        "Ask About This Page",
        "Ask an AI a question about the current page's picture and read its answer. "
        "The picture is sent only when you approve the request; nothing on the page "
        "changes.",
    ),
    (
        # "Explain Handwriting, Chart or Diagram, page 3".
        "Explain Handwriting, Chart or Diagram",
        "Ask an AI to explain handwriting, a chart or a diagram on the current page, "
        "and read its answer. The picture is sent only when you approve the request.",
    ),
    (
        # "Page 3 information" (Page, Page information).
        "Page ",
        "Everything Scan knows about this page, one fact to a line: its picture size, "
        "how it was turned, which model read it and how many lines are worth checking. "
        "Copy All puts it on the clipboard.",
    ),
    (
        "Help:",
        "This is the help window itself: the purpose of the window you were in, then "
        "the control you were on. Escape returns you to it.",
    ),
)

#: The honest fallback for a surface the catalogue does not know. The gate
#: keeps every Scan-built window from reaching it; it exists so a shared or
#: brand-new window still answers F1 with something true rather than nothing.
GENERIC_PURPOSE = (
    "A QUILL Scan window. Tab moves between its controls, Escape closes it, and F1 on "
    "any control explains that control."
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


__all__ = [
    "GENERIC_PURPOSE",
    "PREFIX_PURPOSES",
    "PURPOSES",
    "is_known_title",
    "purpose_for_title",
]
