"""Abbreviations in a QUILL Lite document: expansion as you type, the gallery, the manager.

Split out of :mod:`quill.apps.lite_window_typing` (GATE-11) when that module
gained AutoCorrect and Enter-in-a-list and reached its line cap. The cut is a
real seam: everything here is about the abbreviation *library* -- matching a
trigger, picking a snippet, editing the list -- while the typing module is
about what a keystroke does. :class:`~quill.apps.lite_window_typing.DocumentTypingMixin`
inherits this, so every window and every test stub that had the one still has
both.

**Abbreviations** (:mod:`quill.core.abbreviations`, QUILL's own engine and
QUILL's own manager dialog). Type ``addr`` and a space and get your address.
The library is QUILL Lite's own by default, in QUILL Lite's own data folder,
unless Preferences says share QUILL's. Entries in the AutoCorrect category are
misspelling corrections rather than abbreviations, and never expand here
(:mod:`quill.core.autocorrect` uses them instead).
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.abbreviations import is_trigger_char, try_expand
from quill.core.sound_events import SoundEvent
from quill.core.text_units import native_length
from quill.ui.atomic_edit import replace_as_one_undo

__all__ = ["DocumentAbbreviationsMixin"]


def _abbreviation_context(control: Any, caret: int, library: Any) -> str:
    """Read only the word ending at the trigger, with room for its left boundary."""
    start = max(0, caret - 64)
    text = control.GetRange(start, caret)
    if start and not any(c.isspace() for c in text[:-1]):
        # Never match just the tail of a longer word. Widen the range only
        # for a potentially long shortcut, allowing two UTF-16 units per
        # character plus the left boundary and the trigger.
        longest = max(
            (
                len(t)
                for a in library.abbreviations
                if a.enabled
                for t in (a.abbreviation, *a.aliases)
            ),
            default=0,
        )
        wider = max(0, caret - (2 * longest + 2))
        if wider >= start:
            return ""
        text = control.GetRange(wider, caret)
        if wider and not any(c.isspace() for c in text[:-1]):
            return ""
    return str(text)


class DocumentAbbreviationsMixin:
    """Abbreviation expansion, the snippet gallery and the abbreviation manager."""

    def _maybe_expand(self) -> None:
        """Expand the word before the caret if it is an abbreviation.

        Guarded end to end: an expansion that raises must not be able to eat a
        keystroke, and the clipboard provider is passed rather than the
        clipboard text so ``${clipboard}`` costs a clipboard open only on the
        rare expansion that actually uses it -- not once per keystroke.
        """
        library: Any = self.app.abbreviations
        if library is None:
            return
        try:
            caret = self.control.GetInsertionPoint()
            # An abbreviation is recognised by the character that follows it, so
            # a keystroke that is not a trigger cannot possibly expand anything.
            # Asked first, and asked of one character, because the answer is no
            # for every letter anybody types and the alternative was reading the
            # whole document to find that out (bad.md T1).
            if caret < 2 or not is_trigger_char(self.control.GetRange(caret - 1, caret)):
                return
            text = _abbreviation_context(self.control, caret, library)
            match = try_expand(text, len(text), library, clipboard_provider=self._clipboard_text)
        except Exception:  # noqa: BLE001 - expansion must never break typing
            return
        if match is None:
            return
        if not self._fill_in_fields(match):
            return  # cancelled: the trigger stays exactly as it was typed
        # An expansion is the app typing several words on your behalf, which is
        # the largest thing that happens in this editor without anybody pressing
        # a key for it -- and a screen reader says nothing at all, because no
        # focus moved and no control was named.
        self._cue(SoundEvent.ABBREVIATION_EXPANDED)
        # Match offsets are Python indices in the slice. Work back from the
        # native caret so earlier emoji and normalized line endings do not
        # change the edit range. The one-character trigger stays in place.
        end = caret - 1
        start = end - native_length(text[match.token_start : match.token_end])
        replace_as_one_undo(self.control, start, end, match.resolved_text)
        before_cursor = (
            match.resolved_text[: match.cursor_offset] if match.has_cursor else match.resolved_text
        )
        landing = start + native_length(before_cursor)
        if match.trailing_space:
            self.control.WriteText(" ")
        self.control.SetInsertionPoint(min(landing, self.control.GetLastPosition()))
        self._set_modified(True)
        self._touch_status()
        self._announce(f"Expanded to {match.resolved_text.strip()[:60]}")

    def _fill_in_fields(self, match: Any) -> bool:
        """Ask an expansion's fields before it goes in, as QUILL does. False is Cancel.

        ``${field:Label}``, ``${input:Label}`` and ``${choice:Label|a|b}`` are
        asked in the family's one form (:mod:`quill.ui.fill_in_dialog`), the same
        call QUILL's abbreviations make, so one library answers the same way in
        both editors. The text is then resolved again from the filled template,
        so ``${cursor}`` still lands where the template put it.
        """
        from quill.core.expansion.fields import has_fields

        entry = getattr(match, "abbreviation", None)
        if getattr(match, "problem", ""):
            self._announce(match.problem)  # a nested entry was refused: say why
        # The template, not the stored text: nested entries and captures are in it.
        template = getattr(match, "template", "") or getattr(entry, "expansion", "")
        if entry is None or not has_fields(template):
            return True
        filled = self._ask_fields(template, entry.abbreviation)
        if filled is None:
            return False
        from quill.core.abbreviations import resolve_expansion

        text, cursor_offset, has_cursor = resolve_expansion(filled, self._clipboard_text())
        match.resolved_text, match.cursor_offset, match.has_cursor = text, cursor_offset, has_cursor
        return True

    def _ask_fields(self, expansion: str, title: str) -> str | None:
        from quill.ui.dialog_contract import show_modal_dialog
        from quill.ui.fill_in_dialog import prompt_for_fields

        filled = prompt_for_fields(self, expansion, show_modal_dialog, title=title)
        self.control.SetFocus()
        return filled

    def cmd_toggle_abbreviations(self) -> None:
        """Alt+Shift+A: expansion on or off, without opening a dialog.

        The same switch Customize Features carries, on a key, because this is
        the one feature that acts *while you type*: the moment you want it off
        is the moment it has just expanded something you meant to keep, and
        three keystrokes of dialog in that moment is three too many.

        Everything the area owns follows -- the library is loaded or dropped and
        the menus are rebuilt -- so turning it off here really does stop the
        expansion rather than only stopping the menu item.
        """
        features = self.app.features
        if features is None:  # pragma: no cover - only before the app has loaded
            return
        enabled = self.app.feature_enabled("abbreviations")
        features.set_enabled("abbreviations", not enabled)
        self.app.save_features()
        self.app.reload_abbreviations()
        # After this event, not during it: the menu bar being rebuilt is the one
        # this command was just chosen from, and wxMSW does not survive having
        # a menu deleted while it is still dispatching that menu's event.
        wx.CallAfter(self.app.rebuild_all_menus)
        self._announce("Abbreviations off" if enabled else "Abbreviations on")

    def cmd_snippet_gallery(self) -> None:
        """Ctrl+Alt+Shift+Home: pick a snippet from a list and put it in.

        The half QUILL Lite did not have. Abbreviations expand when you *type the
        trigger*, which is perfect for the six you use daily and useless for the
        fortieth one, whose trigger you cannot remember -- and a manager is for
        editing them, not for reaching them. QUILL has had a gallery since its
        snippets shipped; this is the same surface at QUILL Lite's scale
        (bad.md 4.2 Tier 3, P3.6).

        "Snippet" rather than "abbreviation" in the title, because it is the
        name the bigger product uses for the same idea and a person moving
        between the two should not have to learn that they are the same thing.
        The store, the triggers and the manager are unchanged and still say
        abbreviation -- renaming those would move every key, every menu row and
        every line of documentation for a wording preference.

        Ordered by :func:`quill.core.abbreviations.quick_insert_order`, so the
        ones actually used rise to the top of the list rather than sitting in
        whatever order they were added.
        """
        from quill.apps.lite_dialogs import choose_from_rows
        from quill.core.abbreviations import quick_insert_order, resolve_expansion

        library = self.app.abbreviations
        if library is None:
            self._announce("Abbreviations are switched off. Alt+Shift+A turns them back on")
            return
        entries = quick_insert_order(library)
        if not entries:
            self._announce("There are no snippets yet. Manage Abbreviations adds one")
            return
        rows = []
        for entry in entries:
            # The trigger *and* a preview of what it writes: the trigger alone
            # is the thing somebody came here because they could not remember.
            preview = " ".join(entry.expansion.split())[:60]
            rows.append((entry.id, f"{entry.abbreviation}: {preview}"))
        chosen = choose_from_rows(
            self,
            title="Snippets",
            label="Snippets, most used first:",
            help_text=(
                "Choose one and press Enter to put it in at the cursor. These are "
                "the same abbreviations that expand as you type; this is the way "
                "in when you cannot remember the trigger."
            ),
            rows=rows,
        )
        self.control.SetFocus()
        if not isinstance(chosen, str):
            return
        entry = next((one for one in entries if one.id == chosen), None)
        if entry is None:
            return
        # ``_clipboard_text`` is DocumentClipboardMixin's -- the same reader the
        # typed expansion uses, so a clipboard snippet inserts the same thing
        # whichever route reached it.
        from quill.core.expansion.compose import entry_template
        from quill.core.expansion.fields import has_fields

        expansion, problem = entry_template(entry, library)
        if problem:
            self._announce(problem)

        if has_fields(expansion):
            # The fields QUILL asks for, asked the same way (the typed route too).
            filled = self._ask_fields(expansion, entry.abbreviation)
            if filled is None:
                return
            expansion = filled
        text, offset, has_cursor = resolve_expansion(expansion, self._clipboard_text())
        self.control.WriteText(text)
        if has_cursor:
            # The cursor placeholder, honoured the same way the typed expansion
            # honours it -- a snippet that puts the caret in the wrong place
            # through one route and the right place through the other is two
            # features wearing one name. Counted back from the end of what was
            # written, which is where WriteText leaves the caret -- in the
            # control's units, so an emoji after the placeholder (two positions,
            # one character) does not leave the caret a step short of it, or
            # inside the emoji itself.
            back = native_length(text[offset:])
            self.control.SetInsertionPoint(max(0, self.control.GetInsertionPoint() - back))
        self._set_modified(True)
        self._touch_status()
        self._announce(f"Inserted {entry.abbreviation}")

    def cmd_manage_abbreviations(self) -> None:
        """QUILL's own abbreviation manager, over whichever library is in use."""
        from quill.ui.abbreviation_manager_dialog import AbbreviationManagerDialog

        library = self.app.abbreviations
        if library is None:
            self._announce("Abbreviations are switched off. Alt+Shift+A turns them back on")
            return
        from quill.ui.dialog_contract import show_modal_dialog

        dialog = AbbreviationManagerDialog(self, library, self)
        try:
            show_modal_dialog(dialog.dialog, "Manage Abbreviations")
        finally:
            dialog.close()
        # The dialog edits the library object in place; the write back is ours,
        # and the reload is what makes a second window see the same list.
        self.app.save_abbreviations()
        self.app.reload_abbreviations()
        self.control.SetFocus()
