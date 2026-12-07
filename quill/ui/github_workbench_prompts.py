"""The Workbench's prompts, with Cancel kept apart from an empty answer (#3851).

``_ask_text`` keeps its old shape for the many callers that treat "" as "stop";
a command that must tell the two apart (Edit Label, where an empty description
is a real instruction to clear it) uses ``_ask_text_or_none`` and
``_confirm_or_cancel``. Both route through :mod:`quill.ui.cancel_prompts`.
"""

from __future__ import annotations

from typing import Any

from quill.ui.cancel_prompts import ask_text, ask_yes_no_cancel
from quill.ui.dialog_contract import show_modal_dialog

__all__ = ["GitHubWorkbenchPromptsMixin"]


class GitHubWorkbenchPromptsMixin:
    frame: Any

    def _ask_text(
        self, title: str, prompt: str, *, multiline: bool = False, value: str = ""
    ) -> str:
        """The answer, or ``""`` for Cancel as well as for an empty box."""
        return self._ask_text_or_none(title, prompt, multiline=multiline, value=value) or ""

    def _ask_text_or_none(
        self, title: str, prompt: str, *, multiline: bool = False, value: str = ""
    ) -> str | None:
        """The answer; ``None`` for Cancel, Escape or the close box."""
        return ask_text(
            self.frame.frame,
            title,
            prompt,
            value=value,
            multiline=multiline,
            show_modal=lambda dialog, label: show_modal_dialog(dialog, label),
            wx_module=self.frame._wx,
        )

    def _confirm_or_cancel(self, title: str, question: str) -> bool | None:
        """Yes, No, or ``None`` when the person backs out (Cancel, Escape)."""
        return ask_yes_no_cancel(
            self.frame.frame,
            title,
            question,
            show_modal=lambda dialog, label: show_modal_dialog(dialog, label),
            wx_module=self.frame._wx,
        )
