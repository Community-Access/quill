"""Quill Inkwell's suggestions from your typing, in the app (IW-SUG-1, IW-SUG-4,
IW-SUG-5, IW-SUG-6, IW-SUG-7).

A host built from the real mixin on a real (never shown) frame: the message
box answers what a test tells it to, the modal path hands the real dialog to
the test, and the encryption is a reversible stand-in so the file can be read.
``wx.CallAfter`` runs inline.
"""

from __future__ import annotations

import base64
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.apps import inkwell_suggestions  # noqa: E402
from quill.apps.inkwell_suggest_dialog import (  # noqa: E402
    TYPING_TITLE,
    TypingSuggestionsDialog,
    suggestion_label,
)
from quill.apps.inkwell_suggestions import InkwellSuggestionsMixin, learned_report  # noqa: E402
from quill.core.abbreviations import Abbreviation, AbbreviationLibrary  # noqa: E402
from quill.core.expansion.settings import InkwellSettings  # noqa: E402
from quill.core.expansion.suggestions import (  # noqa: E402
    STORE_FILENAME,
    SUGGEST_AFTER,
    LearnRules,
    TypedWord,
)

_PHRASE = "thank you for your help."


class _Reversible:
    def protect(self, text: str) -> str:
        return base64.b64encode(text.encode("utf-8")).decode("ascii")

    def unprotect(self, token: str) -> str:
        return base64.b64decode(token.encode("ascii")).decode("utf-8")


class _Host(InkwellSuggestionsMixin):
    def __init__(self, data_dir: Path, frame: Any) -> None:
        self.frame = frame
        self._settings = InkwellSettings()
        self._data_dir = data_dir
        self._safe_mode = False
        self.saved: list[bool] = []
        self._preference_saver = SimpleNamespace(
            queue=lambda s: self.saved.append(bool(s.typing_suggestions))
        )
        self._library = AbbreviationLibrary(
            version=2, abbreviations=[Abbreviation(id="1", abbreviation="sig", expansion="R")]
        )
        self.said: list[str] = []
        self.asked: list[tuple[str, str, int]] = []
        self.answer = wx.NO
        self.dialogs: list[Any] = []
        self.drive: Any = None
        self.added: list[tuple[str, str]] = []
        self.kept_ids: list[Any] = []

    def _announce(self, message: str, *, force: bool = False, sound: str = "") -> None:
        self.said.append(message)

    def _show_message_box(self, message: str, caption: str, style: int) -> int:
        self.asked.append((message, caption, style))
        return self.answer

    def _show_modal_dialog(self, dialog: Any, title: str) -> int:
        self.dialogs.append((dialog, title))
        if self.drive is not None:
            self.drive(dialog)
        return wx.ID_CANCEL

    def _keep_menu_ids(self, *ids: Any) -> None:
        self.kept_ids.extend(ids)

    def _viewer_places(self) -> Any:
        return None

    def _inkwell_add_suggestions(self, chosen: list[tuple[str, str]]) -> int:
        self.added.extend(chosen)
        for short, text in chosen:
            self._library.abbreviations.append(
                Abbreviation(id=short, abbreviation=short, expansion=text)
            )
        return len(chosen)

    def type_phrase(
        self, phrase: str = _PHRASE, times: int = SUGGEST_AFTER, process: str = "outlook.exe"
    ) -> None:
        """What the hook would hand over, learned at once (the thread is not needed)."""
        assert self._learner is not None
        for _ in range(times):
            buffer = ""
            for token in phrase.split(" "):
                buffer += token + " "
                self._learner.handle(TypedWord(buffer, process, 9))
            self._learner.idle()


@pytest.fixture
def host(tmp_path: Path, wx_session_app, wx_call_after, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(inkwell_suggestions, "_protector", _Reversible)
    wx_call_after()  # inline
    played: list[str] = []
    monkeypatch.setattr("quill.ui.inkwell_outcomes.play_cue", played.append)
    frame = wx.Frame(None)
    made = _Host(tmp_path, frame)
    made.played = played  # type: ignore[attr-defined]
    yield made
    made._stop_suggestions()
    frame.Destroy()


def _turn_on(host: _Host) -> None:
    host.answer = wx.YES
    assert host.set_typing_suggestions(True) is True


# -- IW-SUG-1: opt-in only ------------------------------------------------------


def test_a_new_install_learns_nothing(host: _Host) -> None:
    host._start_suggestions()
    assert host._settings.typing_suggestions is False
    assert host._learner is None
    assert not (host._data_dir / STORE_FILENAME).exists()


def test_turning_on_asks_first_and_enter_answers_no(host: _Host) -> None:
    host.answer = wx.NO  # what Enter gives: No is the default button
    assert host.set_typing_suggestions(True) is False
    ((message, caption, style),) = host.asked
    assert caption == "Suggestions from Your Typing"
    assert style & wx.NO_DEFAULT and style & wx.YES_NO
    assert "scrambled" in message and "never put in a family backup" in message
    assert host._settings.typing_suggestions is False and host._learner is None
    assert not (host._data_dir / STORE_FILENAME).exists()
    assert host.said[-1] == "Suggestions from your typing stay off."


def test_yes_turns_learning_on_and_off_deletes_everything(host: _Host) -> None:
    _turn_on(host)
    assert host._learner is not None and (host._data_dir / STORE_FILENAME).exists()
    host.type_phrase()
    assert host._learner.store.pending()
    assert host.set_typing_suggestions(False) is False
    assert host._learner is None
    assert not (host._data_dir / STORE_FILENAME).exists()  # no learned data on disk
    assert host.saved[-1] is False
    assert "everything learned is deleted" in host.said[-1]


def test_a_switch_on_with_nothing_kept_here_is_turned_off(host: _Host) -> None:
    """A restored backup or a copied settings file cannot turn learning on."""
    host._settings.typing_suggestions = True
    host._start_suggestions()
    assert host._settings.typing_suggestions is False and host._learner is None
    assert host.saved == [False]


def test_learning_comes_back_on_after_a_restart(host: _Host) -> None:
    _turn_on(host)
    host.type_phrase()
    host._stop_suggestions()
    host._start_suggestions()
    assert host._learner is not None
    assert [c.text for c in host._learner.store.pending()] == [_PHRASE]


def test_safe_mode_keeps_suggestions_off(host: _Host) -> None:
    host._safe_mode = True
    host.answer = wx.YES
    assert host.set_typing_suggestions(True) is False
    assert host.asked == [] and "Safe Mode" in host.said[-1]


# -- IW-SUG-5: how it suggests --------------------------------------------------


def test_a_new_suggestion_plays_one_sound_and_takes_no_focus(host: _Host) -> None:
    _turn_on(host)
    host.said.clear()
    host.type_phrase()
    assert host.played == ["inkwell_suggestion"]  # type: ignore[attr-defined]
    assert host.dialogs == [] and host.said == []  # no window, no words: just the sound


def test_silent_feedback_plays_no_sound(host: _Host) -> None:
    _turn_on(host)
    host._settings.action_feedback = "silent"
    host.type_phrase()
    assert host.played == []  # type: ignore[attr-defined]


def test_the_periodic_summary_says_how_many_when_it_changed(host: _Host) -> None:
    _turn_on(host)
    assert host._sum_up_suggestions() == ""
    host.type_phrase()
    assert host._sum_up_suggestions().startswith("Inkwell has 1 suggestion from your typing.")
    assert host._sum_up_suggestions() == ""  # the same number is not said again
    host.type_phrase("see you on monday then.")
    assert host._sum_up_suggestions().startswith("Inkwell has 2 suggestions")


def test_make_an_abbreviation_with_the_proposed_short_form(host: _Host) -> None:
    _turn_on(host)
    host.type_phrase()

    def drive(dialog: TypingSuggestionsDialog) -> None:
        assert dialog.short.GetValue() == "tyfyh"
        assert dialog.list.GetString(0) == suggestion_label(_PHRASE, 5, "outlook.exe")
        assert dialog.make_selected() is True
        assert dialog.list.GetCount() == 0 and not dialog.make_button.IsEnabled()

    host.drive = drive
    assert host.open_typing_suggestions() == 1
    assert host.dialogs[0][1] == TYPING_TITLE
    assert host.added == [("tyfyh", _PHRASE)]
    assert host._learner is not None and host._learner.store.pending() == []
    host.type_phrase()  # it is an abbreviation now: never suggested again
    assert host._learner.store.pending() == []


def test_make_an_abbreviation_with_a_changed_short_form_and_a_clash(host: _Host) -> None:
    _turn_on(host)
    host.type_phrase()

    def drive(dialog: TypingSuggestionsDialog) -> None:
        dialog.short.ChangeValue("sig")  # already an abbreviation
        assert dialog.make_selected() is False
        assert dialog.list.GetCount() == 1
        dialog.short.ChangeValue("thx")
        assert dialog.make_selected() is True

    host.drive = drive
    host.open_typing_suggestions()
    assert "sig is already an abbreviation" in host.said[-2]
    assert host.added == [("thx", _PHRASE)]


def test_not_this_one_is_never_suggested_again(host: _Host) -> None:
    _turn_on(host)
    host.type_phrase()
    host.drive = lambda dialog: dialog.refuse_selected()
    assert host.open_typing_suggestions() == 1
    host.type_phrase(times=SUGGEST_AFTER * 2)
    assert host._learner is not None and host._learner.store.pending() == []
    assert host.added == []


def test_not_in_this_program_stops_learning_there(host: _Host) -> None:
    _turn_on(host)
    host.type_phrase()
    host.drive = lambda dialog: dialog.not_here_selected()
    assert host.open_typing_suggestions() == 1
    assert host._settings.suggestion_programs == ["outlook.exe"]
    assert host.said[-1] == "Inkwell will not learn from your typing in outlook.exe."
    assert host._learner is not None
    before = host._learner.store.scrambled_count()
    host.type_phrase(times=SUGGEST_AFTER * 2)
    assert host._learner.store.scrambled_count() == before  # nothing new counted there
    assert host._learner.store.pending() == []
    host.type_phrase(process="winword.exe")  # other programs still learn
    assert host._learner.store.pending()


def test_not_in_this_program_with_learn_only_takes_it_off_the_list(host: _Host) -> None:
    _turn_on(host)
    host._settings.suggestion_programs_mode = "only"
    host._settings.suggestion_programs = ["outlook.exe", "winword.exe"]
    host.type_phrase()
    host.drive = lambda dialog: dialog.not_here_selected()
    host.open_typing_suggestions()
    assert host._settings.suggestion_programs == ["winword.exe"]


def test_with_nothing_to_suggest_the_list_does_not_open(host: _Host) -> None:
    _turn_on(host)
    assert host.open_typing_suggestions() == 0
    assert host.dialogs == [] and host.said[-1].startswith("No suggestions yet.")
    host.set_typing_suggestions(False)
    assert host.open_typing_suggestions() == 0
    assert "are off" in host.said[-1]


def test_the_dialogs_controls_each_have_help_and_unique_access_keys(host: _Host) -> None:
    _turn_on(host)
    host.type_phrase()
    dialog = TypingSuggestionsDialog(
        host.frame,
        host._learner.store.pending(),  # type: ignore[union-attr]
        propose=lambda _row: "x",
        make=lambda _r, _s: True,
        refuse=lambda _r: True,
        not_here=lambda _r: True,
    )
    try:
        keys = []
        for child in dialog.GetChildren():
            label = child.GetLabel() if hasattr(child, "GetLabel") else ""
            if "&" in label:
                keys.append(label[label.index("&") + 1].lower())
            if isinstance(child, (wx.Button, wx.ListBox, wx.TextCtrl)):
                assert child.GetHelpText(), child
        assert len(keys) == len(set(keys))
    finally:
        dialog.Destroy()


# -- IW-SUG-6: control and honesty ---------------------------------------------


def test_pause_learning_for_an_hour_records_nothing(host: _Host) -> None:
    _turn_on(host)
    assert host.toggle_learning_pause() is True
    assert host.said[-1].startswith("Learning from your typing is paused until")
    host.type_phrase(times=SUGGEST_AFTER * 2)
    assert host._learner is not None and host._learner.store.scrambled_count() == 0
    assert host.toggle_learning_pause() is False
    host.type_phrase()
    assert host._learner.store.pending()


def test_forget_everything_asks_and_no_is_the_default(host: _Host) -> None:
    _turn_on(host)
    host.type_phrase()
    host.asked.clear()
    host.answer = wx.NO
    assert host.forget_learned() is False
    assert host.asked[0][2] & wx.NO_DEFAULT
    assert host._learner is not None and host._learner.store.pending()
    host.answer = wx.YES
    assert host.forget_learned() is True
    assert host._learner.store.pending() == [] and host._learner.store.scrambled_count() == 0
    assert host._settings.typing_suggestions is True  # still on, from nothing
    assert (host._data_dir / STORE_FILENAME).exists()


def test_show_what_inkwell_has_learned_is_the_honest_list(
    host: _Host, monkeypatch: pytest.MonkeyPatch
) -> None:
    shown: list[tuple[str, str, str]] = []
    monkeypatch.setattr(
        "quill.ui.inkwell_text_viewer.show_text",
        lambda _parent, _places, key, title, text: shown.append((key, title, text)),
    )
    _turn_on(host)
    host.type_phrase()
    host.type_phrase("only typed once here", times=1)
    host.show_learned()
    ((key, title, text),) = shown
    assert title == "What Inkwell Has Learned"
    assert f"{_PHRASE}: typed 5 times, last in outlook.exe" in text
    assert "only typed once here" not in text  # seen once: a scrambled number only
    assert "Phrases counted only as scrambled numbers, with no words kept: " in text
    assert "Nothing is sent anywhere." in text


def test_the_report_says_where_it_learns() -> None:
    from quill.core.expansion.suggestions import SuggestionStore

    store = SuggestionStore(Path("unused.json"), None)
    only = LearnRules(enabled=True, mode="only", programs=frozenset({"outlook.exe"}))
    assert "Learning only in: outlook.exe." in learned_report(store, only, path=Path("x"))
    assert "are off" in learned_report(store, LearnRules(), path=Path("x"))
    assert "in memory only" in learned_report(store, only, path=Path("x"))


# -- the menu, the tray and the hook's notice -----------------------------------


def test_the_submenu_rows_have_keys_and_true_check_marks(host: _Host) -> None:
    bar = wx.MenuBar()
    menu = wx.Menu()
    bar.Append(menu, "&Abbreviations")
    host.frame.SetMenuBar(bar)
    sub = host._append_suggestion_rows(menu)
    labels = [item.GetItemLabel() for item in sub.GetMenuItems()]
    assert labels == [
        "&Suggestions from Your Typing...\tCtrl+Shift+G",
        "&Learn from My Typing\tCtrl+Alt+L",
        "&Pause Learning for an Hour\tCtrl+Alt+P",
        "S&how What Inkwell Has Learned...\tCtrl+Alt+W",
        "&Forget Everything Learned...\tCtrl+Alt+Shift+F",
    ]
    ids = host._suggest_ids
    assert ids is not None and not bar.IsChecked(int(ids["on"]))
    _turn_on(host)
    assert bar.IsChecked(int(ids["on"]))
    host.toggle_learning_pause()
    assert bar.IsChecked(int(ids["pause"]))


def test_the_tray_offers_the_switch_the_pause_and_the_list(host: _Host) -> None:
    menu = wx.Menu()
    ids = host._append_suggestion_tray_rows(menu)
    assert [menu.FindItemById(int(i)).GetItemLabel() for i in ids] == [
        "&Learn from My Typing",
        "&Pause Learning for an Hour",
        "Su&ggestions from Your Typing...",
    ]
    assert not menu.IsEnabled(int(ids[1]))  # nothing to pause while off
    host.answer = wx.YES
    event = wx.CommandEvent(wx.wxEVT_MENU, int(ids[0]))
    menu.ProcessEvent(event)
    assert host._settings.typing_suggestions is True


def test_the_hooks_typed_notice_reaches_the_learner_queue(host: _Host) -> None:
    from quill.platform.windows.expansion_hook_words import TYPED, Notice
    from quill.ui.inkwell_outcomes import InkwellOutcomesMixin

    offered: list[Any] = []

    class _Outcomes(InkwellOutcomesMixin):
        def _offer_typed(self, word: Any) -> None:
            offered.append(word)

    word = TypedWord("hello there friend ", "notepad.exe", 1)
    _Outcomes()._on_hook_notice(Notice(TYPED, word))
    assert offered == [word]


# -- Preferences > Suggestions (IW-SUG-1, IW-SUG-4) -----------------------------


def test_the_preferences_page_saves_where_it_learns_and_asks_to_turn_on(host: _Host) -> None:
    from quill.apps.inkwell_suggestion_prefs import SuggestionsPage, apply_suggestions_page

    panel = wx.Panel(host.frame)
    sizer = wx.BoxSizer(wx.VERTICAL)
    page = SuggestionsPage(panel, sizer, host)
    assert page.enabled.GetValue() is False and page.enabled.GetHelpText()
    page.mode.SetSelection(1)
    page.mode.ProcessEvent(wx.CommandEvent(wx.wxEVT_CHOICE, page.mode.GetId()))
    page.programs.entry.SetValue("WINWORD")
    page.programs.add_typed()
    page.enabled.SetValue(True)
    page.enabled.ProcessEvent(wx.CommandEvent(wx.wxEVT_CHECKBOX, page.enabled.GetId()))
    host.answer = wx.NO
    assert apply_suggestions_page(host, page) == 1
    assert host._settings.suggestion_programs_mode == "only"
    assert host._settings.suggestion_programs == ["winword.exe"]
    assert host.asked and host._settings.typing_suggestions is False  # No: stays off
    assert set(page.controls()) == {
        "inkwell.typing_suggestions",
        "inkwell.suggestion_programs_mode",
        "inkwell.suggestion_programs",
    }


def test_the_real_window_has_the_submenu_and_the_page(
    quill_data_dir: Path, wx_session_app, monkeypatch: pytest.MonkeyPatch, closed_machine_doors
) -> None:
    from quill.apps import inkwell_preference_pages as pages
    from quill.apps.inkwell import QuillInkwellFrame

    frame = QuillInkwellFrame(safe_mode=True)
    try:
        bar = frame.frame.GetMenuBar()
        menu = bar.GetMenu(bar.FindMenu("Abbreviations"))
        labels = [item.GetItemLabel() for item in menu.GetMenuItems()]
        assert "Su&ggestions from Your Typing" in labels
        assert pages.SUGGESTIONS in [c.name for c in pages.categories({})]
        assert not (quill_data_dir / STORE_FILENAME).exists()
    finally:
        frame._preference_saver.flush()
        frame._task_manager.shutdown(wait=True)
        timer = getattr(frame, "_ipc_timer", None)
        if timer is not None:
            timer.Stop()
        frame._remove_tray_icon()
        frame.frame.Destroy()
