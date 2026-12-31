"""Say why a QUILL Scan command cannot run, instead of dimming it (qs.md Part 2).

A dimmed menu row says only "unavailable", and a dimmed row's shortcut does
nothing at all, so a listener is left guessing. Scan keeps its own rows enabled
and, when one cannot run, says why and what to do next in one sentence.

Each command names the conditions it needs, in the order a person would fix
them; the first that fails is the sentence spoken. Being busy comes first for
every command except Stop, because nothing else can start until Scan is free.
The AI rows are not here: the family AI menu dims and explains them itself.
"""

from collections.abc import Callable
from typing import Any

from quill.io.scanning.inbox import needs_ocr
from quill.io.scanning.session import MAX_PAGES

BUSY = "Scan is still working. Press Escape to stop it, or wait until it finishes."
FALLBACK = "That is not available right now."
BUSINESS_CARDS_OFF = (
    "Enable Business Cards to Contacts in Scan, Experimental Features first; "
    "recognition and review stay on this computer."
)
#: Said wherever F5 or a scanner row finds no scanner: files need none, and a
#: listener who only ever pressed F5 would not otherwise learn that.
WITHOUT_SCANNER = (
    "PDFs, pictures and documents open without a scanner: choose Batch, Add files (Ctrl+Shift+O)."
)


def _scanner_chosen(window: Any) -> bool:
    import wx

    return bool(window.scanners.GetSelection() != wx.NOT_FOUND)


def _scanner_message(window: Any) -> str:
    if window.scanners.GetCount() == 0:
        return (
            "No scanner was found. Check that it is on and connected, then press F4. "
            + WITHOUT_SCANNER
        )
    return "Choose a scanner in the scanner list first."


def _sides(window: Any) -> list[Any]:
    return list(window.sides())


def _sensitive(page: Any) -> bool:
    from quill.apps.scan_revise import page_is_sensitive

    return page_is_sensitive(page)


def _message(text: str) -> Callable[[Any], str]:
    return lambda _window: text


NO_PAGE = "There is no page yet. Press F5 to scan one, or choose Batch, Add files (Ctrl+Shift+O)."
NO_BLANK = (
    "No page has been judged blank. Diagnose blank page explains a page Scan skipped "
    "as blank, or one that looked blank and was read with no text found."
)

#: name -> (is met, the sentence when it is not)
CONDITIONS: dict[str, tuple[Callable[[Any], bool], Callable[[Any], str]]] = {
    "blank": (lambda w: w.blank_target() is not None, _message(NO_BLANK)),
    "business_cards_opt_in": (
        lambda w: bool(w.options.experimental_business_cards),
        _message(BUSINESS_CARDS_OFF),
    ),
    "page": (lambda w: w.current is not None, _message(NO_PAGE)),
    "pages": (lambda w: bool(w.pages), _message(NO_PAGE)),
    "two_pages": (
        lambda w: len(w.pages) > 1,
        _message("There is only one page, so there is nowhere to move it."),
    ),
    "room": (
        lambda w: len(w.pages) < MAX_PAGES,
        _message(f"This session has its {MAX_PAGES} pages. Save it and start a new one."),
    ),
    "scanner": (_scanner_chosen, _scanner_message),
    "default_set": (
        lambda w: bool(w.preferred),
        _message("No default scanner is set, so there is nothing to clear."),
    ),
    "text": (
        lambda w: bool(getattr(w.current, "corrected", "")),
        _message("This page has no text yet. Read it again, or type in the text box."),
    ),
    "image_history": (
        lambda w: bool(w.current and w.image_change_to_undo(w.current)),
        _message("This page's picture has not changed, so there is nothing to undo."),
    ),
    "image_changed": (
        lambda w: bool(w.current and (w.current.replacement is not None or w.current.turns)),
        _message("This page already shows the image as scanned."),
    ),
    "retry_text": (
        lambda w: bool(w.current and w.current.candidate is not None),
        _message(
            "There is no second reading of this page yet. Choose Read this page again "
            "first; when the result differs, this command lets you use it."
        ),
    ),
    "recovery": (
        lambda w: w.recovery_found is not None,
        _message("There is no interrupted session to recover."),
    ),
    "find_origin": (
        lambda w: w.find_origin is not None,
        _message(
            "You have not moved to a match on another page, so there is nowhere to go back to."
        ),
    ),
    "move_history": (
        lambda w: bool(w.move_history or (w.current and w.current.image_undo)),
        _message("No pages have been moved or removed, so there is nothing to undo."),
    ),
    "not_card": (
        lambda w: w.current_page_scribe_allowed(),
        _message("This page is a card side. Card sides stay on this computer."),
    ),
    "not_sensitive": (
        lambda w: w.current is not None and not _sensitive(w.current),
        _message("This page is a card side. Card sides are never sent to an AI."),
    ),
    "sides": (
        lambda w: bool(_sides(w)),
        _message(
            "This page is not a card side. Start a card pair with this page as the front first."
        ),
    ),
    "no_sides": (
        lambda w: not _sides(w),
        _message("This page is already a card side."),
    ),
    "front_alone": (
        lambda w: len(_sides(w)) == 1 and _sides(w)[0].side == "Front",
        _message("Choose the back once a pair has its front, and before it has a back."),
    ),
    "pair": (
        lambda w: len(_sides(w)) == 2,
        _message("Swapping needs both sides of the pair. Choose the back first."),
    ),
    "scribe_started": (
        lambda w: bool(w.scribe_jobs_started),
        _message("No Scribe conversions have started on this computer yet."),
    ),
    "running": (
        lambda w: w.handle is not None or w.ocr_cancel is not None,
        _message("Nothing is running, so there is nothing to stop."),
    ),
    "ai": (
        lambda w: bool(getattr(w, "_scan_ai_can_act", False)),
        _message("No AI is set up yet. In the AI menu, Choose Your AI sets one up."),
    ),
    "waiting": (
        lambda w: any(needs_ocr(p) for p in w.pages),
        _message("No pages are waiting to be read."),
    ),
}

#: command key -> the conditions it needs, in the order to fix them. Every key a
#: Scan menu row has is listed (a test holds that), and "idle" is implied.
NEEDS: dict[str, tuple[str, ...]] = {
    # File
    "new_session": (),  # says itself when there is nothing to clear
    "open": (),
    "session": ("pages",),
    "recover": ("recovery",),
    "recovery_keep": (),
    "text": ("text",),
    "image": ("page",),
    "share": ("page",),
    "alt_text": ("page",),
    "document_text": ("pages",),
    "pdf": ("pages",),
    "working": ("page",),
    "revise": ("page", "not_sensitive", "ai"),
    "all_pages": ("pages",),
    "scribe_page": ("page", "not_card"),
    "scribe_file": (),
    "family_backup": (),  # chooser and shared backup report their own outcomes
    "family_restore": (),  # the shared command checks and confirms the restore
    "exit": (),
    # View
    "editor": (),
    "next_area": (),
    "previous_area": (),
    "paste_picture": ("room",),
    "phone_folder": (),
    "page_info": ("page",),
    "scan_key": (),
    "check_pc": (),
    "face_model": (),
    "describe": ("page", "ai", "not_sensitive"),
    "description_type": (),
    "description_wording": (),
    "copy_described": ("page",),
    "save_described": ("page",),
    "batch_report": ("page",),
    "page_labels": (),
    "copy_text": ("text",),
    "copy_status": (),
    "scribe_jobs": ("scribe_started",),
    "status": (),
    "repeat": (),
    "tray_settings": (),
    "tray_hide": (),
    # Edit's own find rows
    "find_pages": (),
    "find_next": (),
    "find_previous": (),
    "find_back": ("find_origin",),
    # Scan
    "refresh": (),
    "details": (),
    "printers": (),  # Windows Printers and scanners: always opens
    "clear_default": ("default_set",),
    "default": ("scanner",),
    # F5 and Shift+F5 look for a scanner themselves when none is chosen (scan_go).
    "scan": (),
    "get_ocr": (),
    "read_toggle": (),
    "second_toggle": (),
    "turn_toggle": (),
    "place_toggle": (),
    "blank_toggle": (),
    "aloud_toggle": (),
    "sound_toggle": (),
    "background_toggle": (),
    "pause_toggle": (),
    "summary_toggle": (),
    "remove_ask_toggle": (),
    "subfolder_ask_toggle": (),
    "subfolder_include_toggle": (),
    "ai_ask_toggle": (),
    "beta_toggle": (),
    "twain_toggle": (),
    # Perspective Connect (beta): each says itself why it cannot run (scan_connect).
    "connect_jobs": (),
    "connect_send": (),
    "remove_file_toggle": (),
    "ocr": (),
    "compare": ("page",),
    "feeder": (),
    "camera": (),
    "receive_phone": (),
    "connected_phone": (),
    "selfie": (),
    "check": ("page",),
    "mail_review": ("page",),
    "page_metadata": ("page",),
    "left": ("page",),
    "right": ("page",),
    "half": ("page",),
    "review": ("page", "retry_text"),
    "retry": ("page",),
    "next_check": ("page",),
    "next_heading": ("page",),
    "previous_heading": ("page",),
    "add_bookmark": ("page",),
    "next_bookmark": ("page",),
    "previous_bookmark": ("page",),
    "next_sentence": ("page",),
    "previous_sentence": ("page",),
    "text_location": ("page",),
    "picture_location": ("page",),
    "review_table": ("page",),
    "open_quill": ("page",),
    "previous_check": ("page",),
    "spell_word": ("page",),
    # Edit > Spelling: each says itself when the page has no text yet.
    "spelling": ("page",),
    "next_misspelling": ("page",),
    "previous_misspelling": ("page",),
    "spelling_word": ("page",),
    "misspelling_list": ("page",),
    "add_word": ("page",),
    "spell_toggle": (),
    "spelling_language": (),
    "raw": (),
    "timed_scan": (),  # the timed scan handler explains its own prerequisites
    "book_toggle": (),
    "cancel": ("running",),
    "book": (),
    "preset_run": (),
    "preset_save": ("scanner",),
    "online_ocr": ("ai",),
    "import_images": ("room",),
    "folder_documents": (),
    "diagnose_blank": ("blank",),
    "ocr_chosen": ("pages",),  # explicitly chosen pages may include completed readings
    "ocr_all": ("pages", "waiting"),
    "inbox_review": ("pages",),
    "failed_jobs": (),  # says itself when there is no queue to read
    # Page arrangement and card pairs
    "move_page": ("two_pages",),
    "insert_page": ("room",),
    "replace_page": ("page",),
    "crop_page": ("page",),
    "correct_image": ("page",),
    "split_book": ("page",),
    # Image
    "straighten": ("page",),
    "flip_horizontal": ("page",),
    "flip_vertical": ("page",),
    "undo_image": ("page", "image_history"),
    "revert_image": ("page", "image_changed"),
    "rescan_page": ("page", "scanner"),
    "remove_page": ("page",),
    "undo_move": ("move_history",),
    "side_bounds": ("page", "sides"),
    "mask": ("page", "sides"),
    "outline": ("page", "sides"),
    "card_ai": ("page", "sides"),
    "front": ("page", "no_sides"),
    "back": ("page", "front_alone"),
    "swap_sides": ("page", "pair"),
    "pair_pdf": ("page", "sides"),
    "page_images": ("pages",),
    "save_library": ("pages",),
    "session_library": (),
    "watch_folders": (),
    "scanner_profiles": (),
    "scan_settings": (),
    "experimental_cards": (),  # idle is enough to change this opt-in
    # The handler checks the chosen source and local OCR engine; a page is not
    # required when the listener chooses to scan a new flatbed image.
    "business_cards": ("business_cards_opt_in",),
    "data_folder": (),  # the shared dialog checks and explains the selected folder
    # Help
    "help": (),
    "guide": (),
    "key_card": (),
    "keys": (),
    "changes": (),
    "changelog": (),
    "updates": (),  # not while busy: an install closes Scan
    "family_news": (),
    "report_issue": (),
    "email_support": (),
    "about": (),
}

#: Commands that still run while Scan is busy.
WHILE_BUSY = frozenset({
    "cancel",
    "editor",
    "next_area",
    "previous_area",
    "page_info",
    "copy_text",
    "copy_status",
    "status",
    "repeat",
    "help",
    "guide",
    "key_card",  # opening a page in the browser touches nothing Scan is doing
    "keys",
    "changes",
    "changelog",
    "family_news",  # reading the family's news touches nothing Scan is doing
    "report_issue",
    "email_support",
    "about",
    "tray_settings",
    "tray_hide",
    "exit",
    "find_pages",
    "find_next",
    "find_previous",
    "inbox_review",
})


def reason(window: Any, key: str) -> str:
    """The sentence that says why *key* cannot run now, and what to do instead."""
    if window.busy and key not in WHILE_BUSY:
        return BUSY
    for name in NEEDS.get(key, ()):
        met, message = CONDITIONS[name]
        if not met(window):
            return message(window)
    return FALLBACK
