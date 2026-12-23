"""Spelling in QUILL Scan: the family's spell checker on the page text (wv.md).

OCR text is exactly where misspellings come from, and Scan had none of the
checker QUILL and QUILL Lite share. Nothing about checking a word is written
here. The wordlist, the suggestions and the guided review are QUILL's
(:mod:`quill.core.spellcheck`, :mod:`quill.core.spelling`,
:func:`quill.ui.spell_review.review_text`); next, previous, the list and the
as-you-type throttle are the ones QUILL Lite uses
(:mod:`quill.core.spelling.navigation`); the context menu's rows are
:func:`quill.core.spelling.context_menu.action_rows`; the language chooser is
:func:`quill.ui.spell_language.open_spell_language_chooser`. The **personal
dictionary is QUILL's own** (``personal_dir=None`` is QUILL's data folder, and
a portable Scan's ``data`` folder), so a word taught in QUILL is known here and
one taught here is known there.

The keys are the family's (rules 1 and 2): F7 Spelling, Ctrl+F7 and Alt+F7 next
misspelling, Ctrl+Shift+F7 previous, Alt+Shift+F7 spelling for this word,
Alt+Shift+L the list, Ctrl+Alt+F7 check as you type and Ctrl+Alt+F9 add a word.
Scan's own proofreading moved off F7 to make room (``scan_proofread``).

What this module owns is the one thing the editors do not have to: Scan's page
text is a **plain** edit control, which counts a line break as two positions,
so every index is converted through :mod:`quill.ui.text_positions`, and every
correction is written as **one undo step** (``replace_as_one_undo``) that the
text box's own Undo takes back. The text change reaches the page through the
box's EVT_TEXT, as typing does. The picture is never touched.

Announcements are outcomes only (GATE-13), through Scan's announcement service.
"""

import time

import wx

from quill.core.spelling.context_menu import IgnoreList, action_rows, actions_title
from quill.ui.text_positions import control_position, text_index

#: How long typing must stop before the as-you-type check looks at the word.
LIVE_DELAY_MS = 700
#: The most suggestions offered for one word.
MAX_SUGGESTIONS = 12
#: The most suggestions on the context menu itself.
MENU_SUGGESTIONS = 5


class ScanSpelling:
    spell_ignores = None
    _spell_timer = None
    _spell_dictionary_cache = None
    _spell_dictionary_revision = (0, 0)
    _last_live_word = None
    _last_live_alert_at = 0.0

    def spelling_rows(self):
        """Edit > Spelling, as ``ScanMenus`` rows; also binds Alt+F7 and the live check."""
        from quill.apps.scan_menu_table import Toggle

        self.bind_spelling_keys()
        return [
            ("spelling", "&Spelling...\tF7", self.spelling_review),
            ("next_misspelling", "&Next misspelling\tCtrl+F7", lambda: self.step_misspelling(True)),
            (
                "previous_misspelling",
                "&Previous misspelling\tCtrl+Shift+F7",
                lambda: self.step_misspelling(False),
            ),
            ("spelling_word", "Spelling for this &word...\tAlt+Shift+F7", self.spelling_for_word),
            ("misspelling_list", "Misspelling &list...\tAlt+Shift+L", self.misspelling_list),
            ("add_word", "&Add word to dictionary\tCtrl+Alt+F9", self.add_word_to_dictionary),
            None,
            Toggle("spell_toggle", "Check spelling as I &type\tCtrl+Alt+F7", "spell_as_you_type"),
            (
                "spelling_language",
                "Spelling and document lan&guage...",
                self.choose_spelling_language,
            ),
        ]

    def bind_spelling_keys(self):
        if getattr(self, "_spelling_keys_bound", False):
            return
        self._spelling_keys_bound = True
        # Alt+F7 is Next misspelling in both editors too (an alias, keymap.py);
        # a menu row shows one key, so the second arrives here.
        self.Bind(wx.EVT_CHAR_HOOK, self._spelling_key)
        editor = getattr(self, "editor", None)
        if editor is not None:
            editor.Bind(wx.EVT_TEXT, self._spelling_typed)

    def _spelling_key(self, event):
        if (
            event.GetKeyCode() == wx.WXK_F7
            and event.AltDown()
            and not (event.ControlDown() or event.ShiftDown())
        ):
            self.run_or_explain("next_misspelling", lambda: self.step_misspelling(True))
            return
        event.Skip()

    # -- the shared pieces, for Scan's page text --------------------------- #

    def spell_dictionary(self):
        """The taught words, QUILL's own list, re-read when it changes on disk."""
        from quill.core.spellcheck import load_scope_dictionary, personal_dictionary_revision

        revision = personal_dictionary_revision(None)
        if self._spell_dictionary_cache is None or self._spell_dictionary_revision != revision:
            try:
                self._spell_dictionary_cache = load_scope_dictionary("personal", None, None, None)
            except Exception:  # noqa: BLE001 - an unreadable list is an empty one
                self._spell_dictionary_cache = set()
            self._spell_dictionary_revision = revision
        return self._spell_dictionary_cache

    def ignores(self):
        if self.spell_ignores is None:
            self.spell_ignores = IgnoreList()
        return self.spell_ignores

    def spelling_language(self):
        """The chosen spelling language, or the page's reading language."""
        from quill.core.spell_languages import spell_language_for

        chosen = getattr(self.options, "spelling_language", "")
        if chosen:
            return chosen
        reading = getattr(self.current, "reading", None)
        language = getattr(reading, "language", "") or getattr(self.ocr, "language", "")
        return spell_language_for(language or "")

    def spelling_text(self):
        """The page text and the caret as an index into it, with the language set."""
        from quill.core import spellcheck

        spellcheck.set_active_language(self.spelling_language())
        text = self.editor.GetValue()
        return text, text_index(self.editor, text, self.editor.GetInsertionPoint())

    def select_text(self, text, start, end):
        first = control_position(self.editor, text, start)
        self.editor.SetSelection(first, control_position(self.editor, text, end))
        self.editor.ShowPosition(first)
        self.editor.SetFocus()

    def replace_text(self, text, start, end, replacement):
        """One correction, as one undo step the text box's Undo takes back."""
        from quill.ui.atomic_edit import replace_as_one_undo

        replace_as_one_undo(
            self.editor,
            control_position(self.editor, text, start),
            control_position(self.editor, text, end),
            replacement,
        )
        # wxMSW sends EVT_TEXT for the deletion half of the write, while the
        # selection is gone and the replacement not yet in, and not always for
        # the finished value; so the box's own handler gets one more, now,
        # with the text as it ends up.
        changed = wx.CommandEvent(wx.wxEVT_TEXT, self.editor.GetId())
        changed.SetEventObject(self.editor)
        self.editor.GetEventHandler().ProcessEvent(changed)

    def have_text(self):
        if self.current is None or not self.editor.GetValue().strip():
            self.say("This page has no text yet. Read it again, or type in the text box.")
            return False
        return True

    # -- the commands ------------------------------------------------------ #

    def spelling_review(self):
        """F7: the guided review over this page's text."""
        from quill.core.selection import changed_span
        from quill.ui.dialog_contract import show_modal_dialog
        from quill.ui.spell_review import review_text

        if not self.have_text():
            return
        text, caret = self.spelling_text()
        buffer = [text]

        def apply(start, old_end, replacement):
            buffer[0] = buffer[0][:start] + replacement + buffer[0][old_end:]

        review_text(
            wx,
            self,
            text,
            apply,
            start_at=caret,
            dictionary=self.spell_dictionary(),
            announce_fn=self._announce,
            settings=self.options,
            show_modal=show_modal_dialog,
            scope_label="page",
            ignores=self.ignores(),
        )
        self._spell_dictionary_cache = None  # the review can teach words
        if buffer[0] != text:
            start, end, replacement = changed_span(text, buffer[0])
            self.replace_text(text, start, end, replacement)
            self.editor.SetInsertionPoint(control_position(self.editor, buffer[0], start))
        self.editor.SetFocus()

    def step_misspelling(self, forward):
        """Ctrl+F7 / Alt+F7 and Ctrl+Shift+F7: the next or previous misspelling."""
        from quill.core.spelling.navigation import step_misspelling

        if not self.have_text():
            return
        text, caret = self.spelling_text()
        if forward:
            # From the end of a selection, so pressing again moves on past the
            # word the last press selected.
            caret = text_index(self.editor, text, self.editor.GetSelection()[1])
        item, message = step_misspelling(
            text, caret, self.spell_dictionary(), self.ignores(), forward=forward
        )
        if item is not None:
            self.select_text(text, item.start, item.end)
        self.say(message)

    def misspelling_list(self):
        """Alt+Shift+L: every misspelling on the page, to choose one and go there."""
        from quill.apps.lite_dialogs import choose_from_rows
        from quill.core.spelling.navigation import listed_misspellings, misspelling_rows

        if not self.have_text():
            return
        text, _caret = self.spelling_text()
        items = listed_misspellings(text, self.spell_dictionary(), self.ignores())
        if not items:
            self.say("No misspellings found on this page.")
            return
        chosen = choose_from_rows(
            self,
            title="Misspellings",
            label="&Misspelled words on this page:",
            help_text=(
                "Every word the dictionary does not know on this page, in reading order, "
                "with the line it is on. Choose one and press Enter to go to it."
            ),
            rows=misspelling_rows(text, items),
        )
        if chosen is None:
            self.editor.SetFocus()
            return
        item = items[int(chosen)]
        self.select_text(text, item.start, item.end)
        wx.CallLater(150, self.say, f"Misspelling: {item.word}")

    def word_at_caret(self):
        """``(text, misspelling)`` for the word at the caret, or say there is none."""
        from quill.core.spelling.context_menu import spelling_context

        if not self.have_text():
            return None
        text, caret = self.spelling_text()
        # A page has no file name: OCR text is prose, never code (filename=None).
        context = spelling_context(
            text, caret, self.spell_dictionary(), self.ignores(), filename=None
        )
        if context is None:
            self.say("No misspelling at the cursor.")
            return None
        return text, context

    def spelling_for_word(self):
        """Alt+Shift+F7: suggestions for the misspelled word at the caret."""
        from quill.apps.lite_dialogs import choose_from_rows
        from quill.core.spellcheck import suggest_words

        found = self.word_at_caret()
        if found is None:
            return
        text, context = found
        suggestions = suggest_words(context.word, self.spell_dictionary(), limit=MAX_SUGGESTIONS)
        if not suggestions:
            self.say("No suggestions for " + context.word)
            return
        chosen = choose_from_rows(
            self,
            title="Spelling suggestions",
            label="&Suggestions for " + context.word.replace("&", "&&") + ":",
            help_text=(
                "Choose a spelling and press Enter to replace the word in the page text. "
                "Escape leaves the word as it is."
            ),
            rows=[(word, word) for word in suggestions],
        )
        if isinstance(chosen, str):
            self.correct_word(text, context, chosen)
        else:
            self.editor.SetFocus()

    def correct_word(self, text, context, replacement):
        self.replace_text(text, context.start, context.end, replacement)
        after = text[: context.start] + replacement + text[context.end :]
        self.editor.SetInsertionPoint(
            control_position(self.editor, after, context.start + len(replacement))
        )
        self.editor.SetFocus()
        wx.CallLater(150, self.say, f"Replaced with {replacement}. Ctrl+Z undoes it.")

    def add_word_to_dictionary(self, word=None):
        """Ctrl+Alt+F9: teach the word at the caret, in QUILL's own dictionary."""
        from quill.core.spellcheck import add_word_to_scope

        if word is None:
            found = self.word_at_caret()
            if found is None:
                return
            word = found[1].word
        try:
            written = add_word_to_scope(word, "personal", None, None, None)
        except Exception:  # noqa: BLE001 - a read-only profile is an answer to say
            written = False
        if not written:
            self.say(f"Could not save {word} to the dictionary.")
            return
        self._spell_dictionary_cache = None
        self._last_live_word = None
        self.say(f"Added {word} to your dictionary. QUILL knows it too.")

    def choose_spelling_language(self):
        """The family's language chooser; the choice is kept in Scan's options."""
        from dataclasses import replace

        from quill.core import spellcheck
        from quill.ui.dialog_contract import show_message_box, show_modal_dialog
        from quill.ui.spell_language import open_spell_language_chooser

        window = self

        class Choice:
            @property
            def spellcheck_language(self):
                return window.spelling_language()

            @spellcheck_language.setter
            def spellcheck_language(self, lang):
                window.options = replace(window.options, spelling_language=lang)

        class Host:
            frame = window
            settings = Choice()

            def _show_modal_dialog(self, dialog, title):
                return show_modal_dialog(dialog, title)

            def _show_message_box(self, message, caption, style):
                return show_message_box(message, caption, style, window)

            def _announce(self, message):
                window.say(message)

            def _set_status(self, _message):
                pass  # say() already makes it Scan's status line

        def save():
            if self.options_path is not None:
                try:
                    self.options.save(self.options_path)
                except OSError:
                    self.say("Could not save the spelling language. It applies until Scan closes.")

        spellcheck.set_active_language(self.spelling_language())
        open_spell_language_chooser(wx, Host(), save=save)
        self._spell_dictionary_cache = None

    # -- the context menu and the as-you-type check ------------------------ #

    def spelling_context_rows(self):
        """Rows for the text box's context menu: corrections first, then the actions.

        ``(label, enabled, action)``, the shape ``ScanContext.popup`` builds; a
        list as the action is a submenu. Nothing at all for a correct word.
        """
        from quill.core.spelling.context_menu import spelling_context

        if self.current is None or not self.editor.GetValue().strip():
            return []
        try:
            text, caret = self.spelling_text()
            context = spelling_context(
                text,
                caret,
                self.spell_dictionary(),
                self.ignores(),
                limit=MENU_SUGGESTIONS,
                filename=None,
            )
        except Exception:  # noqa: BLE001 - a spell check must never eat the menu
            return []
        if context is None:
            return []
        word = context.word.replace("&", "&&")
        rows = [
            (s.replace("&", "&&"), True, lambda s=s: self.correct_word(text, context, s))
            for s in context.suggestions
        ]
        verbs = {
            "ignore_once": lambda: self.ignore_from_menu(context, once=True),
            "ignore_word": lambda: self.ignore_from_menu(context, once=False),
            "add_personal": lambda: self.add_word_to_dictionary(context.word),
            "more": self.spelling_for_word,
            "review": self.spelling_review,
            "next": lambda: self.step_misspelling(True),
            "previous": lambda: self.step_misspelling(False),
        }
        # A Scan page has no file beside it to keep a "this document only"
        # list in, so that row is left out; the rest are the editors' rows.
        rows_here = [row for row in action_rows(word, document_scope=False) if row is not None]
        actions = [(label, verbs[verb]) for verb, label in rows_here]
        rows.append((actions_title(word), True, actions))
        return rows

    def ignore_from_menu(self, context, *, once):
        if once:
            self.ignores().ignore_once(context.item)
            message = f"{context.word} ignored here."
        else:
            self.ignores().ignore_word(context.word)
            message = f"{context.word} ignored on every page until Scan closes."
        # After the menu closes and the reader has said where focus landed.
        wx.CallLater(150, self.say, message)

    def _spelling_typed(self, event):
        event.Skip()
        if not getattr(self.options, "spell_as_you_type", False):
            return
        if self._spell_timer is None:
            self._spell_timer = wx.CallLater(LIVE_DELAY_MS, self.live_spell_check)
        else:
            self._spell_timer.Start(LIVE_DELAY_MS)

    def live_spell_check(self):
        """The word just finished, if it is misspelled: a tone, or the words."""
        from quill.core.sound_events import SoundEvent
        from quill.core.spellcheck import misspelling_behind
        from quill.core.spellcheck_live import live_alert_suppressed
        from quill.core.spelling.navigation import alert_channels, live_alert_due
        from quill.core.spelling.voicing import LiveAlertPolicy

        if not getattr(self.options, "spell_as_you_type", False) or self.current is None:
            return
        try:
            text, caret = self.spelling_text()
            item = misspelling_behind(text, caret, self.spell_dictionary(), filename=None)
            if (
                item is None
                or self.ignores().skips(text, item)
                or live_alert_suppressed(text, item.start, item.end)
            ):
                self._last_live_word = None
                return
            policy = LiveAlertPolicy.from_settings(self.options)
            key, now = (item.word.lower(), item.start), time.monotonic()
            if not live_alert_due(
                self._last_live_word, self._last_live_alert_at, key, now, policy.repeat_ms
            ):
                return
            self._last_live_word, self._last_live_alert_at = key, now
            play, speak = alert_channels(policy, has_alert_sound(SoundEvent.SPELLING_ALERT))
            if play:
                from quill.ui.companion_cues import post_cue

                post_cue(SoundEvent.SPELLING_ALERT)
            if speak:
                self._announce(f'Possible misspelling: "{item.word}"')
        except Exception:  # noqa: BLE001 - a spell check must never break typing
            return


def has_alert_sound(event):
    try:
        from quill.ui.sound_manager import has_sound_for

        return bool(has_sound_for(event))
    except Exception:  # noqa: BLE001 - no sound stack is an answer, not an error
        return False
