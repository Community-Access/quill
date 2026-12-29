"""AI on the selection in any program, and saved prompts (IW-WRITE-2, IW-WRITE-3).

Select text in any program and press the Inkwell key and I (or AI, Rewrite the
Selection, Ctrl+Shift+W): choose what to do with it -- fix the grammar, make it
formal, shorter, clearer, a summary, a translation, a reply, one of your saved
prompts, or words you type -- and the AI in use answers in a window. From
there Replace the Selection puts it in place of yours (checked as every
put-back is), Review Each Change lists every change word by word to accept or
reject, and Copy copies it.

What is sent is the selected text and the instruction, and only when you
press the key; at most :data:`MAX_SELECTION_CHARS` characters. A password box
is never read. Behind Safe Mode, the AI agreement and the AI in use, as every
AI command in the family (``hosted_ai_app_adapter._app_ai_request``).
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["OWN_WORDS", "InkwellWritingMixin"]

#: The choice that asks for your own instruction.
OWN_WORDS = "own"
_PROMPT_PREFIX = "prompt:"


class InkwellWritingMixin:
    """On ``QuillInkwellFrame``: the AI rows for the selection, and saved prompts."""

    frame: Any

    # -- AI menu commands ------------------------------------------------- #

    def cmd_inkwell_ai_selection(self) -> None:
        self.ai_on_selection()

    def cmd_inkwell_run_prompt(self) -> None:
        self.run_saved_prompt()

    def cmd_inkwell_prompts(self) -> None:
        self.manage_saved_prompts()

    # -- choosing what to ask --------------------------------------------- #

    def _ai_off_said(self) -> bool:
        if getattr(self, "_safe_mode", False):
            self._announce("Safe Mode is on, so AI is off.")  # type: ignore[attr-defined]
            return True
        return False

    def _ai_choices(self) -> list[tuple[str, str]]:
        from quill.core.inkwell_tools.ai_presets import AI_PRESETS

        rows = [(p.preset_id, p.name) for p in AI_PRESETS]
        rows += [
            (f"{_PROMPT_PREFIX}{i}", f"Saved prompt: {p.name}")
            for i, p in enumerate(self._tools().saved_prompts)  # type: ignore[attr-defined]
        ]
        rows.append((OWN_WORDS, "Type your own instruction..."))
        return rows

    def _instruction_for(self, choice: str) -> tuple[str, str, bool] | None:
        """``(instruction, title, rewrite)`` for *choice*, or ``None`` on Cancel."""
        from quill.core.inkwell_tools.ai_presets import AI_PRESETS

        if choice == OWN_WORDS:
            words = self._ask_text("What should the AI do with your text?", "Your Instruction")  # type: ignore[attr-defined]
            if not words or not words.strip():
                return None
            return words.strip(), "Your Instruction", True
        if choice.startswith(_PROMPT_PREFIX):
            prompts = self._tools().saved_prompts  # type: ignore[attr-defined]
            index = int(choice[len(_PROMPT_PREFIX) :])
            if not 0 <= index < len(prompts):
                return None
            return prompts[index].text, prompts[index].name, True
        preset = next((p for p in AI_PRESETS if p.preset_id == choice), None)
        return (preset.instruction, preset.name, preset.rewrite) if preset else None

    def ai_on_selection(self) -> None:
        """The Inkwell key and I: an AI preset, a saved prompt or your words, on the selection."""
        if self._ai_off_said():
            return
        self._in_place(lambda target: self._ai_selection_in(target, None))  # type: ignore[attr-defined]

    def run_saved_prompt(self) -> None:
        """The Inkwell key and R: one of your saved prompts, on the selection."""
        if self._ai_off_said():
            return
        prompts = self._tools().saved_prompts  # type: ignore[attr-defined]
        if not prompts:
            self._announce("No saved prompts yet. Add one in AI, Manage Saved Prompts.")  # type: ignore[attr-defined]
            return
        self._in_place(lambda target: self._ai_selection_in(target, _PROMPT_PREFIX))  # type: ignore[attr-defined]

    def _ai_selection_in(self, target: Any, only: str | None) -> None:
        text = self._read_selection(target)  # type: ignore[attr-defined]
        if text is None:
            return
        rows = [r for r in self._ai_choices() if only is None or r[0].startswith(only)]
        choice = self._tool_choose(  # type: ignore[attr-defined]
            "AI on the Selection",
            "&What to do with your text:",
            "What the AI does with the text you selected. Only that text and this "
            "instruction are sent, to the AI in use. The answer opens in a window; "
            "nothing in your program changes until you choose Replace.",
            rows,
        )
        if choice is None:
            return
        found = self._instruction_for(str(choice))
        if found is None:
            return
        instruction, title, rewrite = found
        self._send_selection(target, text, instruction, title, rewrite)

    def _send_selection(
        self, target: Any, text: str, instruction: str, title: str, rewrite: bool
    ) -> None:
        from quill.core.inkwell_tools.ai_presets import MAX_SELECTION_CHARS, selection_prompt

        if len(text) > MAX_SELECTION_CHARS:
            self._announce(  # type: ignore[attr-defined]
                f"Only the first {MAX_SELECTION_CHARS} characters are sent."
            )
        self._app_ai_request(  # type: ignore[attr-defined]
            selection_prompt(instruction, text),
            lambda answer: wx.CallAfter(self._ai_answered, target, text, answer, title, rewrite),
            working=f"{title}: asking the AI.",
            feature="ask",
        )

    # -- the answer -------------------------------------------------------- #

    def _ai_answered(self, target: Any, text: str, answer: str, title: str, rewrite: bool) -> None:
        from quill.apps.inkwell_writing_windows import COPY, REPLACE, REVIEW
        from quill.core.inkwell_tools.ai_presets import clean_answer

        result = clean_answer(answer)
        if not result:
            self._announce("The AI sent nothing back.")  # type: ignore[attr-defined]
            return
        action = self._result_window(title, result, rewrite)
        if action == REPLACE:
            self._put_back(target, text, result, "Replaced.")  # type: ignore[attr-defined]
        elif action == REVIEW:
            reviewed = self._review_window(text, result)
            if reviewed is not None:
                self._put_back(target, text, reviewed, "Changes applied.")  # type: ignore[attr-defined]
        elif action == COPY:
            ok = self._copy_to_clipboard(result)  # type: ignore[attr-defined]
            self._announce("Copied." if ok else "The clipboard could not be opened.")  # type: ignore[attr-defined]

    def _result_window(self, title: str, result: str, rewrite: bool) -> str:
        from quill.apps.inkwell_writing_windows import AiResultDialog

        dialog = AiResultDialog(self.frame, title, result, rewrite=rewrite)
        try:
            self._show_modal_dialog(dialog, f"AI: {title}")  # type: ignore[attr-defined]
            return str(dialog.action)
        finally:
            dialog.Destroy()

    def _review_window(self, original: str, revised: str) -> str | None:
        """Each change to accept or reject; the text with the accepted ones, or ``None``."""
        from quill.apps.inkwell_writing_windows import ReviewChangesDialog
        from quill.core.inkwell_tools.change_review import apply, review

        found = review(original, revised)
        if not found.changes:
            self._announce("The AI changed nothing.")  # type: ignore[attr-defined]
            return None
        dialog = ReviewChangesDialog(self.frame, found, self._announce)  # type: ignore[attr-defined]
        try:
            if self._show_modal_dialog(dialog, "Review Each Change") != wx.ID_OK:  # type: ignore[attr-defined]
                return None
            return apply(found, dialog.accepted)
        finally:
            dialog.Destroy()

    # -- saved prompts ----------------------------------------------------- #

    def manage_saved_prompts(self) -> None:
        """AI > Manage Saved Prompts: add, edit and delete your own prompts."""
        from quill.apps.inkwell_writing_windows import SavedPromptsDialog

        tools = self._tools()  # type: ignore[attr-defined]
        dialog = SavedPromptsDialog(
            self.frame,
            tools.saved_prompts,
            self._ask_text,  # type: ignore[attr-defined]
            self._announce,  # type: ignore[attr-defined]
        )
        try:
            if self._show_modal_dialog(dialog, "Saved Prompts") != wx.ID_OK:  # type: ignore[attr-defined]
                return
            prompts = list(dialog.prompts)
        finally:
            dialog.Destroy()
        tools.saved_prompts = prompts
        self._save_tools()  # type: ignore[attr-defined]
        count = len(prompts)
        self._announce(f"{count} saved {'prompt' if count == 1 else 'prompts'}.")  # type: ignore[attr-defined]
