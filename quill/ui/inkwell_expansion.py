"""InkwellExpansionMixin -- the system-wide expansion service, as a mixin.

Extracted from :mod:`quill.apps.inkwell` so the app module stays a shell (menus,
window, commands) and the service that actually watches typing and types
expansions lives on its own, in the same mixin style QUILL's own frame uses.

The host must supply ``self.frame``, ``self._safe_mode``, ``self._data_dir``,
``self._settings``, ``self._library``, ``self._announce``,
``self._show_message_box``, ``self._reload_list``, and ``self._refresh_status``.
"""

from __future__ import annotations

import contextlib
import logging
from collections.abc import Callable
from dataclasses import replace
from typing import Any

import wx

from quill.core.abbreviations import (
    AbbreviationLibrary,
    load_abbreviation_library,
    record_use,
    save_abbreviation_library,
)
from quill.core.expansion.destination import HeldText
from quill.core.expansion.matcher import GlobalMatch
from quill.core.snippets import SnippetLibrary, load_snippet_library, snippet_library_path
from quill.ui.inkwell_key_typing import InkwellKeyTypingMixin
from quill.ui.inkwell_outcomes import InkwellOutcomesMixin
from quill.ui.inkwell_trigger_choice import InkwellTriggerChoiceMixin
from quill.ui.inkwell_uia_warm_up import warm_up_ui_automation

logger = logging.getLogger(__name__)

#: How often batched usage counts reach disk. Writing on every expansion would
#: put a disk write in the middle of someone's typing.
USAGE_SAVE_EVERY = 10

#: How long after the hook starts UI Automation is warmed up: late enough to
#: stay clear of the window opening, early enough to beat the first expansion.
UIA_WARM_UP_DELAY_MS = 1500


def _fields_template(match: GlobalMatch) -> str:
    """What the fill-in form reads: a snippet's body in the abbreviations' grammar.

    A snippet's ``${choice:A|B|C}`` has no label; read as an abbreviation's
    ``${choice:Label|a|b}`` its first option would become the question
    (:func:`quill.core.expansion.fields.from_snippet_body`).
    """
    from quill.core.expansion.fields import from_snippet_body

    return from_snippet_body(match.template) if match.snippet is not None else match.template


def _has_fields(match: GlobalMatch) -> bool:
    from quill.core.expansion.fields import has_fields

    return has_fields(_fields_template(match))


def _library_shape(library: AbbreviationLibrary) -> tuple[object, ...]:
    """What a person changes in a library, without the use counts Inkwell and
    QUILL write after every expansion -- so "updated" is said for an edit only."""
    return (
        tuple((a.abbreviation, a.expansion, a.enabled, a.category) for a in library.abbreviations),
        tuple(library.disabled_groups),
    )


def _caret_from_end(match: GlobalMatch) -> int:
    """How far back from the end of the expansion the caret should finish."""
    return len(match.text) - match.cursor_offset if match.has_cursor else 0


def _tail(match: GlobalMatch) -> str:
    """What follows the expansion: the trigger character and any space."""
    return match.trigger_char + (" " if match.trailing_space else "")


def _undo_allowed(match: GlobalMatch) -> bool:
    """Whether Backspace straight after may take *match* back (not with keys)."""
    from quill.core.expansion.keys import backspace_undo_allowed

    return backspace_undo_allowed(match.template or match.text)


class InkwellExpansionMixin(InkwellKeyTypingMixin, InkwellOutcomesMixin, InkwellTriggerChoiceMixin):
    """Installs the keyboard hook and performs expansions."""

    # From InkwellDestinationMixin (inkwell_destination.py), on the same frame.
    _text_runtime: Callable[[], Any]
    _destination_now: Callable[[], Any]
    _insert_held: Callable[..., None]
    _offer_copy_replacement: Callable[[HeldText], None]
    _copy_replacement_queued = False

    # -- expansion service -------------------------------------------------------

    def _start_expansion(self) -> None:
        """Install the keyboard hook. Announces, rather than fails silently, if
        Windows refuses -- a quiet failure here looks like a broken feature."""
        if self._hook is not None or self._safe_mode:
            return
        try:
            from quill.platform.windows.expansion_hook import ExpansionHook
        except Exception:  # noqa: BLE001 - non-Windows, or ctypes unavailable
            self._announce("System-wide expansion needs Windows.")
            return
        self._hook = ExpansionHook(
            self._on_global_match,
            self._current_library,
            get_clipboard_text=self._clipboard_text,
            get_snippet_library=self._current_snippet_library,
            get_snippet_context=self._snippet_context,
            excluded_processes=lambda: set(self._settings.excluded_processes),
            on_undo=self._on_global_undo,
            on_unreachable_window=self._on_unreachable_window,
            # Learn mode, near misses, AutoCorrect and the spelling alert read
            # their switches from here on every word (inkwell_outcomes).
            get_options=lambda: self._settings,
            on_notice=self._on_hook_notice,
        )
        self._hook.start()
        wx.CallLater(500, self._confirm_hook_installed)
        wx.CallLater(UIA_WARM_UP_DELAY_MS, self._warm_up_ui_automation)

    def _warm_up_ui_automation(self) -> None:
        """Once per run, in the background (:func:`warm_up_ui_automation`)."""
        if getattr(self, "_uia_warmed", False) or self._safe_mode or self._hook is None:
            return
        self._uia_warmed = True
        tasks = getattr(self, "_task_manager", None)
        if tasks is None:
            return
        try:
            tasks.submit(
                "inkwell-uia-warm-up",
                # The manager passes cancellation_token and friends; the warm-up takes none.
                lambda **_kw: warm_up_ui_automation(),
                on_success=None,
                on_failure=None,
            )
        except Exception:  # noqa: BLE001 - shutting down: the warm-up is not needed
            logger.info("UI Automation warm-up not started", exc_info=True)

    def _confirm_hook_installed(self) -> None:
        # Half a second after start: the window may already be closed, and a
        # deleted status label is falsy rather than None.
        if not getattr(self, "_status_text", None):
            return
        if self._hook is not None and not getattr(self._hook, "installed", False):
            self._show_message_box(
                "Quill Inkwell could not watch for abbreviations.\n\n"
                "Windows refused the keyboard hook. This usually means another "
                "program is already using it, or Inkwell needs to run at the same "
                "privilege level as the application you are typing into.",
                "Expansion unavailable",
                wx.ICON_WARNING | wx.OK,
            )
        self._refresh_status()

    def _stop_expansion(self) -> None:
        if self._hook is not None:
            self._hook.stop()
            self._hook = None
        stop_learning = getattr(self, "_stop_suggestions", None)  # inkwell_suggestions
        if callable(stop_learning):
            stop_learning()
        if getattr(self, "_uses_pending", 0):
            self._flush_usage(stopping=True)

    def _restore_usage(self) -> None:
        """Carry unconfirmed counts over a library reload without replaying increments."""
        pending = getattr(self, "_usage_counts", {})
        for entry in self._library.abbreviations:
            if entry.id in pending:
                count, last = pending[entry.id]
                entry.usage_count = max(entry.usage_count, count)
                entry.last_used = max(entry.last_used, last)

    def _flush_usage(self, *, stopping: bool = False) -> None:
        self._restore_usage()
        try:
            save_abbreviation_library(self._library, self._data_dir)
        except (OSError, ValueError, TypeError):
            if stopping:
                self._announce("Usage counts could not be saved, check the data folder.")
            elif not getattr(self, "_usage_warned", False):
                self._usage_warned = True
                self._announce(
                    "Usage counts could not be saved, Inkwell will retry on the next expansion."
                )
            return
        self._uses_pending = 0
        self._usage_counts = {}
        self._usage_warned = False
        self._library_stamp = None

    def _current_library(self) -> AbbreviationLibrary:
        """The library as the hook should see it right now.

        Re-read from disk when the file changed, so an abbreviation added in
        QUILL is usable here without restarting either app -- the whole point of
        one shared library.
        """
        from quill.core.abbreviations import _ABBREVIATIONS_FILE  # noqa: PLC2701

        path = self._data_dir / _ABBREVIATIONS_FILE
        try:
            stamp = path.stat().st_mtime_ns
        except OSError:
            return self._merged_library(self._library)
        if stamp != getattr(self, "_library_stamp", None):
            before = _library_shape(self._library)
            outside = getattr(self, "_library_stamp", None) is not None
            self._library = load_abbreviation_library(self._data_dir)
            self._library_stamp = stamp
            wx.CallAfter(self._reload_list)
            if outside and _library_shape(self._library) != before:
                # Changed in QUILL, QUILL Lite or by hand, not by a use count.
                wx.CallAfter(self._library_updated)
        return self._merged_library(self._library)

    def _current_snippet_library(self) -> SnippetLibrary:
        """Return shared snippets, reloading edits made by the other app."""
        path = snippet_library_path()
        try:
            stamp = path.stat().st_mtime_ns
        except OSError:
            return self._snippet_library
        if stamp != getattr(self, "_snippet_library_stamp", None):
            try:
                self._snippet_library = load_snippet_library(path)
                self._snippet_library_stamp = stamp
            except Exception:  # noqa: BLE001 - a bad file cannot break typing
                return self._snippet_library
        return self._snippet_library

    def _snippet_context(self) -> dict[str, str]:
        """Capture bounded selection context only after a snippet matched."""
        from quill.platform.windows.text_runtime import InkwellTextRuntime

        selection = InkwellTextRuntime().capture_selection()
        if selection is None or not selection.selected_text:
            return {}
        return {"selection": selection.selected_text}

    def _merged_library(self, user: AbbreviationLibrary) -> AbbreviationLibrary:
        """The user's abbreviations plus anything the Quillins contribute.

        A Quillin's abbreviations used to stop at the edge of QUILL's editor,
        which is the wrong boundary: the point of Inkwell is that an
        abbreviation is an abbreviation wherever you are typing.

        Built once and reused, and rebuilt only when the Quillins are reloaded
        -- discovery walks a directory tree, which is not work to do on a
        keystroke. Contributed entries are never written to the user's file, so
        uninstalling a Quillin takes its abbreviations with it.
        """
        from quill.core.expansion.contributed import contributed_library, merge_libraries

        cached = getattr(self, "_contributed_library", None)
        if cached is None:
            cached = contributed_library(
                getattr(self, "_features", None), safe_mode=self._safe_mode
            )
            self._contributed_library = cached
        joined = getattr(self, "_with_subscriptions", None)  # subscribed libraries (IW-LIB-6)
        return merge_libraries(joined(user) if joined else user, cached)

    def refresh_contributed_abbreviations(self) -> None:
        """Forget the cached Quillin abbreviations, so the next match rebuilds.

        Called when Quillins are installed, removed, enabled or disabled.
        """
        self._contributed_library = None

    def _clipboard_text(self) -> str:
        """The clipboard as plain text, for ``${clipboard}`` only.

        A snapshot taken at expansion time. Inkwell keeps no clipboard history
        of any kind.
        """
        try:
            import win32clipboard

            win32clipboard.OpenClipboard()
            try:
                if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_UNICODETEXT):
                    return str(win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT))
            finally:
                win32clipboard.CloseClipboard()
        except Exception:  # noqa: BLE001
            pass
        return ""

    def _on_global_undo(self, plan: object) -> bool:
        """Put an abbreviation back, after Backspace right after it expanded.

        Runs on the hook's worker thread, like the expansion it reverses. The
        hook swallowed that Backspace, so the whole expansion is erased here.
        Said in one word: the restored abbreviation is on screen, and the
        screen reader reads it when asked. False when it was not undone: the
        hook then gives the user's Backspace back, so the key is not lost.
        """
        from quill.core.expansion.destination import refusal_sentence
        from quill.core.external_text import OperationStatus

        backspaces = int(getattr(plan, "backspaces", 0))
        text = str(getattr(plan, "text", ""))
        if backspaces <= 0 or not text:
            return False
        # The Backspace the user pressed never reached the application (the
        # hook swallowed it), so all of the expansion is erased here -- and
        # only in the window it expanded in, checked again now (FUX-07), never
        # wherever is in front.
        result = self._text_runtime().replace_typed_text(
            text,
            backspace_count=backspaces,
            expected_window=int(getattr(plan, "window_handle", 0) or 0),
        )
        if result.status is OperationStatus.APPLIED:
            from quill.core.sound_events import SoundEvent

            word = getattr(self, "_last_correction", "")
            if word and hasattr(self._hook, "decline_correction"):
                self._hook.decline_correction(word)  # never corrected again (IW-SPELL-2)
            wx.CallAfter(self._say_outcome, "Undone.", SoundEvent.ABBREVIATION_DELETED.value)
            return True
        wx.CallAfter(self._say_failure, refusal_sentence(result, action="undone"))
        return False

    def _on_unreachable_window(self) -> None:
        """Explain, once per window, why nothing expands in an elevated app."""
        wx.CallAfter(
            self._announce,
            "This application runs as administrator, so Quill Inkwell cannot see "
            "typing in it. Start Inkwell as administrator to expand there.",
        )

    def expand_now(self) -> None:
        """Expand the word just typed in whatever application has focus.

        The system-wide counterpart of QUILL's Expand Abbreviation command: it
        works mid-word, at the end of a line, and for entries set never to
        expand on their own.
        """
        hook = self._hook
        if hook is None:
            self._announce("System-wide expansion is not running.")
            return
        if not hook.expand_now():
            self._announce("No abbreviation to expand there.")

    def _on_global_match(self, match: GlobalMatch) -> None:
        """Perform one expansion. Runs on the hook's worker thread."""
        if match.problem:
            # A nested entry that could not come in ("sig includes itself"):
            # the rest still expands, and the reason is said.
            wx.CallAfter(self._announce, match.problem)
        if getattr(match, "choices", ()):
            # One trigger, several entries: ask which first (IW-TPL-17).
            wx.CallAfter(self._choose_and_expand, match)
            return
        if _has_fields(match):
            # A form has to be filled on the UI thread, and it takes focus away
            # from wherever the user is typing -- so ask first, then give focus
            # back and type. Nothing has been erased yet, so cancelling leaves
            # their text exactly as they left it.
            wx.CallAfter(self._play_waiting)
            wx.CallAfter(self._expand_with_fields, match)
            return
        self._inject(match)

    def _expand_with_fields(self, match: GlobalMatch, start: Any = None) -> None:
        """Ask for the fields, restore focus, then expand. UI thread.

        *start* is the field already found by a chooser that asked first.
        """
        from quill.core.abbreviations import resolve_expansion
        from quill.core.expansion.destination import MOVED_REASON, UNREADABLE_REASON
        from quill.core.expansion.matcher import typed_case_keeping_length
        from quill.core.snippets import render_snippet
        from quill.ui.fill_in_dialog import prompt_for_fields

        # The field the abbreviation was typed in, before the form takes the
        # focus (FUX-07). Already somewhere else: nothing was erased, so the
        # abbreviation simply stays as typed.
        start = start or self._destination_now()
        if start is None:
            self._say_failure(f"Not expanded, because {UNREADABLE_REASON}.")
            return
        if match.target_window and start.window_handle != match.target_window:
            self._say_failure(f"Not expanded, because {MOVED_REASON}.")
            return
        title = (
            match.abbreviation.abbreviation
            if match.abbreviation is not None
            else (match.snippet.name if match.snippet is not None else "Fill In")
        )
        filled = prompt_for_fields(
            self.frame,
            _fields_template(match),
            self._show_modal_dialog,
            title=title,
        )
        if filled is None:
            return
        if match.abbreviation is not None:
            # Fields first, then ${clipboard}: the clipboard's text is never read
            # for fields. The typed case carries over as it does without fields.
            clip = self._clipboard_text() if "${clipboard}" in filled else ""
            text, cursor_offset, has_cursor = resolve_expansion(filled, clip)
            if not match.abbreviation.case_sensitive and match.typed:
                text = typed_case_keeping_length(match.typed, text)
        else:
            rendered = render_snippet(filled, dict(match.context_values))
            text = rendered.text
            cursor_offset = rendered.cursor
            has_cursor = "${cursor}" in filled
        resolved = replace(match, text=text, cursor_offset=cursor_offset, has_cursor=has_cursor)
        # Give the focus back, then type only if it is that same field; if not,
        # the filled-in text is kept and offered (inkwell_destination.py).
        held = HeldText(
            resolved.text,
            start,
            caret_from_end=_caret_from_end(resolved),
            backspace_count=resolved.backspace_count,
            trailing_text=_tail(resolved),
            delivery=self._injection_mode_now(resolved),
        )
        hook = self._hook
        if hook is not None and hasattr(hook, "expect_expansion"):
            # The form took keystrokes of its own; this expansion is new, so a
            # Backspace straight after it may take it back.
            hook.expect_expansion()
        self._insert_held(held, lambda: self._expanded(resolved))

    def _queue_copy_replacement(self, match: GlobalMatch) -> None:
        """One pending or open fallback per Inkwell, even on repeated triggers."""
        if self._copy_replacement_queued:
            return
        target = self._destination_now()
        if target is None or not match.target_window or target.window_handle != match.target_window:
            return

        def offer() -> None:
            try:
                self._offer_copy_replacement(HeldText(match.text, target))
            finally:
                self._copy_replacement_queued = False

        self._copy_replacement_queued = True
        wx.CallAfter(offer)

    def _inject(self, match: GlobalMatch) -> None:
        """Erase the abbreviation and type the expansion in the focused window."""
        from quill.core.expansion.destination import refusal_sentence
        from quill.core.external_text import ExternalTextReason, OperationStatus

        # Windows queuing Ctrl+V does not confirm the receiving app read the
        # clipboard. Copy is explicit; no backspaces or borrowed paste here.
        if self._injection_mode_now(match) == "paste":
            if getattr(match, "kind", "") != "correction":  # a typo fix is never offered as a copy
                self._queue_copy_replacement(match)
            return
        extra: dict[str, str] = {}
        html = self._match_html(match)
        if html:
            # Pasted as HTML where the target takes formatting; elsewhere the
            # transaction types the plain text exactly as it would have.
            extra["html"] = html
        with self._clipboard_borrowed(bool(html)):
            result = self._text_runtime().replace_typed_text(
                match.text,
                backspace_count=match.backspace_count,
                expected_window=match.target_window,
                trailing_text=_tail(match),
                caret_from_end=_caret_from_end(match),
                **extra,
            )
        pasted = result.reason is ExternalTextReason.PASTE_UNCONFIRMED
        if pasted or result.reason is ExternalTextReason.TYPED_UNCONFIRMED:
            # Typed or pasted (formatted too, IW-TPL-21), and the read-back did
            # not find it: keep it to copy (IW-SR-1).
            from quill.core.expansion.arrival_check import unconfirmed_sentence

            self._keep_unconfirmed(match.text + _tail(match))
            key = str(getattr(self, "_show_hide_key", "") or "")
            wx.CallAfter(self._announce, unconfirmed_sentence(key, pasted=pasted))
            return
        if result.status is not OperationStatus.APPLIED:
            # Nothing was erased: the abbreviation stays as typed.
            wx.CallAfter(self._say_failure, refusal_sentence(result, action="expanded"))
            return
        self._expanded(match)

    def _clipboard_borrowed(self, borrowed: bool) -> Any:
        """Around an expansion that goes through the clipboard (formatted text):
        Clipman paused when chosen (IW-CLIP-5), as for a pasted clip."""
        paused = getattr(self, "_clipman_paused", None)
        return paused() if borrowed and callable(paused) else contextlib.nullcontext()

    def _expanded(self, match: GlobalMatch) -> None:
        """After an expansion landed: arm the undo, then count, speak and sound."""
        self._last_correction = match.typed if getattr(match, "kind", "") == "correction" else ""
        # Arm the undo: a Backspace now puts the abbreviation back.
        hook = self._hook
        if hook is not None and _undo_allowed(match):
            # What is on screen now is the expansion, the trigger character, and
            # possibly a trailing space -- undo has to account for all of it and
            # put the user's own trigger character back with the abbreviation.
            hook.note_expansion(
                abbreviation=self._match_label(match) + match.trigger_char,
                expanded_text=match.text + match.trigger_char,
                trailing_space=match.trailing_space,
            )
        wx.CallAfter(self._after_expansion, match)

    @staticmethod
    def _match_label(match: GlobalMatch) -> str:
        if getattr(match, "kind", "") == "correction":
            return match.typed
        if match.abbreviation is not None:
            return match.abbreviation.abbreviation
        if match.snippet is not None:
            return match.snippet.trigger
        return ""

    def _after_expansion(self, match: GlobalMatch) -> None:
        """UI-thread follow-up: usage counters, speech, and sound."""
        if getattr(match, "kind", "") == "correction":
            from quill.core.sound_events import SoundEvent

            self._say_outcome("Corrected", SoundEvent.WORD_CORRECTED.value)
            return
        count = getattr(self, "_count_expansion", None)  # the destination mixin's (IW-SR-8)
        if callable(count):
            count(self._match_label(match), match.text)  # counts only, never the words
        entry = match.abbreviation
        if entry is not None:
            if getattr(self, "_usage_library", None) is not self._library:
                self._restore_usage()
                self._usage_library = self._library
            record_use(self._library, entry.id)
            used = next((item for item in self._library.abbreviations if item.id == entry.id), None)
            if used is not None:
                pending = getattr(self, "_usage_counts", {})
                pending[used.id] = (used.usage_count, used.last_used)
                self._usage_counts = pending
                self._uses_pending = getattr(self, "_uses_pending", 0) + 1
                if self._uses_pending >= USAGE_SAVE_EVERY:
                    self._flush_usage()
            # "inherit" follows Play a sound when text expands, its own switch:
            # it used to follow the spoken announcement, so nobody could keep
            # one without the other.
            if entry.sound == "on" or (
                entry.sound == "inherit" and getattr(self._settings, "play_expansion_sound", True)
            ):
                self._play_expansion_sound()
            if entry.speak_mode == "name":
                self._announce(entry.abbreviation)
            elif entry.speak_mode == "expansion":
                self._announce(match.text)
            elif self._settings.announce_expansions:
                preview = match.text[:40] + ("..." if len(match.text) > 40 else "")
                self._announce(f"Expanded to: {preview}")
        elif self._settings.announce_expansions and match.snippet is not None:
            self._announce(f"Expanded snippet: {match.snippet.name}")

    def _play_expansion_sound(self) -> None:
        """The shared sound-pack event, with the same winsound fallback the
        editor uses when no pack is configured."""
        try:
            from quill.core.sound_events import SoundEvent
            from quill.ui.sound_manager import is_active, post_sound

            if is_active():
                post_sound(SoundEvent.ABBREVIATION_EXPANDED)
                return
            import winsound

            winsound.MessageBeep(winsound.MB_OK)
        except Exception:  # noqa: BLE001 - a missing sound must never break expansion
            pass
