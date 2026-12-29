"""Quill Inkwell's tools for the text in any program: the Tools menu's second half.

The requirements are IW-SPELL-1, IW-SPELL-4, IW-SPELL-7 and IW-SPELL-8 here,
and in :mod:`quill.apps.inkwell_tools_more` the rest of the selection and
writing tools. Each command works on the program in front: from the Inkwell
key (:mod:`quill.apps.inkwell_prefix`) the focus is already there; from
Inkwell's own Tools menu Inkwell steps aside first, as Test Expansion Here
does, and works on the window that comes forward.

* **Spell Check the Selection** (F7) -- QUILL's spelling review over the
  selected text; the corrected text is put back.
* **Spell and Define the Word** (Shift+F7) -- the word before the cursor: its
  letters, phonetic spelling, syllables, meanings, synonyms; Enter puts the
  chosen synonym in its place.
* **Change Case of the Selection** (Shift+F3) -- UPPER, lower, Title or
  Sentence case, put back.
* **Count the Selection** (Ctrl+Alt+Shift+C) -- words, characters, lines and
  paragraphs, said.

**Putting it back** (:meth:`InkwellToolsMixin._put_back`) is the same promise
as every insertion Inkwell makes (FUX-07): only into the place the text came
from, checked again at the moment of writing, and only if the selection is
still the text that was read. Anywhere else nothing is written, Inkwell says
so, and the new text can be copied instead. A password box is never read.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.apps.inkwell_tools_more import InkwellToolsMoreMixin

__all__ = ["TOOL_ROWS", "InkwellToolsMixin"]

#: The Tools menu's tool rows: (attribute, label with its key, handler); "" is a separator.
TOOL_ROWS: tuple[tuple[str, str, str], ...] = (
    ("", "", ""),
    ("_tool_spell_id", "Spell &Check the Selection\tF7", "spell_check_selection"),
    ("_tool_define_id", "Spell and &Define the Word\tShift+F7", "look_up_word"),
    ("_tool_case_id", "C&hange Case of the Selection...\tShift+F3", "change_selection_case"),
    ("_tool_count_id", "Co&unt the Selection\tCtrl+Alt+Shift+C", "count_selection"),
    ("_tool_table_id", "Copy a &Table...\tCtrl+Alt+T", "capture_table"),
    ("", "", ""),
    ("_tool_symbols_id", "Symbols and &Emoji...\tCtrl+Shift+F2", "open_symbol_picker"),
    ("_tool_alt_id", "Insert by &Alt Code...\tCtrl+Shift+F3", "open_alt_code"),
    ("", "", ""),
    ("_tool_note_id", "&Quick Note...\tCtrl+Alt+N", "open_quick_note"),
    ("_tool_programs_id", "&Notes for Programs...\tCtrl+Alt+Shift+N", "edit_program_notes"),
)

_NO_SELECTION = "Select some text first, then press the key again."
_UNREADABLE = "Inkwell cannot read the selection in this program."
_PASSWORD = "That is a password field, so Inkwell does not read it."


class InkwellToolsMixin(InkwellToolsMoreMixin):
    """On ``QuillInkwellFrame``: the selection tools and their menu rows."""

    frame: Any
    _settings: Any

    # -- the menu --------------------------------------------------------------- #

    def _append_tool_rows(self, tools_menu: Any) -> None:
        """The tool rows, after Preferences and App Sounds."""
        bind = self.frame.Bind
        kept: list[Any] = []
        for attribute, label, handler in TOOL_ROWS:
            if not attribute:
                tools_menu.AppendSeparator()
                continue
            item_id = wx.NewIdRef()
            setattr(self, attribute, item_id)
            tools_menu.Append(item_id, label)
            bind(wx.EVT_MENU, lambda _e, h=handler: getattr(self, h)(), id=item_id)
            kept.append(item_id)
        self._keep_menu_ids(*kept)  # type: ignore[attr-defined]

    # -- where the text is ------------------------------------------------------ #

    def _in_place(self, action: Callable[[Any], None]) -> None:
        """Run *action* with the focused control of the program in front.

        From Inkwell's own menu, Inkwell steps aside first (as Test Expansion
        Here does), so the window behind it comes forward and is the one used.
        """
        target = self._destination_now()  # type: ignore[attr-defined]
        if target is None and self._inkwell_in_front():  # type: ignore[attr-defined]
            self._step_aside()  # type: ignore[attr-defined]
            self._after_focus_settles(lambda: action(self._destination_now()))  # type: ignore[attr-defined]
            return
        action(target)

    def _read_selection(self, target: Any) -> str | None:
        """The selected text in *target*, or ``None`` having said why there is none."""
        if target is None:
            self._announce("Put the cursor in another program first, then press the key.")  # type: ignore[attr-defined]
            return None
        if getattr(target, "protected", False):
            self._announce(_PASSWORD)  # type: ignore[attr-defined]
            return None
        try:
            selection = self._text_runtime().capture_selection(  # type: ignore[attr-defined]
                expected_window=target.window_handle
            )
        except Exception:  # noqa: BLE001 - unreadable is said, never a crash
            selection = None
        if selection is None:
            self._announce(_UNREADABLE)  # type: ignore[attr-defined]
            return None
        text = str(selection.selected_text or "")
        if not text.strip():
            self._announce(_NO_SELECTION)  # type: ignore[attr-defined]
            return None
        return text

    def _put_back(self, target: Any, original: str, new: str, done: str) -> None:
        """Replace *original* with *new* where it was selected, then say *done*.

        Only in the same control, and only while the same text is selected;
        otherwise nothing is written, that is said, and Copy is offered.
        """
        if new == original:
            self._announce("Nothing to change.")  # type: ignore[attr-defined]
            return
        try:
            self._bring_back(target.window_handle)  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 - the check below says whether it came back
            pass
        self._after_focus_settles(lambda: self._write_back(target, original, new, done))  # type: ignore[attr-defined]

    def _write_back(self, target: Any, original: str, new: str, done: str) -> None:
        from quill.core.expansion.destination import MOVED_REASON, refusal_sentence
        from quill.core.external_text import OperationStatus, TextReplacement

        now = self._destination_now()  # type: ignore[attr-defined]
        if now is None or not target.same_identity(now):
            self._not_put_back(new, f"Nothing was put back, because {MOVED_REASON}.")
            return
        try:
            result = self._text_runtime().replace_selection(  # type: ignore[attr-defined]
                TextReplacement(expected_source=original, replacement_text=new),
                expected_window=target.window_handle,
            )
        except Exception:  # noqa: BLE001 - a failure keeps the text to copy
            self._not_put_back(new, "Nothing was put back: Windows cannot say where the focus is.")
            return
        if result.status is OperationStatus.APPLIED:
            self._announce(done)  # type: ignore[attr-defined]
            return
        self._not_put_back(new, refusal_sentence(result, action="put back"))

    def _not_put_back(self, new: str, said: str) -> None:
        """Say why, and offer the new text as a copy (it is never typed elsewhere)."""
        self._pending_copy = new
        if self._ask_copy_instead(said):
            ok = self._copy_to_clipboard(new)  # type: ignore[attr-defined]
            self._announce("Copied the new text." if ok else "The clipboard could not be opened.")  # type: ignore[attr-defined]
        else:
            self._announce(said)  # type: ignore[attr-defined]

    def _ask_copy_instead(self, said: str) -> bool:
        """Yes copies the new text; the seam the tests answer."""
        answer = self._show_message_box(  # type: ignore[attr-defined]
            f"{said}\n\nCopy the new text to the clipboard instead?",
            "Not Put Back",
            wx.YES_NO | wx.YES_DEFAULT | wx.ICON_INFORMATION,
        )
        return bool(answer == wx.YES)

    def _tool_choose(self, title: str, label: str, help_text: str, rows: list[Any]) -> Any:
        """One choice from a list; the key, or ``None`` on Cancel."""
        from quill.apps.inkwell_tools_windows import ChoiceDialog

        dialog = ChoiceDialog(self.frame, title=title, label=label, help_text=help_text, rows=rows)
        try:
            if self._show_modal_dialog(dialog, title) != wx.ID_OK:  # type: ignore[attr-defined]
                return None
            return dialog.chosen
        finally:
            dialog.Destroy()

    # -- spelling ----------------------------------------------------------- #

    def spell_check_selection(self) -> None:
        """F7: QUILL's spelling review over the selection, and the result put back."""
        self._in_place(self._spell_check_in)

    def _spell_check_in(self, target: Any) -> None:
        text = self._read_selection(target)
        if text is None:
            return
        corrected = self._spelling_review(text)
        if corrected is None:
            return
        self._put_back(target, text, corrected, "Corrected.")

    def _spell_dictionary(self) -> set[str]:
        from quill.core.spellcheck import load_scope_dictionary

        try:
            return set(load_scope_dictionary("personal", None, None, None))
        except Exception:  # noqa: BLE001 - an unreadable list is an empty one
            return set()

    def _spelling_review(self, text: str) -> str | None:
        """The guided review over *text*; the corrected text, or ``None`` if none."""
        from quill.ui.spell_review import review_text

        buffer = [text]

        def apply(start: int, old_end: int, replacement: str) -> None:
            buffer[0] = buffer[0][:start] + replacement + buffer[0][old_end:]

        opened = review_text(
            wx,
            self.frame,
            text,
            apply,
            start_at=0,
            dictionary=self._spell_dictionary(),
            announce_fn=self._announce,  # type: ignore[attr-defined]
            settings=self._settings,
            show_modal=self._show_modal_dialog,  # type: ignore[attr-defined]
            scope_label="selection",
        )
        return buffer[0] if opened and buffer[0] != text else None

    def look_up_word(self) -> None:
        """Shift+F7: the word before the cursor, in a small window; Enter replaces it."""
        self._in_place(self._look_up_in)

    def _text_before_caret(self, target: Any) -> str | None:
        from quill.platform.windows.selection_capture import read_text_around_caret

        around = read_text_around_caret(target, 64, 0)
        return around[0] if around is not None else None

    def _look_up_in(self, target: Any) -> None:
        from quill.core.expansion.destination import HeldText
        from quill.core.inkwell_tools.word_info import word_and_tail, word_report

        if target is None or getattr(target, "protected", False):
            self._announce(_PASSWORD if target is not None else _UNREADABLE)  # type: ignore[attr-defined]
            return
        before = self._text_before_caret(target)
        word, tail = word_and_tail(before or "")
        if not word:
            self._announce("No word just before the cursor. Type one, then press the key.")  # type: ignore[attr-defined]
            return
        report = word_report(word, dictionary=self._spell_dictionary())
        chosen = self._word_window(report)
        if not chosen or chosen == word:
            return
        held = HeldText(chosen + tail, target, backspace_count=len(word) + len(tail))
        self._insert_held(held)  # type: ignore[attr-defined]

    def _word_window(self, report: Any) -> str | None:
        from quill.apps.inkwell_tools_windows import WordInfoDialog

        define = None if self._safe_mode else lambda: self._define_with_ai(report.word)  # type: ignore[attr-defined]
        dialog = WordInfoDialog(self.frame, report, define=define)
        try:
            if self._show_modal_dialog(dialog, f"Word: {report.word}") != wx.ID_OK:  # type: ignore[attr-defined]
                return None
            return dialog.chosen
        finally:
            dialog.Destroy()

    def _define_with_ai(self, word: str) -> None:
        """Define with AI: only the word goes, and only on this press."""
        prompt = (
            f'Define the English word "{word}" in one or two plain sentences for a '
            "general reader. Write only the definition."
        )
        self._app_ai_request(  # type: ignore[attr-defined]
            prompt,
            lambda answer: self._app_ai_show(answer, title=f"Definition of {word}"),  # type: ignore[attr-defined]
            working=f"Asking for a definition of {word}.",
        )

    # -- case and counts ------------------------------------------------------ #

    def change_selection_case(self) -> None:
        """Shift+F3: UPPER, lower, Title or Sentence case for the selection."""
        self._in_place(self._change_case_in)

    def _change_case_in(self, target: Any) -> None:
        from quill.core.inkwell_tools.text_tools import CASE_MODES, change_case

        text = self._read_selection(target)
        if text is None:
            return
        mode = self._tool_choose(
            "Change Case",
            "&Case:",
            "The case to give the selected text. Enter changes it in place.",
            [(mode_id, label) for mode_id, label, _rule in CASE_MODES],
        )
        if mode is None:
            return
        label = next(label for mode_id, label, _r in CASE_MODES if mode_id == mode)
        self._put_back(target, text, change_case(text, str(mode)), f"Changed to {label}.")

    def count_selection(self) -> None:
        """Ctrl+Alt+Shift+C: words, characters, lines and paragraphs of the selection."""
        self._in_place(self._count_in)

    def _count_in(self, target: Any) -> None:
        from quill.core.inkwell_tools.text_tools import count_sentence

        text = self._read_selection(target)
        if text is not None:
            self._announce(count_sentence(text))  # type: ignore[attr-defined]
