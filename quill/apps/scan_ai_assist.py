"""Reviewable, source-cited AI assistance for QUILL Scan."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

import wx

from quill.apps.scan_ask_page import sensitive_page
from quill.apps.scan_send_ask import confirm_ai_send
from quill.io.scanning.ai_context import (
    MAX_AI_LIBRARY_BYTES,
    MAX_AI_LIBRARY_SESSIONS,
    MAX_AI_QUESTION_CHARS,
    LibraryAiPage,
    library_question_context,
    library_question_prompt,
    mail_verification_context,
    mail_verification_prompt,
    table_structure_context,
    table_structure_prompt,
)
from quill.io.scanning.mail_review import MailReview, extract_mail_review
from quill.io.scanning.session import read_session
from quill.io.scanning.session_library import list_sessions
from quill.io.scanning.table_layout import TableGrid, table_grid
from quill.ui.dialog_contract import show_modal_dialog

NO_TABLE = "No table candidate is available on this page. Nothing was sent."
SENSITIVE = "Sensitive card sides stay on this computer. Nothing was sent."
TABLE_TITLE = "Suggest Table Structure with AI"
MAIL_TITLE = "Verify Mail Fields with AI"
LIBRARY_TITLE = "Ask AI Across Saved Sessions"


class ScanAiAssistMixin:
    """Optional table, mail and selected-library review through the shared AI host."""

    def assist_ai_states(self):
        page_ready = self.current is not None and not self.busy
        return {
            "table_ai": page_ready,
            "mail_ai": page_ready,
            "library_ai": not self.busy,
        }

    def _scan_ai_text_request(
        self,
        prompt: str,
        *,
        title: str,
        details: str,
        working: str,
    ) -> bool:
        if self._ai_refuse_safe_mode():
            return False
        if self._ai_choose_first() or not self._ai_ready() or not self._ai_capable("text"):
            return False
        recipient = self.scan_ai_recipient()
        question = f"Send the selected text to {recipient}?\n\n{details}"
        if not confirm_ai_send(self, question, title):
            self.say("Nothing was sent.")
            return False
        self._app_ai_request(
            prompt,
            lambda text: self._app_ai_show(text or "No answer came back.", title=title),
            working=working,
        )
        return True

    def cmd_scan_table_ai(self):
        """Ask for a cited table-structure proposal without applying it."""
        if self._ai_refuse_safe_mode():
            return
        page = self.current
        if page is None or self.busy:
            return
        if sensitive_page(page):
            self.say(SENSITIVE)
            return
        grid = None
        if page.table_review is not None:
            try:
                grid = TableGrid.from_json(page.table_review)
            except ValueError:
                grid = None
        if grid is None:
            reading = getattr(page, "reading", None)
            grid = table_grid(getattr(reading, "lines", ()) if reading is not None else ())
        if grid is None:
            self.say(NO_TABLE)
            return
        number = next(index for index, item in enumerate(self.pages, 1) if item is page)
        context = table_structure_context(number, grid)
        self._scan_ai_text_request(
            table_structure_prompt(context),
            title=TABLE_TITLE,
            details=(
                f"What is sent: the text of the page {number} table candidate, its row and "
                "column positions, detected header state and approximate source rectangles "
                f"({len(context):,} characters). The page image is not sent. The answer only "
                "proposes a review; it does not change the table or page."
            ),
            working=f"Reviewing the table candidate on page {number}.",
        )

    def cmd_scan_mail_ai(self):
        """Ask for a cited verification of the local mail fields."""
        if self._ai_refuse_safe_mode():
            return
        page = self.current
        if page is None or self.busy:
            return
        if sensitive_page(page):
            self.say(SENSITIVE)
            return
        if isinstance(page.mail_review, dict):
            review = MailReview.from_json(page.mail_review)
        else:
            review = None
        review = review or extract_mail_review(page.corrected)
        number = next(index for index, item in enumerate(self.pages, 1) if item is page)
        context = mail_verification_context(number, page.corrected, review)
        self._scan_ai_text_request(
            mail_verification_prompt(context),
            title=MAIL_TITLE,
            details=(
                f"What is sent: page {number} corrected text and the locally proposed sender, "
                "recipient, dates, amounts, kind and category with their source phrases "
                f"({len(context):,} characters). The answer does not send, file, pay, reply "
                "to or delete mail, and it does not change any saved field."
            ),
            working=f"Reviewing the mail fields on page {number}.",
        )

    def cmd_scan_ask_library(self):
        """Ask one question over a person-selected subset of saved sessions."""
        if self._ai_refuse_safe_mode():
            return
        if self._ai_choose_first() or not self._ai_ready() or not self._ai_capable("text"):
            return
        if self.busy:
            self.say("Finish the current operation before asking about the library.")
            return
        folder = self.library_folder()
        if folder is None:
            with wx.DirDialog(self, "Choose the QUILL Scan session library folder") as dialog:
                if show_modal_dialog(dialog, "Choose session library folder") != wx.ID_OK:
                    return
                folder = Path(dialog.GetPath())
            if not self.set_library_folder(folder):
                return
        self.busy = True
        self.update()
        self.say("Listing saved sessions for your selection.")

        def listed(result):
            self.busy = False
            self.update()
            if result.exception():
                self.finish(f"Could not list saved sessions: {result.exception()}")
                return
            outcome = result.result()
            hits = list(outcome.hits)
            if not hits:
                if outcome.errors:
                    first = outcome.errors[0]
                    self.finish(
                        f"Could not list a readable saved session. {first.filename}: "
                        f"{first.message}. Nothing was sent."
                    )
                    return
                self.finish(
                    "The selected library has no readable saved sessions. Nothing was sent."
                )
                return
            if outcome.errors or outcome.truncated:
                detail = (
                    f"{len(outcome.errors)} folder or session error(s);"
                    if outcome.errors
                    else "The library list reached a limit;"
                )
                self.say(f"{detail} choose only the listed sessions that are still available.")
            labels = [
                str(hit.path.relative_to(folder))
                if hit.path.is_relative_to(folder)
                else hit.filename
                for hit in hits
            ]
            with wx.MultiChoiceDialog(
                self,
                "Choose saved sessions. Only their corrected text and page metadata are "
                "included in the later request.",
                "Choose saved sessions",
                labels,
            ) as chooser:
                chooser.SetSelections(tuple(range(min(1, len(labels)))))
                if show_modal_dialog(chooser, "Choose saved sessions") != wx.ID_OK:
                    return
                selected = chooser.GetSelections()
            if not selected:
                self.say("Choose at least one saved session. Nothing was sent.")
                return
            if len(selected) > MAX_AI_LIBRARY_SESSIONS:
                self.say(
                    f"Choose no more than {MAX_AI_LIBRARY_SESSIONS} saved sessions. "
                    "Nothing was sent."
                )
                return
            chosen = [(hits[index].path, labels[index]) for index in selected]
            try:
                selected_bytes = sum(path.stat().st_size for path, _label in chosen)
            except OSError as error:
                self.finish(f"Could not measure a selected saved session: {error}")
                return
            if selected_bytes > MAX_AI_LIBRARY_BYTES:
                self.say(
                    "Choose a smaller set of saved sessions. The local AI request is "
                    f"limited to {MAX_AI_LIBRARY_BYTES // (1024 * 1024)} MiB. "
                    "Nothing was sent."
                )
                return
            with wx.TextEntryDialog(
                self,
                "What do you want to know about only these selected sessions?",
                LIBRARY_TITLE,
            ) as question_dialog:
                question_dialog.SetMaxLength(MAX_AI_QUESTION_CHARS)
                if show_modal_dialog(question_dialog, LIBRARY_TITLE) != wx.ID_OK:
                    return
                question = question_dialog.GetValue().strip()
            if not question:
                self.say("Type a question first. Nothing was sent.")
                return
            self.busy = True
            self.update()
            self.say("Reading the selected saved sessions on this computer.")
            self.worker(
                lambda: self._read_ai_library_pages(chosen),
                lambda result: self._ai_library_pages_ready(
                    result,
                    question,
                    len(chosen),
                ),
            )

        self.worker(
            lambda: list_sessions(folder, include_subfolders=True),
            listed,
        )

    @staticmethod
    def _read_ai_library_pages(
        selected: list[tuple[Path, str]],
    ) -> tuple[list[LibraryAiPage], int]:
        pages: list[LibraryAiPage] = []
        sensitive_pages = 0
        for path, label in selected:
            with TemporaryDirectory(prefix="quill-scan-ai-library-") as temporary:
                saved, _selected = read_session(path, Path(temporary))
            for number, page in enumerate(saved, 1):
                is_sensitive = sensitive_page(page)
                if is_sensitive:
                    sensitive_pages += 1
                pages.append(
                    LibraryAiPage(
                        filename=label,
                        page_number=number,
                        text=page.corrected,
                        title=str(page.metadata.get("title", "")),
                        category=str(page.metadata.get("category", "")),
                        tags=tuple(page.tags),
                        sensitive=is_sensitive,
                    )
                )
        return pages, sensitive_pages

    def _ai_library_pages_ready(self, result, question: str, session_count: int) -> None:
        self.busy = False
        self.update()
        if result.exception():
            self.finish(f"Could not read the selected saved sessions: {result.exception()}")
            return
        pages, sensitive_count = result.result()
        usable = [page for page in pages if not page.sensitive and page.text.strip()]
        if not usable:
            self.finish(
                "The selected sessions have no usable non-sensitive corrected text. "
                "Nothing was sent."
            )
            return
        context = library_question_context(pages)
        prompt = library_question_prompt(question, context)
        privacy = (
            f" {sensitive_count} sensitive card-side page(s) were omitted."
            if sensitive_count
            else ""
        )
        self._scan_ai_text_request(
            prompt,
            title=LIBRARY_TITLE,
            details=(
                f"What is sent: corrected text and basic metadata from {len(usable)} page(s) "
                f"in {session_count} selected saved session(s), plus your question "
                f"({len(context):,} source characters). Images and file paths are not sent."
                f"{privacy} The answer does not open, change, move or delete a session."
            ),
            working=f"Answering from {session_count} selected saved session(s).",
        )
