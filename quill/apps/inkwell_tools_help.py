"""Ask Inkwell How To, Copy Last Announcement, and the clipboard as plain text.

Split from :mod:`quill.apps.inkwell_tools_more` under GATE-11.

* **Ask Inkwell How To** (Help, Ctrl+F1; the Inkwell key and A, IW-CMD-4) --
  answered on this computer from Inkwell's own user guide
  (:mod:`quill.core.inkwell_tools.how_to`). "Ask the AI from the Guide" sends
  the question and the best sections, and nothing else, to the AI in use.
* **Copy Last Announcement** (Help, Ctrl+F9; the Inkwell key and V, IW-SEL-3)
  -- what Inkwell itself last said, to the clipboard. Inkwell cannot hear the
  screen reader's own speech; the user guide says where NVDA and JAWS keep
  their speech history.
* **Make the clipboard plain text** (the Inkwell key and T) -- the clipboard's
  text, put back with its formatting gone.
"""

from __future__ import annotations

from typing import Any

__all__ = ["InkwellToolsHelpMixin"]


class InkwellToolsHelpMixin:
    """On ``QuillInkwellFrame`` through the tools mixins."""

    frame: Any

    def _append_guide_rows(self, menu: Any) -> list[Any]:
        import wx

        ids = []
        for label, run in (
            ("User &Guide\tShift+F1", self.open_user_guide),
            # Answered from the user guide, on this computer.
            ("Ask Inkwell How &To...\tCtrl+F1", self.ask_inkwell_how),  # type: ignore[attr-defined]
        ):
            row = wx.NewIdRef()
            ids.append(row)  # the caller keeps them alive
            menu.Append(row, label)
            self.frame.Bind(wx.EVT_MENU, lambda _e, go=run: go(), id=row)
        return ids

    def open_user_guide(self) -> None:
        """Help > User Guide (Shift+F1): the web page when this copy has none."""
        self.open_app_document(  # type: ignore[attr-defined]
            self._doc_candidates("quill-inkwell", "userguide"),  # type: ignore[attr-defined]
            title="Quill Inkwell User Guide",
            cache_name="app-docs",
        )

    # -- Ask Inkwell How To (IW-CMD-4) ---------------------------------------- #

    def _guide_sections(self) -> list[Any]:
        from quill.core.inkwell_tools.how_to import find_user_guide, sections

        cached = getattr(self, "_guide_cache", None)
        if cached is not None:
            return list(cached)
        path = find_user_guide()
        try:
            text = path.read_text(encoding="utf-8") if path is not None else ""
        except OSError:
            text = ""
        self._guide_cache = sections(text)
        return list(self._guide_cache)

    def how_to_answer(self, question: str) -> str:
        """The guide's answer to *question*, said and returned for the window."""
        from quill.core.inkwell_tools.how_to import answer

        if not question.strip():
            said = "Type a question first, such as how do I turn off a group."
            self._announce(said)  # type: ignore[attr-defined]
            return said
        guide = self._guide_sections()
        if not guide:
            said = "The user guide is not installed with this copy of Quill Inkwell."
            self._announce(said)  # type: ignore[attr-defined]
            return said
        found = answer(question, guide)
        # The answer box is not focused: its text is said, once (GATE-13).
        self._announce(found.spoken())  # type: ignore[attr-defined]
        return found.spoken()

    def _how_to_ai(self, question: str) -> None:
        from quill.core.inkwell_tools.how_to import best_sections, grounded_prompt

        chosen = best_sections(question, self._guide_sections())
        if not question.strip() or not chosen:
            self._announce("The user guide has nothing on that to send.")  # type: ignore[attr-defined]
            return
        self._app_ai_request(  # type: ignore[attr-defined]
            grounded_prompt(question, chosen),
            lambda text: self._app_ai_show(text, title="Ask Inkwell How To"),  # type: ignore[attr-defined]
            working="Asking the AI, from the user guide.",
        )

    def ask_inkwell_how(self) -> None:
        """Help > Ask Inkwell How To: a question, answered from the user guide."""
        from quill.apps.inkwell_tools_windows import HowToDialog

        ask_ai = None if getattr(self, "_safe_mode", False) else self._how_to_ai
        dialog = HowToDialog(self.frame, self.how_to_answer, ask_ai)
        try:
            self._show_modal_dialog(dialog, "Ask Inkwell How To")  # type: ignore[attr-defined]
        finally:
            dialog.Destroy()

    # -- Copy Last Announcement (IW-SEL-3) ------------------------------------ #

    def copy_last_announcement(self) -> None:
        """What Inkwell last said, to the clipboard."""
        text = str(self._last_announcement_text() or "")  # type: ignore[attr-defined]
        if not text:
            self._announce("Quill Inkwell has said nothing yet to copy.")  # type: ignore[attr-defined]
            return
        if self._copy_to_clipboard(text):  # type: ignore[attr-defined]
            self._announce("Copied what Inkwell said last.")  # type: ignore[attr-defined]
        else:
            self._announce("The clipboard could not be opened.")  # type: ignore[attr-defined]

    # -- the clipboard as plain text ------------------------------------------ #

    def clipboard_as_plain_text(self) -> None:
        """The Inkwell key and T: the clipboard's text, without its formatting."""
        text = str(self._clipboard_text() or "")  # type: ignore[attr-defined]
        if not text:
            self._announce("The clipboard has no text.")  # type: ignore[attr-defined]
            return
        ok = self._copy_to_clipboard(text)  # type: ignore[attr-defined]
        self._announce(
            "The clipboard is plain text now." if ok else "The clipboard could not be opened."
        )  # type: ignore[attr-defined]
