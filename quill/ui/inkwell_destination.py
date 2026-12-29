"""Quill Inkwell types only into the place the text was meant for (FUX-07).

Two of Inkwell's insertions put a window of Inkwell's own between choosing the
text and typing it: **Quick Insert** (the picker, then perhaps a fill-in form)
and an abbreviation or snippet **with fields** (the fill-in form). While that
window is open the focus is Inkwell's, so the place to type has to be given
back before anything is typed -- and giving it back can fail: Windows refuses
to bring a window forward, the program was closed or restarted, another window
came up, or the focus landed on a different field.

So the place is captured **before** Inkwell's window opens -- the window, its
process and the focused control (:func:`probe_focused_target`) -- and checked
again at the moment of typing (:meth:`InkwellTextRuntime.replace_typed_text`
with ``expected_target``). Anywhere else, nothing is typed: the text is kept
and **Text Not Typed** (:mod:`quill.ui.held_text_dialog`) offers Insert (go
back there and try again) or Copy. It is never typed into whatever happens to
be in front, and its words are never read aloud.

Mixed into :class:`~quill.apps.inkwell.QuillInkwellFrame`; Quick Insert lives
here rather than in ``inkwell.py`` because typing it is this module's whole
concern.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any

from quill.core.expansion.destination import HeldOffer, HeldText, held_offer
from quill.core.external_text import ExternalTextReason, TargetSnapshot, TextCapability

__all__ = ["FOCUS_SETTLE_MS", "InkwellDestinationMixin"]

#: How long to let the focus land after giving it back, before checking it.
FOCUS_SETTLE_MS = 150

_NOWHERE = "Nothing to insert into; copied to the clipboard instead."
_NO_CLIPBOARD = "Nothing to insert into, and the clipboard could not be opened."
_COPIED = "Copied the text to the clipboard."
_COPY_FAILED = "The clipboard could not be opened."
_COPY_REPLACEMENT = HeldOffer(
    "Nothing was typed. Choose Copy Replacement to paste it yourself, or Cancel.",
    can_insert=False,
    copy_replacement=True,
)
#: The statistics window's title (IW-SR-8).
STATISTICS_TITLE = "Inkwell Statistics"
#: The action name these outcomes are kept under, for F9 and Activity (FUX-04).
_ACTION = "Insert Text"


def _keep(summary: str, *, failed: bool = False) -> None:
    """Keep an outcome already said, so F9 and Activity (Shift+F9) find it."""
    from quill.ui.outcome_report import keep_outcome

    keep_outcome(_ACTION, summary, failed=failed)


class InkwellDestinationMixin:
    """Capture the place before Inkwell's own window opens; type only there."""

    frame: Any
    _library: Any
    _data_dir: Any
    _library_stamp: Any
    _copy_replacement_open = False

    # Provided by the shell and the expansion mixin.
    def _announce(self, message: str, *, force: bool = False, sound: str = "") -> None:
        raise NotImplementedError

    def _show_modal_dialog(self, dialog: object, label: str) -> int:
        raise NotImplementedError

    def _copy_to_clipboard(self, text: str) -> bool:
        raise NotImplementedError

    def _clipboard_text(self) -> str:
        raise NotImplementedError

    def _injection_mode_now(self, match: Any = None) -> str:
        raise NotImplementedError

    # -- seams (the tests replace these) ----------------------------------- #

    def _destination_now(self) -> TargetSnapshot | None:
        """The focused control now, or ``None`` when it is Inkwell's own or
        cannot be read. Never its text."""
        try:
            from quill.platform.windows.external_target import probe_focused_target

            target = probe_focused_target()
        except Exception:  # noqa: BLE001 - not Windows, or nothing readable
            return None
        if not target.target_id or not target.window_handle:
            return None
        if target.process_id == os.getpid():
            return None  # Inkwell never types into itself
        return target

    def _text_runtime(self) -> Any:
        from quill.platform.windows.text_runtime import InkwellTextRuntime

        return InkwellTextRuntime()

    def _bring_back(self, window: int) -> None:
        from quill.platform.windows.foreground import force_foreground_window

        force_foreground_window(window)

    def _after_focus_settles(self, action: Callable[[], None]) -> None:
        import wx

        wx.CallLater(FOCUS_SETTLE_MS, action)

    def _ask_held(self, offer: HeldOffer) -> str | None:
        from quill.ui.held_text_dialog import ask_held_text

        return ask_held_text(self.frame, offer, self._show_modal_dialog)

    # -- Quick Insert -------------------------------------------------------- #

    def open_quick_insert(self) -> None:
        """Pick an abbreviation and type its expansion where you were working.

        Inkwell's window is in front while the picker is open, so the place is
        remembered first and the expansion is typed after the focus is given
        back -- only if it is the same place.
        """
        import wx

        from quill.core.abbreviations import (
            record_use,
            resolve_expansion,
            save_abbreviation_library,
        )
        from quill.ui.fill_in_dialog import prompt_for_fields
        from quill.ui.quick_insert_dialog import QuickInsertDialog

        start = self._destination_now()
        dlg = QuickInsertDialog(self.frame, self._library, self._announce)
        result = self._show_modal_dialog(dlg.dialog, "Quick Insert")
        chosen = dlg.chosen
        action = getattr(dlg, "action", "insert")
        dlg.close()
        if result != wx.ID_OK or chosen is None:
            return
        if action == "view":
            self.view_entry(chosen)
            return
        from quill.core.expansion.compose import entry_template

        # Nested entries come in with their questions; a loop is refused aloud.
        template, problem = entry_template(chosen, self._library)
        if problem:
            self._announce(problem)
        filled = prompt_for_fields(
            self.frame, template, self._show_modal_dialog, title=chosen.abbreviation
        )
        if filled is None:
            return
        text, cursor_offset, has_cursor = resolve_expansion(filled, self._clipboard_text())
        record_use(self._library, chosen.id)
        self._count_expansion("", text)  # nothing was typed for it but the search
        save_abbreviation_library(self._library, self._data_dir)
        self._library_stamp = None
        caret_from_end = len(text) - cursor_offset if has_cursor else 0
        self._insert_held(HeldText(text, start, caret_from_end=caret_from_end))

    # -- windows that stay open (IW-TXT-2, IW-SR-8) --------------------------- #

    def _viewer_places(self) -> Any:
        from quill.ui.inkwell_text_viewer import ViewerPlaces

        places = getattr(self, "_viewers", None)
        if places is None:
            places = self._viewers = ViewerPlaces()
        return places

    def view_entry(self, entry: Any) -> Any:
        """Quick Insert's View: *entry* read-only, in a window that stays open."""
        from quill.ui.inkwell_text_viewer import ENTRY_TITLE_PREFIX, show_text

        return show_text(
            self.frame,
            self._viewer_places(),
            f"entry:{entry.id}",
            f"{ENTRY_TITLE_PREFIX}{entry.abbreviation}",
            entry.expansion,
        )

    def open_statistics(self) -> Any:
        """Abbreviations > Statistics: the plain-text report, in a window that stays open."""
        import datetime

        from quill.core.expansion.statistics import load_log, report
        from quill.ui.inkwell_text_viewer import show_text

        text = report(
            self._library.abbreviations,
            load_log(self._data_dir),
            today=datetime.date.today(),
        )
        return show_text(self.frame, self._viewer_places(), "statistics", STATISTICS_TITLE, text)

    def _count_expansion(self, trigger: str, text: str) -> None:
        """One expansion into the statistics: a count and characters, never words."""
        import datetime

        from quill.core.expansion import statistics

        try:
            log = statistics.load_log(self._data_dir)
            log.record(statistics.characters_saved(trigger, text), today=datetime.date.today())
            statistics.save_log(self._data_dir, log)
        except Exception:  # noqa: BLE001 - a count must never stop an expansion
            pass

    # -- Test Expansion Here (IW-SR-1) --------------------------------------- #

    def test_expansion_here(self) -> None:
        """Type a test sentence where you are, read it back and say what arrived.

        From the Test Expansion key the focus is already in the program to
        test. From Inkwell's own menu it is Inkwell's, so Inkwell steps aside
        first and tests the window that comes forward.
        """
        target = self._destination_now()
        if target is None and self._inkwell_in_front():
            self._step_aside()
            self._after_focus_settles(lambda: self._run_arrival_test(self._destination_now()))
            return
        self._run_arrival_test(target)

    def _inkwell_in_front(self) -> bool:
        try:
            return bool(self.frame.IsActive())
        except Exception:  # noqa: BLE001 - a frame being destroyed is not in front
            return False

    def _step_aside(self) -> None:
        """Let the window behind Inkwell's come forward, as minimising does."""
        try:
            self.frame.Iconize(True)
        except Exception:  # noqa: BLE001 - the test then says there is nothing to test
            pass

    def _run_arrival_test(self, target: TargetSnapshot | None) -> None:
        from quill.core.expansion.arrival_check import (
            TEST_SENTENCE,
            ArrivalVerdict,
            outcome_sentence,
        )
        from quill.core.expansion.destination import failure_reason
        from quill.ui.outcome_report import keep_outcome

        if target is None:
            said = (
                "Nothing to test: put the cursor in a text field in another program, "
                "then press the Test Expansion key."
            )
        elif self._injection_mode_now() == "paste":
            said = (
                "Nothing to test here: Offer a copy to paste instead of typing is on, "
                "so Inkwell does not type into this program."
            )
        else:
            try:
                verdict, result = self._text_runtime().test_arrival(
                    TEST_SENTENCE, expected_target=target
                )
                reason = failure_reason(result) if verdict is ArrivalVerdict.NOT_TYPED else ""
            except Exception:  # noqa: BLE001 - a test that cannot run says so
                verdict, reason = ArrivalVerdict.NOT_TYPED, "Windows cannot say where the focus is"
            said = outcome_sentence(verdict, reason)
            keep_outcome("Test Expansion Here", said, failed=verdict is not ArrivalVerdict.PASSED)
        self._announce(said)

    # -- text that may not have arrived (IW-SR-1) ----------------------------- #

    def _keep_unconfirmed(self, text: str) -> None:
        """Keep *text* for Edit > Copy Unconfirmed Text; never spoken, never logged."""
        self._unconfirmed_text = text

    def _has_unconfirmed_text(self) -> bool:
        return bool(getattr(self, "_unconfirmed_text", ""))

    def copy_unconfirmed_text(self) -> None:
        """Edit > Copy Unconfirmed Text: the last text whose arrival was not seen."""
        text = getattr(self, "_unconfirmed_text", "")
        if not text:
            self._announce("No text is waiting: every expansion so far was seen to arrive.")
            return
        if self._copy_to_clipboard(text):
            self._unconfirmed_text = ""
            said = "Copied the text that may not have arrived. Paste it where it belongs."
        else:
            said = _COPY_FAILED
        _keep(said, failed=said == _COPY_FAILED)
        self._announce(said)

    # -- typing it, or keeping it ------------------------------------------- #

    def _insert_held(self, held: HeldText, after: Callable[[], None] | None = None) -> None:
        """Give the focus back to *held*'s place, then type there or keep it.

        *after* runs once the text is typed (an expansion's undo and sound).
        """
        if held.target is None:
            copied = self._copy_to_clipboard(held.text)
            said = _NOWHERE if copied else _NO_CLIPBOARD
            _keep(said, failed=not copied)
            self._announce(said)
            return
        try:
            self._bring_back(held.window)
        except Exception:  # noqa: BLE001 - the check before typing says if it did not
            pass
        self._after_focus_settles(lambda: self._type_held(held, after))

    def _offer_copy_replacement(self, held: HeldText) -> None:
        """Offer a manual copy only while the same writable control still has focus."""
        current = self._destination_now()
        if (
            self._copy_replacement_open
            or current is None
            or held.target is None
            or not held.target.same_identity(current)
            or current.protected
            or current.privilege_match is False
            or not current.supports(TextCapability.INSERT_TEXT)
        ):
            return
        self._copy_replacement_open = True
        try:
            # Copy only the replacement. The original trigger character is
            # still in the destination and must not be pasted a second time.
            self._offer_held(held, _COPY_REPLACEMENT)
        finally:
            self._copy_replacement_open = False

    def _type_held(self, held: HeldText, after: Callable[[], None] | None = None) -> None:
        """Type *held* if its place is in front; otherwise keep it and offer."""
        if (held.delivery or self._injection_mode_now()) == "paste":
            self._offer_copy_replacement(held)
            return
        try:
            result = self._text_runtime().replace_typed_text(
                held.text,
                backspace_count=held.backspace_count,
                expected_window=held.window,
                expected_target=held.target,
                trailing_text=held.trailing_text,
                caret_from_end=held.caret_from_end,
            )
        except Exception:  # noqa: BLE001 - a failure keeps the text, never loses it
            from quill.core.external_text import OperationResult, OperationStatus

            result = OperationResult(
                OperationStatus.FAILED, ExternalTextReason.ADAPTER_UNAVAILABLE, ""
            )
        offer = held_offer(result)
        if result.reason is ExternalTextReason.TYPED_UNCONFIRMED:
            self._keep_unconfirmed(held.text)
        if offer is None:
            if after is not None:
                after()
            return
        self._offer_held(held, offer, after)

    def _offer_held(
        self, held: HeldText, offer: HeldOffer, after: Callable[[], None] | None = None
    ) -> None:
        """Text Not Typed: Insert tries the same place again; Copy copies."""
        from quill.ui.held_text_dialog import COPY, INSERT

        choice = self._ask_held(offer)
        if choice == INSERT and offer.can_insert:
            self._insert_held(held, after)
            return
        said = ""
        if choice == COPY:
            copied = self._copy_to_clipboard(held.text)
            said = _COPIED if copied else _COPY_FAILED
            _keep(said, failed=not copied)
        # Copy or Cancel: back to where you were, so a paste is one key away,
        # and the sentence after the focus lands, so the reader's announcement
        # of that program does not cut it off.
        if held.window:
            try:
                self._bring_back(held.window)
            except Exception:  # noqa: BLE001 - staying in Inkwell is harmless
                pass
        if said:
            self._after_focus_settles(lambda: self._announce(said))
