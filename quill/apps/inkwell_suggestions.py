"""Quill Inkwell's suggestions from your typing (section 19, IW-SUG-1 to IW-SUG-7).

The commands, the menu and tray rows, and the wiring between the keyboard hook
and the learner. The rules live in :mod:`quill.core.expansion.suggestions`.

* **Opt-in only** (IW-SUG-1). Turning suggestions on asks first, after a plain
  explanation, and the question's default is No, so Enter answers No. Turning
  them off -- here, in the tray or in Preferences -- deletes everything learned
  at once. A switch found on with nothing ever kept on this computer (a
  restored backup, a copied settings file) is turned off rather than trusted.
* **Never in the hook** (IW-SUG-7). The hook hands a finished word to
  :meth:`InkwellSuggestionsMixin._offer_typed` on its worker; that only queues
  it for the learner's own thread.
* **Quiet** (IW-SUG-5). A new suggestion plays one sound and joins the list; it
  never takes focus. Every hour, while suggestions are waiting and their number
  has changed, Inkwell says how many there are.
* **Control** (IW-SUG-6). Pause Learning for an Hour, Show What Inkwell Has
  Learned, and Forget Everything Learned, in the Abbreviations menu's
  Suggestions from Your Typing submenu and in the tray.

The host supplies ``frame``, ``_settings``, ``_data_dir``, ``_safe_mode``,
``_announce``, ``_show_message_box``, ``_show_modal_dialog``,
``_preference_saver``, ``_keep_menu_ids``, ``_viewer_places`` and
``_inkwell_add_suggestions``.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any

import wx

from quill.core.expansion.suggestions import (
    STORE_FILENAME,
    SUGGEST_AFTER,
    WITHIN_DAYS,
    Candidate,
    LearnRules,
    SuggestionLearner,
    SuggestionStore,
    TypedWord,
    propose_abbreviation,
)
from quill.core.sound_events import SoundEvent

__all__ = [
    "EXPLANATION",
    "LEARNED_TITLE",
    "SUMMARY_MINUTES",
    "InkwellSuggestionsMixin",
    "learned_report",
]

logger = logging.getLogger(__name__)

LEARNED_TITLE = "What Inkwell Has Learned"
_ASK_TITLE = "Suggestions from Your Typing"
_FORGET_TITLE = "Forget Everything Learned"
#: How often waiting suggestions are summed up, at most.
SUMMARY_MINUTES = 60
_ENTROPY = b"quill-inkwell-suggestions"

#: What turning suggestions on says before it asks. No is the default.
EXPLANATION = (
    "Quill Inkwell can notice phrases you type often, such as a sign-off you type "
    "every day, and suggest making each one an abbreviation.\n\n"
    f"It counts phrases of 3 to 12 words. Until a phrase has been typed {SUGGEST_AFTER} "
    f"times in {WITHIN_DAYS} days it is kept only as a scrambled number, never as "
    f"words, and anything not typed again within {WITHIN_DAYS} days is forgotten. "
    "It never sees password boxes, password managers, sign-in windows, the programs "
    "you excluded, QUILL's own editor or dictation.\n\n"
    "Everything is kept in one file encrypted for your Windows account. Nothing is "
    "sent anywhere, no AI is used, and it is never put in a family backup. Turning "
    "this off deletes everything it learned.\n\n"
    "Turn on suggestions from your typing?"
)


class _DpapiProtector:
    """Encrypt the learned phrases for this Windows account (DPAPI, no prompt)."""

    def protect(self, text: str) -> str:
        from quill.platform.windows.dpapi import protect_secret

        return protect_secret(text, entropy=_ENTROPY)

    def unprotect(self, token: str) -> str:
        from quill.platform.windows.dpapi import unprotect_secret

        return unprotect_secret(token, entropy=_ENTROPY)


def _protector() -> Any:
    """DPAPI on Windows; None elsewhere, which keeps everything in memory only."""
    import sys

    return _DpapiProtector() if sys.platform == "win32" else None


def _clock_time(when: float) -> str:
    return time.strftime("%I:%M %p", time.localtime(when)).lstrip("0")


def learned_report(store: SuggestionStore, rules: LearnRules, *, path: Path) -> str:
    """Show What Inkwell Has Learned: the honest list, as plain text."""
    lines = ["What Quill Inkwell has learned from your typing", ""]
    if not rules.enabled:
        lines.append("Suggestions from your typing are off.")
    elif rules.mode == "only":
        names = ", ".join(sorted(rules.programs)) or "no programs yet"
        lines.append(f"Learning only in: {names}.")
    elif rules.programs:
        lines.append(f"Learning everywhere except: {', '.join(sorted(rules.programs))}.")
    else:
        lines.append("Learning in every program Inkwell may type into.")
    if store.paused():
        lines.append(f"Learning is paused until {_clock_time(store.paused_until)}.")
    pending = store.pending()
    lines += [
        "",
        f"Phrases kept in words, because you typed each at least {SUGGEST_AFTER} times "
        f"in {WITHIN_DAYS} days: {len(pending)}.",
    ]
    for candidate in pending:
        day = time.strftime("%Y-%m-%d", time.localtime(candidate.last_seen * 60))
        where = f" in {candidate.program}" if candidate.program else ""
        lines.append(f"{candidate.text}: typed {candidate.count} times, last{where} on {day}.")
    lines += [
        "",
        f"Phrases counted only as scrambled numbers, with no words kept: "
        f"{store.scrambled_count()}.",
        f"Phrases you said never to suggest again, kept only as scrambled numbers: "
        f"{store.refused_count()}.",
        "",
        (
            f"All of this is in one file encrypted for your Windows account: {path}. "
            "Nothing is sent anywhere."
            if store.persistent
            else "All of this is in memory only, because Windows could not encrypt a "
            "file for it. Nothing is sent anywhere."
        ),
    ]
    return "\n".join(lines)


class InkwellSuggestionsMixin:
    """Suggestions from your typing, for :class:`quill.apps.inkwell.QuillInkwellFrame`."""

    frame: Any
    _settings: Any
    _data_dir: Path
    _safe_mode: bool
    _preference_saver: Any
    _learner: SuggestionLearner | None = None
    _summary_timer: Any = None
    _summarised = 0
    _suggest_ids: dict[str, Any] | None = None

    def _announce(self, message: str, *, force: bool = False, sound: str = "") -> None:
        raise NotImplementedError

    # -- start and stop ----------------------------------------------------- #

    def _suggestions_path(self) -> Path:
        return self._data_dir / STORE_FILENAME

    def _start_suggestions(self) -> None:
        """At launch: learning only if it was turned on here, and the file says so."""
        settings = self._settings
        if not settings.typing_suggestions:
            self._suggestions_path().unlink(missing_ok=True)  # off means nothing on disk
            return
        if self._safe_mode:
            return
        if not self._suggestions_path().exists():
            # On, but nothing was ever kept on this computer: a restored backup or
            # a copied settings file. Only a Yes here turns it on (IW-SUG-1).
            settings.typing_suggestions = False
            self._preference_saver.queue(settings)
            return
        self._begin_learning()

    def _begin_learning(self) -> None:
        store = SuggestionStore(self._suggestions_path(), _protector())
        if store.load_problem:
            wx.CallAfter(self._announce, store.load_problem)
        self._learner = SuggestionLearner(
            store, lambda: LearnRules.from_settings(self._settings), self._on_new_suggestions
        )
        self._learner.start()
        store.save()  # the file now exists, so the switch survives a restart
        timer = wx.Timer(self.frame)
        self.frame.Bind(wx.EVT_TIMER, lambda _e: self._sum_up_suggestions(), timer)
        timer.Start(SUMMARY_MINUTES * 60 * 1000)
        self._summary_timer = timer

    def _stop_suggestions(self) -> None:
        learner, self._learner = self._learner, None
        if learner is not None:
            learner.stop()
        timer, self._summary_timer = self._summary_timer, None
        if timer is not None:
            timer.Stop()

    # -- from the hook (its worker thread) ---------------------------------- #

    def _offer_typed(self, word: TypedWord) -> None:
        """A finished word from the hook's worker: queued, never learned here."""
        learner = self._learner
        if learner is not None:
            learner.offer(word)

    def _on_new_suggestions(self, new: list[Candidate]) -> None:
        """The learner's thread: a new suggestion. Told on the UI thread."""
        wx.CallAfter(self._suggestions_arrived, len(new))

    def _suggestions_arrived(self, count: int) -> None:
        """One sound, and nothing else: it never takes focus (IW-SUG-5)."""
        if count <= 0 or str(getattr(self._settings, "action_feedback", "both")) == "silent":
            return
        from quill.ui.inkwell_outcomes import play_cue

        play_cue(SoundEvent.INKWELL_SUGGESTION.value)

    def _sum_up_suggestions(self) -> str:
        """The periodic summary: "Inkwell has 3 suggestions", when the number changed."""
        learner = self._learner
        count = len(learner.store.pending()) if learner is not None else 0
        if count == self._summarised:
            return ""
        self._summarised = count
        if not count:
            return ""
        noun = "suggestion" if count == 1 else "suggestions"
        message = (
            f"Inkwell has {count} {noun} from your typing. Abbreviations, Suggestions "
            "from Your Typing, shows them."
        )
        self._announce(message)
        return message

    # -- on and off (IW-SUG-1) ---------------------------------------------- #

    def toggle_typing_suggestions(self) -> bool:
        return self.set_typing_suggestions(not bool(self._settings.typing_suggestions))

    def set_typing_suggestions(self, on: bool) -> bool:
        """Turn suggestions on (after a Yes) or off (deleting what was learned)."""
        settings = self._settings
        if on == bool(settings.typing_suggestions):
            self._sync_suggestion_rows()
            return on
        if on:
            if self._safe_mode:
                self._announce("Safe Mode is on, so suggestions from your typing stay off.")
            elif self._ask_to_learn():
                settings.typing_suggestions = True
                self._preference_saver.queue(settings)
                self._begin_learning()
                self._announce(
                    "Suggestions from your typing are on. Inkwell plays a sound when it "
                    "has one for you."
                )
            else:
                self._announce("Suggestions from your typing stay off.")
        else:
            settings.typing_suggestions = False
            self._preference_saver.queue(settings)
            self._wipe_learned()
            self._announce(
                "Suggestions from your typing are off, and everything learned is deleted."
            )
        self._sync_suggestion_rows()
        return bool(settings.typing_suggestions)

    def _ask_to_learn(self) -> bool:
        style = wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION
        return self._show_message_box(EXPLANATION, _ASK_TITLE, style) == wx.YES  # type: ignore[attr-defined]

    def _wipe_learned(self) -> None:
        """Stop learning and delete everything, in memory and on disk."""
        learner = self._learner
        self._stop_suggestions()  # saves first, so the wipe below is the last word
        if learner is not None:
            learner.forget_all()
        self._suggestions_path().unlink(missing_ok=True)
        self._summarised = 0

    # -- control (IW-SUG-6) ------------------------------------------------- #

    def _learning_or_say(self) -> SuggestionLearner | None:
        if self._learner is None:
            self._announce(
                "Suggestions from your typing are off. Abbreviations, Suggestions from "
                "Your Typing, Learn from My Typing, turns them on."
            )
        return self._learner

    def toggle_learning_pause(self) -> bool:
        """Pause learning for an hour, or resume it. Whether it is paused now."""
        learner = self._learning_or_say()
        if learner is None:
            return False
        if learner.store.paused():
            learner.resume()
            self._announce("Learning from your typing again.")
        else:
            until = learner.pause_for()
            self._announce(f"Learning from your typing is paused until {_clock_time(until)}.")
        self._sync_suggestion_rows()
        return learner.store.paused()

    def forget_learned(self) -> bool:
        """Forget everything learned, after a question whose default is No."""
        learner = self._learning_or_say()
        if learner is None:
            return False
        style = wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING
        question = (
            "Forget every phrase Quill Inkwell has learned from your typing, and every "
            "answer you gave it? Suggestions from your typing stay on and start again "
            "from nothing."
        )
        if self._show_message_box(question, _FORGET_TITLE, style) != wx.YES:  # type: ignore[attr-defined]
            self._announce("Nothing was forgotten.")
            return False
        learner.forget_all()
        learner.store.save()  # an empty file: the switch stays on across a restart
        self._summarised = 0
        self._sync_suggestion_rows()
        self._announce("Everything Inkwell learned from your typing is forgotten.")
        return True

    def show_learned(self) -> Any:
        """The honest list of what is kept, in a window that stays open."""
        from quill.ui.inkwell_text_viewer import show_text

        learner = self._learner
        store = (
            learner.store
            if learner is not None
            else SuggestionStore(self._suggestions_path(), None)
        )
        text = learned_report(
            store, LearnRules.from_settings(self._settings), path=self._suggestions_path()
        )
        return show_text(self.frame, self._viewer_places(), "learned", LEARNED_TITLE, text)  # type: ignore[attr-defined]

    # -- the suggestions (IW-SUG-5) ----------------------------------------- #

    def open_typing_suggestions(self) -> int:
        """The suggestions list. How many were answered."""
        learner = self._learning_or_say()
        if learner is None:
            return 0
        pending = learner.store.pending()
        if not pending:
            self._announce(
                "No suggestions yet. Inkwell suggests a phrase once you have typed it "
                f"{SUGGEST_AFTER} times in {WITHIN_DAYS} days."
            )
            return 0
        from quill.apps.inkwell_suggest_dialog import TYPING_TITLE, TypingSuggestionsDialog

        answered: list[str] = []
        dialog = TypingSuggestionsDialog(
            self.frame,
            pending,
            propose=self._propose_short_form,
            make=lambda row, short: self._make_from_suggestion(row, short, answered),
            refuse=lambda row: self._refuse_suggestion(row, answered),
            not_here=lambda row: self._not_in_program(row, answered),
        )
        try:
            self._show_modal_dialog(dialog, TYPING_TITLE)  # type: ignore[attr-defined]
        finally:
            dialog.Destroy()
        self._summarised = len(learner.store.pending())
        return len(answered)

    def _taken_triggers(self) -> set[str]:
        library = getattr(self, "_library", None)
        return {a.abbreviation.lower() for a in getattr(library, "abbreviations", ())}

    def _propose_short_form(self, row: Candidate) -> str:
        return propose_abbreviation(row.text, self._taken_triggers())

    def _make_from_suggestion(self, row: Candidate, short: str, answered: list[str]) -> bool:
        short = short.strip()
        if not short or any(c.isspace() for c in short):
            self._announce("Type an abbreviation with no spaces first.")
            return False
        if short.lower() in self._taken_triggers():
            self._announce(f"{short} is already an abbreviation. Choose another.")
            return False
        if not self._inkwell_add_suggestions([(short, row.text)]):  # type: ignore[attr-defined]
            self._announce(f"{short} could not be added.")
            return False
        if self._learner is not None:
            self._learner.store.refuse(row.key)  # it is an abbreviation now
        answered.append(row.key)
        self._announce(f"Added {short}, expands to {row.text}.")
        return True

    def _refuse_suggestion(self, row: Candidate, answered: list[str]) -> bool:
        if self._learner is not None:
            self._learner.store.refuse(row.key)
        answered.append(row.key)
        self._announce("That phrase will not be suggested again.")
        return True

    def _not_in_program(self, row: Candidate, answered: list[str]) -> bool:
        """Stop learning in the program *row* was typed in, and forget the phrase."""
        program = row.program.strip().lower()
        if not program:
            self._announce("Inkwell does not know which program that phrase was typed in.")
            return False
        settings = self._settings
        names = {p.lower() for p in settings.suggestion_programs}
        if settings.suggestion_programs_mode == "only":
            names.discard(program)
        else:
            names.add(program)
        settings.suggestion_programs = sorted(names)
        self._preference_saver.queue(settings)
        if self._learner is not None:
            self._learner.store.drop(row.key)
        answered.append(row.key)
        self._announce(f"Inkwell will not learn from your typing in {program}.")
        return True

    # -- the menu and the tray ---------------------------------------------- #

    def _append_suggestion_rows(self, abbr_menu: Any) -> Any:
        """Abbreviations > Suggestions from Your Typing, a submenu; returns it."""
        sub = wx.Menu()
        ids = {name: wx.NewIdRef() for name in ("review", "on", "pause", "show", "forget")}
        sub.Append(ids["review"], "&Suggestions from Your Typing...\tCtrl+Shift+G")
        sub.AppendCheckItem(ids["on"], "&Learn from My Typing\tCtrl+Alt+L")
        sub.AppendCheckItem(ids["pause"], "&Pause Learning for an Hour\tCtrl+Alt+P")
        sub.Append(ids["show"], "S&how What Inkwell Has Learned...\tCtrl+Alt+W")
        sub.Append(ids["forget"], "&Forget Everything Learned...\tCtrl+Alt+Shift+F")
        abbr_menu.AppendSubMenu(sub, "Su&ggestions from Your Typing")
        bind = self.frame.Bind
        bind(wx.EVT_MENU, lambda _e: self.open_typing_suggestions(), id=ids["review"])
        bind(wx.EVT_MENU, lambda _e: self.toggle_typing_suggestions(), id=ids["on"])
        bind(wx.EVT_MENU, lambda _e: self.toggle_learning_pause(), id=ids["pause"])
        bind(wx.EVT_MENU, lambda _e: self.show_learned(), id=ids["show"])
        bind(wx.EVT_MENU, lambda _e: self.forget_learned(), id=ids["forget"])
        self._keep_menu_ids(*ids.values())  # type: ignore[attr-defined]
        self._suggest_ids = ids
        self._sync_suggestion_rows(sub)
        return sub

    def _sync_suggestion_rows(self, menu: Any = None) -> None:
        """Keep the two check marks true to what is happening now."""
        ids = self._suggest_ids
        target = menu
        if target is None and self.frame is not None:
            target = self.frame.GetMenuBar()
        if ids is None or target is None:
            return
        on = bool(self._settings.typing_suggestions)
        learner = self._learner
        target.Check(int(ids["on"]), on)
        target.Check(int(ids["pause"]), bool(learner is not None and learner.store.paused()))

    def _append_suggestion_tray_rows(self, menu: Any) -> list[Any]:
        """The tray's rows: the switch, the pause and the list. Bound on *menu*."""
        on_id, pause_id, review_id = wx.NewIdRef(), wx.NewIdRef(), wx.NewIdRef()
        learner = self._learner
        menu.AppendCheckItem(on_id, "&Learn from My Typing")
        menu.Check(on_id, bool(getattr(self._settings, "typing_suggestions", False)))
        menu.Enable(on_id, not self._safe_mode)
        menu.AppendCheckItem(pause_id, "&Pause Learning for an Hour")
        menu.Check(pause_id, bool(learner is not None and learner.store.paused()))
        menu.Enable(pause_id, learner is not None)
        menu.Append(review_id, "Su&ggestions from Your Typing...")
        menu.Enable(review_id, learner is not None)
        menu.Bind(wx.EVT_MENU, lambda _e: self.toggle_typing_suggestions(), id=on_id)
        menu.Bind(wx.EVT_MENU, lambda _e: self.toggle_learning_pause(), id=pause_id)
        menu.Bind(wx.EVT_MENU, lambda _e: self.open_typing_suggestions(), id=review_id)
        return [on_id, pause_id, review_id]
