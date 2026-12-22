"""QUILL Scan reaches the family's AI through the shared small-app adapter.

The AI menu is the family's: Ask, then what Scan's AI does, then Which AI Am I
Using and Choose Your AI, then the Accounts and Usage submenu, laid out by
:mod:`quill.core.ai.ai_menu_layout`. Every ``cmd_ai_*`` command, Safe Mode's
refusal, the agreement and the capability gate are the shared mixins'
(:class:`~quill.ui.hosted_ai_app_adapter.AppAiMixin`); this module holds the
hooks and Scan's page, OCR, table, mail and library review features.

* **Ask** (Ctrl+6) is about the selected page: its number, the OCR model and
  its text as the editor has it. Never the picture, never a file path, and
  nothing at all from a sensitive card side.
* **Ask About This Page** (Ctrl+F5) is :mod:`quill.apps.scan_ask_page`: one
  typed question about the page picture, on the reviewed-picture route that
  alternative text suggestions use.
* **Compare OCR Results with AI** sends only the text of the page's OCR
  comparison, after a question that says what is sent and who receives it. The
  page image is never part of it.
* **Check AI Description** (Alt+Shift+F3) is the family's shared self-test
  (:mod:`quill.ui.hosted_ai_check_description`): the shipped sample picture,
  never a page, after Scan's own Send / Don't send question.

**Keys.** Scan has no Window menu, so the editors' Ctrl+6, Ctrl+8 and Ctrl+4
hold, as in QuillBeacon (``APP_KEYMAPS["scan"]``).

**One service.** Alternative text and Try online OCR already keep one
``AppAiHost`` on the window as ``_scan_ai_host``; the AI menu uses the same
one, so a sign-in or a choice made in any of them is the same choice.

Revise this copy with AI, alternative text and Try online OCR stay where they
are, on the page: each has its own review window and is not an AI-menu row.
"""

from quill.apps.scan_ai_assist import ScanAiAssistMixin
from quill.apps.scan_ask_page import ScanAskPage, sensitive_page
from quill.apps.scan_picture_maker import ScanPictureMaker
from quill.apps.scan_send_ask import confirm_ai_send
from quill.io.scanning.ai_context import (
    MAX_AI_CONTEXT_CHARS,
    ocr_ambiguity_context,
    ocr_ambiguity_prompt,
)
from quill.io.scanning.models import engine_label
from quill.ui.hosted_ai_app_adapter import AppAiHost, AppAiMixin
from quill.ui.hosted_ai_check_description import CheckDescriptionMixin

__all__ = ["AGENT_NAME", "AI_ROWS", "COMPARE_TITLE", "ScanAiFeaturesMixin", "ScanAiMixin"]

#: What OpenAI and GitHub show on their consent pages for this app.
AGENT_NAME = "QUILL Scan"
COMPARE_TITLE = "Compare OCR Results with AI"
NO_COMPARISON = (
    "This page has no OCR comparison yet. Choose Read, Compare reading models on this page, "
    "then ask again. Nothing was sent."
)
SENSITIVE = "Sensitive card sides stay on this computer. Nothing was sent."
PURPOSE = (
    "QUILL Scan turns paper pages into text you can read, correct and save. Choose a "
    "scanner, scan a page, read or edit its recognized text, and save the text, the "
    "page image or the whole session."
)

#: The AI menu: command id, label, handler name; "" is a separator. Mnemonics
#: are unique at each menu level.
AI_ROWS: tuple[tuple[str, str, str], ...] = (
    ("tools.hosted_ai_chat_key", "&Ask...", "cmd_ai_chat_key"),
    ("", "", ""),
    ("scan.ask_about_this_page", "Ask About This &Page...", "cmd_scan_ask_page"),
    ("scan.compare_ocr_results_with_ai", "Compare OCR &Results with AI...", "cmd_scan_compare_ai"),
    (
        "scan.explain_page_with_ai",
        "E&xplain Handwriting, Chart or Diagram...",
        "cmd_scan_explain_page",
    ),
    ("scan.suggest_table_ai", "Suggest &Table Structure with AI...", "cmd_scan_table_ai"),
    ("scan.verify_mail_ai", "Verify Mai&l Fields with AI...", "cmd_scan_mail_ai"),
    ("scan.ask_library_ai", "Ask Across &Saved Sessions...", "cmd_scan_ask_library"),
    ("scan.picture_maker", "Picture &Maker...", "cmd_scan_picture_maker"),
    ("ai.check_description", "Chec&k AI Description...", "cmd_ai_check_description"),
    ("", "", ""),
    ("tools.hosted_ai_which", "&Which AI Am I Using", "cmd_ai_which"),
    ("tools.hosted_ai_choose", "&Choose Your AI...", "cmd_ai_choose"),
    ("tools.hosted_ai_own_key", "Use My &Own AI Key...", "cmd_ai_own_key"),
    ("tools.hosted_ai_chatgpt", "Use My C&hatGPT Subscription...", "cmd_ai_chatgpt"),
    ("tools.hosted_ai_usage", "AI U&sage...", "cmd_ai_usage"),
    ("tools.hosted_ai_privacy", "&Privacy Agreement...", "cmd_ai_privacy"),
)

#: Scan's own rows in ``ScanWindow.commands``, by the handler that runs them.
COMMAND_KEYS = {
    "cmd_scan_ask_page": "ask_page",
    "cmd_scan_compare_ai": "compare_ai",
    "cmd_scan_explain_page": "explain_page",
    "cmd_scan_table_ai": "table_ai",
    "cmd_scan_mail_ai": "mail_ai",
    "cmd_scan_ask_library": "library_ai",
    "cmd_scan_picture_maker": "picture_maker",
}


class ScanAiFeaturesMixin(ScanAiAssistMixin, ScanAskPage, ScanPictureMaker):
    """Page, OCR, table, mail and library review plus the Picture Maker."""

    #: The rows in ``ScanWindow.commands`` that send something to an AI. They
    #: dim while no AI can receive it, whatever else would enable them.
    AI_ACTION_KEYS = (
        "ask_page",
        "compare_ai",
        "explain_page",
        "table_ai",
        "mail_ai",
        "library_ai",
        "revise",
        "online_ocr",
        "picture_maker",
    )

    def ai_states(self):
        ready = self.current is not None and not self.busy
        return {
            **self.ask_page_states(),
            "compare_ai": ready,
            "explain_page": ready,
            **self.assist_ai_states(),
            **self.picture_maker_states(),
        }

    def ai_action_states(self, enabled):
        """*enabled* with every AI action off while no AI is chosen and signed in."""
        # Read once per connection change, not once per keystroke: update() runs
        # on every edit, and reading the connections touches the disk.
        can_act = getattr(self, "_scan_ai_can_act", None)
        if can_act is None:
            can_act = self._scan_ai_can_act = self._app_ai_can_act()
        if can_act:
            return enabled
        return {key: value and key not in self.AI_ACTION_KEYS for key, value in enabled.items()}

    def scan_ai_recipient(self):
        """Who receives a text request now, as the consent question names them."""
        service = self._ai_service()
        connection = str(getattr(service, "connection_in_use", "") or "")
        if connection == "auto":
            connection = str(service.auto_connection(("text",)) or "auto")
        name, destination = service.route_names(connection)
        return destination if destination.startswith(name) else f"{destination}, using {name}"

    def cmd_scan_compare_ai(self):
        """Compare OCR Results with AI, for the selected page."""
        self.compare_with_ai(self.current)

    def compare_with_ai(self, page):
        """Explain *page*'s OCR comparison. Only its text is sent, after a yes."""
        if page is None or self.busy:
            return
        results = list(getattr(page, "comparison", None) or ())
        if len([item for item in results if not item.error and item.text.strip()]) < 2:
            self.say(NO_COMPARISON)
            return
        if sensitive_page(page):
            self.say(SENSITIVE)
            return
        if self._ai_refuse_safe_mode():
            return
        if self._ai_choose_first() or not self._ai_ready() or not self._ai_capable("text"):
            return
        number = next(i for i, p in enumerate(self.pages, 1) if p is page)
        context = ocr_ambiguity_context(number, page.corrected, results)
        sent = (
            f"the first {MAX_AI_CONTEXT_CHARS:,} characters, at the local safety limit"
            if "[Context truncated at the local safety limit.]" in context
            else f"{len(context):,} characters"
        )
        recipient = self.scan_ai_recipient()
        if not confirm_ai_send(
            self,
            f"Send the OCR comparison text for page {number} to {recipient}?\n\n"
            f"What is sent: the text each of the {len(results)} compared OCR models "
            "recognized on this page, with each model's name, time, confidence and line "
            f"citations ({sent}), plus your corrected text and a "
            "request to explain the meaningful disagreements.\n\n"
            "The page image is not sent. The answer does not change your page or its text.",
            COMPARE_TITLE,
        ):
            self.say("Nothing was sent.")
            return
        self._app_ai_request(
            ocr_ambiguity_prompt(context),
            lambda text: self._app_ai_show(
                text or "No answer came back.", title=f"{COMPARE_TITLE}, page {number}"
            ),
            working=f"Asking about the OCR comparison for page {number}.",
        )


class ScanAiMixin(ScanAiFeaturesMixin, CheckDescriptionMixin, AppAiMixin):
    """The shared hosted-AI commands on the Scan window: hooks, no commands."""

    _AI_APP = "scan"
    _AI_AGENT_NAME = AGENT_NAME
    _AI_ROWS = AI_ROWS
    _AI_SUBJECT = "this page"
    _AI_ABOUT_FACTS = (
        "the selected page's number, its OCR model and its recognized text as the editor "
        "has it, never the page picture or a file path, and no text from a sensitive "
        "card side"
    )

    def _ai_host(self):
        """The window's one AI host, shared with alternative text and online OCR."""
        host = getattr(self, "_scan_ai_host", None)
        if host is None:
            host = self._scan_ai_host = AppAiHost(self, app="scan", agent_name=AGENT_NAME)
        return host

    def _refresh_ai_line(self):
        context = getattr(self, "context", None)
        if context is not None:
            context.refresh()

    def _check_description_confirm(self, question, title):
        """Check AI Description asks with Scan's own Send / Don't send question."""
        return confirm_ai_send(self, question, title)

    def _app_ai_refresh_enabled(self):
        """The shared rows, then Scan's own: its page commands follow the same rule."""
        self._scan_ai_can_act = None  # the connection may have changed: read it again
        super()._app_ai_refresh_enabled()
        if self.GetMenuBar() is not None:  # not while the bar is still being built
            self.update()

    def _register_app_ai_commands(self):
        """Scan's ``commands`` maps a key to its menu item; add Scan's own AI rows."""
        for handler, key in COMMAND_KEYS.items():
            item_id = self._app_ai_items[handler][0]
            self.commands[key] = self._app_ai_menu.FindItemById(item_id)

    def _app_ask_facts(self, question, needs):
        """This turn's facts: the selected page, read fresh for each question."""
        del question, needs
        from quill.core.ai.app_ask_context import scan_context

        page = self.current
        if page is None:
            return scan_context()
        return scan_context(
            page_number=next(i for i, p in enumerate(self.pages, 1) if p is page),
            page_count=len(self.pages),
            text=page.corrected,
            engine=engine_label(self.ocr.engine),
            edited=bool(page.edited),
            sensitive=sensitive_page(page),
        )

    def _app_ai_purpose(self):
        return PURPOSE
