"""QUILL Capture reaches the family's AI through the shared small-app adapter.

Capture records on this computer and never needs AI to record. What AI adds is
a second opinion on whether a take shows what was meant, in the shape QUILL
Scan set: the AI menu is the family's (Ask, then Capture's own feature, then
Which AI Am I Using and Choose Your AI, then Accounts and Usage, laid out by
:mod:`quill.core.ai.ai_menu_layout`), and every ``cmd_ai_*`` command, Safe
Mode's refusal and the capability gate are the shared mixins'
(:class:`~quill.ui.hosted_ai_app_adapter.AppAiMixin`).

* **Ask** (Ctrl+6) is about the last check made in Check Last Recording: the
  mode, the check's result and its checks, how many moments were read and how
  many were blank, and which looked-for words were found and when
  (:func:`quill.core.ai.app_ask_context.capture_context`). Never the recording,
  a frame, a file path, a window title or the words read from the screen.
* **Ask About a Moment** (Ctrl+F5) opens Check Last Recording ready for a
  question about one frame, on the reviewed-picture route and approval QUILL
  Scan's Ask About This Page uses (:mod:`quill.apps.capture_review`).

GitHub Copilot and Codex are for code, so Choose Your AI does not offer them
here (:mod:`quill.core.ai.app_connections`).
"""

from __future__ import annotations

from typing import Any

from quill.apps.capture_review import CaptureReview
from quill.ui.hosted_ai_app_adapter import AppAiMixin

__all__ = ["AGENT_NAME", "AI_ROWS", "PURPOSE", "CaptureAiFeaturesMixin", "CaptureAiMixin"]

#: What OpenAI and GitHub show on their consent pages for this app.
AGENT_NAME = "QUILL Capture"
PURPOSE = (
    "QUILL Capture records audio, video or both on this computer. Choose sources, "
    "check and rehearse them, record, and check the saved file to confirm it holds "
    "what you meant to record."
)

#: The AI menu: command id, label, handler name; "" is a separator. Letters are
#: unique at each level (A W C M, then the accounts submenu's own).
AI_ROWS: tuple[tuple[str, str, str], ...] = (
    ("tools.hosted_ai_chat_key", "&Ask...", "cmd_ai_chat_key"),
    ("tools.hosted_ai_which", "&Which AI Am I Using", "cmd_ai_which"),
    ("tools.hosted_ai_choose", "&Choose Your AI...", "cmd_ai_choose"),
    ("", "", ""),
    ("capture.ask_about_a_moment", "Ask About a &Moment...", "cmd_capture_ask_moment"),
    ("", "", ""),
    ("tools.hosted_ai_chatgpt", "Use My C&hatGPT Subscription...", "cmd_ai_chatgpt"),
    ("tools.hosted_ai_own_key", "Use My &Own AI Key...", "cmd_ai_own_key"),
    ("tools.hosted_ai_usage", "AI U&sage...", "cmd_ai_usage"),
    ("tools.hosted_ai_privacy", "&Privacy Agreement...", "cmd_ai_privacy"),
)


class CaptureAiFeaturesMixin:
    """Ask About a Moment. Mixed in through ``CaptureAiMixin``."""

    def cmd_capture_ask_moment(self) -> None:
        """Ask About a Moment (Ctrl+F5): Check Last Recording, ready for a question."""
        if self._ai_refuse_safe_mode():  # type: ignore[attr-defined]
            return
        self._review_last(ask_first=True)  # type: ignore[attr-defined]


class CaptureAiMixin(CaptureReview, CaptureAiFeaturesMixin, AppAiMixin):
    """The shared hosted-AI commands on QUILL Capture's frame: hooks, no commands.

    It also brings Check Last Recording (:class:`~quill.apps.capture_review.CaptureReview`),
    which Ask About a Moment opens, and the two pieces of wiring the frame calls.
    """

    _AI_APP = "capture"
    _AI_AGENT_NAME = AGENT_NAME
    _AI_ROWS = AI_ROWS
    _AI_SUBJECT = "the last recording's check"
    _AI_ABOUT_FACTS = (
        "the recording mode, the last check's result and checks, how many moments were "
        "blank and which words you looked for were found; never the recording, a picture, "
        "a file path, a window title or the text on screen"
    )

    def _app_ask_facts(self, question: str, needs: str) -> Any:
        """This turn's facts: the last check made in Check Last Recording."""
        del question, needs
        from quill.core.ai.app_ask_context import capture_context

        facts = getattr(self, "_capture_review_facts", None) or {}
        try:
            mode = self.mode.GetStringSelection()  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 - no mode control yet: no mode fact
            mode = ""
        return capture_context(
            mode=mode if facts else "",
            state=str(facts.get("state", "")),
            checks=facts.get("checks", ()),
            moments=int(facts.get("moments", 0) or 0),
            blank_moments=int(facts.get("blank_moments", 0) or 0),
            found=facts.get("found"),
        )

    def _reviewed_plan_route(self):
        from quill.core.ai.plan_pictures import plan_picture_route

        if self._safe_mode or not self._ai_switched_on():
            return None
        return plan_picture_route(self._ai_service())

    def _app_ai_purpose(self) -> str:
        return PURPOSE

    def _init_capture_ai(self) -> None:
        """Capture's own keys (``APP_KEYMAPS["capture"]``), and no check made yet."""
        self._apply_app_keymap("capture")  # type: ignore[attr-defined]
        self._capture_review = None
        self._capture_review_facts: dict[str, Any] | None = None

    def _check_last_label(self) -> str:
        """Recording > Check last recording, with whatever key it answers to."""
        return str(
            # &L, not &K: K is Mark this moment's, in the same Recording menu.
            self._menu_label("Check &last recording…", "capture.check_last_recording")  # type: ignore[attr-defined]
        )

    def _insert_capture_ai_menu(self, menu_bar: Any) -> None:
        """The family's AI menu, before Help as across the family. A&I, not &AI."""
        import wx

        menu = wx.Menu()
        self._append_app_ai_rows(menu)
        menu_bar.Insert(menu_bar.GetMenuCount() - 1, menu, "A&I")
