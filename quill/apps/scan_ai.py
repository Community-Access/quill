"""QUILL Scan's hosted-AI menu, page-picture questions and OCR comparison help."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from quill.ui.hosted_ai_app_adapter import AppAiMixin

__all__ = ["AGENT_NAME", "AI_ROWS", "ScanAiMixin"]

AGENT_NAME = "QUILL Scan"
PAGE_QUESTION_TITLE = "Ask About This Page"
COMPARE_TITLE = "AI OCR Comparison"

# The shared arrange() function moves Choose and account rows to the family's
# standard places while preserving Ask and the Scan-specific feature order.
AI_ROWS: tuple[tuple[str, str, str], ...] = (
    ("tools.hosted_ai_chat_key", "&Ask...", "cmd_ai_chat_key"),
    ("scan.ai_page", "Ask About &This Page...", "cmd_scan_ai_page"),
    ("scan.ai_compare", "Com&pare OCR Results with AI...", "cmd_scan_ai_compare"),
    ("tools.hosted_ai_which", "&Which AI Am I Using", "cmd_ai_which"),
    ("tools.hosted_ai_choose", "&Choose Your AI...", "cmd_ai_choose"),
    ("tools.hosted_ai_own_key", "Use My &Own AI Key...", "cmd_ai_own_key"),
    ("tools.hosted_ai_chatgpt", "Use My C&hatGPT Subscription...", "cmd_ai_chatgpt"),
    ("tools.hosted_ai_sign_in", "Con&nect or Sign Out...", "cmd_ai_sign_in"),
    ("tools.hosted_ai_usage", "AI U&sage...", "cmd_ai_usage"),
    ("tools.hosted_ai_web_searches", "&Web Searches Left", "cmd_ai_web_searches"),
    ("tools.hosted_ai_privacy", "&Privacy Agreement...", "cmd_ai_privacy"),
)


class ScanAiFeaturesMixin:
    """Page questions and AI adjudication, both through the family's service."""

    def cmd_scan_ai_page(self) -> None:
        """Ask the chosen seeing connection about the current scanned page."""
        import wx

        page = self.current  # type: ignore[attr-defined]
        if page is None or not getattr(page.image, "is_file", lambda: False)():
            self._announce("Scan or open a page before asking AI about it.")  # type: ignore[attr-defined]
            return
        if (
            self._ai_choose_first()  # type: ignore[attr-defined]
            or not self._ai_ready()  # type: ignore[attr-defined]
            or not self._ai_capable("pictures")  # type: ignore[attr-defined]
        ):
            return
        service = self._ai_service()  # type: ignore[attr-defined]
        connection = str(getattr(service, "connection_in_use", "") or "")
        if connection == "auto":
            connection = str(service.auto_connection(("text", "pictures")) or "")
        from quill.core.ai.picture_consent import receiver
        from quill.ui.hosted_ai_picture_consent import ask_picture_consent

        if not ask_picture_consent(self, connection):
            self._announce("Nothing was sent.")  # type: ignore[attr-defined]
            return
        destination = receiver(
            connection, str(getattr(service, "own_key_provider", "") or "openai")
        )
        page_number = self.pages.index(page) + 1 if page in self.pages else 1  # type: ignore[attr-defined]
        with wx.TextEntryDialog(
            self,
            (
                f"What would you like to know about scanned page {page_number}?\n\n"
                f"The page image and the OCR text below will go to {destination}. "
                "Your question is sent with them. Leave the question blank for an "
                "accessible description."
            ),
            PAGE_QUESTION_TITLE,
            value="",
            style=wx.OK | wx.CANCEL | wx.TE_MULTILINE,
        ) as question:
            if self._show_modal_dialog(question, PAGE_QUESTION_TITLE) != wx.ID_OK:  # type: ignore[attr-defined]
                self._announce("Nothing was sent.")  # type: ignore[attr-defined]
                return
            asked = question.GetValue().strip()
        self._announce(f"Preparing scanned page {page_number}.")  # type: ignore[attr-defined]

        def work() -> tuple[Any, Path, int]:
            from quill.core.ai.picture_prep import prepare_request

            data = page.image.read_bytes()
            prepared = prepare_request([data], service.capability_record(connection))
            return prepared, page.image, page_number

        def prepared(result: Any) -> None:
            if result.exception():
                error = result.exception()
                self._announce(str(getattr(error, "args", (str(error),))[0]))  # type: ignore[attr-defined]
                return
            ready, _path, number = result.result()
            self._scan_ai_send_page(ready, connection, number, page.corrected, asked)

        self.worker(work, prepared)  # type: ignore[attr-defined]

    def _scan_ai_send_page(
        self,
        prepared: Any,
        connection: str,
        page_number: int,
        ocr_text: str,
        asked: str,
    ) -> None:
        """Send one prepared image, from the session cache when already asked."""
        from quill.core.ai.app_requests import scan_picture_question
        from quill.core.ai.picture_prep import described_by_sentence

        question = scan_picture_question(asked, ocr_text)
        image = prepared.images[0]
        cache = self._scan_ai_picture_cache()
        cached = cache.get(image.digest, question, connection)
        if cached is not None:
            self._app_ai_show(  # type: ignore[attr-defined]
                f"{cached} Nothing was sent: this page and question were already asked.",
                title=f"{PAGE_QUESTION_TITLE} — Page {page_number}",
            )
            return
        scratch = TemporaryDirectory(prefix="quill-scan-ai-page-")
        target = Path(scratch.name) / ("page.png" if image.mime == "image/png" else "page.jpg")
        try:
            target.write_bytes(image.data)
        except OSError as exc:
            scratch.cleanup()
            self._announce(f"The page image could not be prepared: {exc}")  # type: ignore[attr-defined]
            return
        self._announce(f"Asking about scanned page {page_number}.")  # type: ignore[attr-defined]

        def done(text: str) -> None:
            scratch.cleanup()
            answer = f"{prepared.inspected} {described_by_sentence(connection)} {text.strip()}"
            cache.put(image.digest, question, answer, connection=connection, prepared=prepared)
            if self:
                self._app_ai_show(  # type: ignore[attr-defined]
                    answer,
                    title=f"{PAGE_QUESTION_TITLE} — Page {page_number}",
                )

        def failed(sentence: str) -> None:
            scratch.cleanup()
            if self:
                self._announce(sentence)  # type: ignore[attr-defined]

        self._ai_service().describe_image(  # type: ignore[attr-defined]
            target,
            question,
            on_done=done,
            on_error=failed,
            requires=("text", "pictures"),
        )

    def _scan_ai_picture_cache(self) -> Any:
        cache = getattr(self, "_scan_ai_picture_cache_value", None)
        if cache is None:
            from quill.core.ai.picture_prep import PictureCache

            cache = PictureCache()
            self._scan_ai_picture_cache_value = cache
        return cache

    def cmd_scan_ai_compare(self) -> None:
        """Ask the chosen text AI to explain the current local OCR disagreement."""
        import wx

        page = self.current  # type: ignore[attr-defined]
        results = [item for item in list(getattr(page, "comparison", ()) or ()) if not item.error]
        if page is None or len(results) < 2:
            self._announce(  # type: ignore[attr-defined]
                "Compare at least two local OCR models first, from Scan > Compare OCR Models."
            )
            return
        if (
            self._ai_choose_first()  # type: ignore[attr-defined]
            or not self._ai_ready()  # type: ignore[attr-defined]
            or not self._ai_capable("text")  # type: ignore[attr-defined]
        ):
            return
        from quill.core.ai.app_requests import scan_ocr_comparison_prompt
        from quill.core.ai.connection_caps import CONNECTION_NAMES

        service = self._ai_service()  # type: ignore[attr-defined]
        connection = str(getattr(service, "connection_in_use", "") or "")
        destination = CONNECTION_NAMES.get(connection, connection or "the AI you chose")
        page_number = self.pages.index(page) + 1 if page in self.pages else 1  # type: ignore[attr-defined]
        consent = self._show_message_box(  # type: ignore[attr-defined]
            (
                f"Send the recognized text from {len(results)} local OCR models for "
                f"scanned page {page_number} to {destination}? The page image is not "
                "sent. AI will explain disagreements only; it will not replace your text."
            ),
            "Compare OCR Results with AI",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        )
        if consent not in (wx.YES, wx.ID_YES):
            self._announce("Nothing was sent.")  # type: ignore[attr-defined]
            return
        prompt = scan_ocr_comparison_prompt([
            (item.engine or item.model_id, item.text) for item in results
        ])
        self._app_ai_request(  # type: ignore[attr-defined]
            prompt,
            lambda answer: self._app_ai_show(  # type: ignore[attr-defined]
                answer, title=f"{COMPARE_TITLE} — Page {page_number}"
            ),
            working=f"Asking {destination} to compare the OCR results.",
            feature="scan_ocr_compare",
        )


class ScanAiMixin(ScanAiFeaturesMixin, AppAiMixin):
    """The shared hosted-AI commands on QUILL Scan's frame."""

    _AI_APP = "scan"
    _AI_AGENT_NAME = AGENT_NAME
    _AI_ROWS = AI_ROWS
    _AI_SUBJECT = "this scanned page or OCR comparison"
    _AI_ABOUT_FACTS = (
        "the current page number, chosen OCR model and recognized text, never file paths"
    )

    def _app_ask_facts(self, question: str, needs: str) -> Any:
        del question, needs
        from quill.core.ai.app_ask_context import scan_context
        from quill.io.scanning.models import model

        page = self.current  # type: ignore[attr-defined]
        if page is None:
            return scan_context("")
        page_number = self.pages.index(page) + 1 if page in self.pages else 1  # type: ignore[attr-defined]
        current = model(page.last_model or self.ocr.engine)  # type: ignore[attr-defined]
        return scan_context(
            page.corrected,
            page_number=page_number,
            page_count=len(self.pages),  # type: ignore[attr-defined]
            model_name=current.short_name if current is not None else page.last_model,
            edited=page.edited,
        )

    def _app_ai_purpose(self) -> str:
        return (
            "QUILL Scan turns one or more paper pages into editable, searchable text while "
            "keeping the original page images in the scan session."
        )
