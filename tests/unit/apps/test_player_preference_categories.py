"""QUILL Player's Preferences, in categories (Jeff, 2026-12-24).

"player should have multiple categories for settings to declutter the user
interface." These drive the real window's Preferences, built but not shown
modally, and check what a listener depends on: the pages and what is on them,
that focus starts in Find a setting, that Ctrl+Tab moves between pages,
that each page's access keys are its own, that every control answers F1, that
the page last open comes back, that Find a setting brings the right page
forward, and that a later page (VST3 Plugins) can be added.

Like ``test_player_media_keys.py`` these run with the machine-wide doors closed,
so none needs the ``machine_global`` mark.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

pytestmark = pytest.mark.usefixtures("closed_machine_doors")

from quill.apps import player_preference_pages as pages  # noqa: E402
from quill.apps import player_preferences  # noqa: E402
from quill.ui import app_preferences_dialog  # noqa: E402

_SIX = ["General", "Playback", "Volume", "Sound and Effects", "Speech and Feedback", "Keyboard"]


@pytest.fixture
def player(quill_data_dir: Path, wx_session_app: Any, monkeypatch: pytest.MonkeyPatch, request):
    from tests.unit.docs._app_menu_bar import real_app_shell

    monkeypatch.setattr(sys, "platform", "win32")
    with real_app_shell(monkeypatch, request, "quill.apps.player", "QuillMediaPlayerFrame") as app:
        said: list[str] = []
        app._announce = lambda message, **_kw: said.append(str(message))
        app.said = said
        yield app


@pytest.fixture
def built(player: Any, monkeypatch: pytest.MonkeyPatch):
    """Open Preferences; *answer* decides what show() returns (None: Cancel)."""
    seen: dict[str, Any] = {"answer": None}

    def _show(self: Any) -> Any:
        seen["dialog"] = self
        hook = seen.get("while_open")
        if callable(hook):
            hook(self)
        if seen["answer"] == "ok":
            self._capture_result()
            return self._result
        return None

    monkeypatch.setattr(app_preferences_dialog.PreferencesDialog, "show", _show)
    monkeypatch.setattr(pages, "_EXTRA", [])
    yield seen
    dialog = seen.get("dialog")
    if dialog is not None:
        dialog.dialog.Destroy()


def _open(player: Any, built: dict[str, Any]) -> Any:
    player_preferences.open_preferences(player)
    return built["dialog"]


def _page_of(dialog: Any, control: Any) -> str:
    child = control
    while child is not None and child.GetParent() is not dialog.book:
        child = child.GetParent()
    for index in range(dialog.book.GetPageCount()):
        if dialog.book.GetPage(index) is child:
            return str(dialog.book.GetPageText(index))
    return ""


def _controls(window: Any) -> list[Any]:
    found = []
    for child in window.GetChildren():
        if isinstance(child, (wx.CheckBox, wx.Choice, wx.Button)):
            found.append(child)
        found.extend(_controls(child))
    return found


def test_the_six_pages_in_order(player: Any, built: dict[str, Any]) -> None:
    dialog = _open(player, built)
    book = dialog.book
    assert isinstance(book, wx.Listbook)
    assert [book.GetPageText(i) for i in range(book.GetPageCount())] == _SIX


@pytest.mark.parametrize(
    ("key", "page"),
    [
        ("player.compact", "General"),
        ("player.sleep", "General"),
        ("player.now_playing_card", "General"),
        ("player.close_action", "General"),
        ("player.seek_step", "Playback"),
        ("player.crossfade", "Playback"),
        ("player.stop_fade_seconds", "Playback"),
        ("app.speed_steps", "Playback"),
        ("player.volume_step", "Volume"),
        ("player.default_volume", "Volume"),
        ("player.start_at_default_volume", "Volume"),
        ("player.output_device", "Sound and Effects"),
        ("app.sounds", "Sound and Effects"),
        ("player.to_equalizer", "Sound and Effects"),
        ("player.restore_sound", "Sound and Effects"),
        ("player.say_volume", "Speech and Feedback"),
        ("player.say_track", "Speech and Feedback"),
        ("player.media_keys", "Keyboard"),
        ("app.slider_keys", "Keyboard"),
        ("player.winamp_keys", "Keyboard"),
        ("player.winamp_ctrl_z", "Keyboard"),
    ],
)
def test_each_setting_is_on_its_page(
    player: Any, built: dict[str, Any], key: str, page: str
) -> None:
    dialog = _open(player, built)
    assert _page_of(dialog, dialog.controls_by_key[key]) == page


def test_the_volume_step_sits_in_the_volume_box(player: Any, built: dict[str, Any]) -> None:
    dialog = _open(player, built)
    box = dialog.controls_by_key["player.volume_step"].GetParent()
    assert isinstance(box, wx.StaticBox) and box.GetLabel() == "Volume"


def test_every_control_answers_f1_and_no_page_repeats_an_access_key(
    player: Any, built: dict[str, Any]
) -> None:
    dialog = _open(player, built)
    book = dialog.book
    for index in range(book.GetPageCount()):
        letters: list[str] = []
        for control in _controls(book.GetPage(index)):
            assert control.GetHelpText().strip(), control.GetLabel()
            label = control.GetLabel()
            if "&" in label.replace("&&", ""):
                letters.append(label[label.index("&") + 1].lower())
        for text in book.GetPage(index).GetChildren():
            if isinstance(text, wx.StaticText) and "&" in text.GetLabel():
                letters.append(text.GetLabel().split("&", 1)[1][0].lower())
        assert len(letters) == len(set(letters)), (book.GetPageText(index), letters)
    for button_id in (wx.ID_OK, wx.ID_CANCEL):
        button = dialog.dialog.FindWindow(button_id)
        assert "&" not in button.GetLabel()
        assert button.GetHelpText()


def test_focus_starts_in_find_a_setting_and_tab_reaches_the_categories(
    player: Any, built: dict[str, Any]
) -> None:
    """Jeff, 2026-12-24: Preferences opened on the category list; it opens in the search."""
    dialog = _open(player, built)
    view = dialog.book.GetListView()
    assert view.GetName() == "Preferences categories"
    assert "Ctrl+Tab" in view.GetHelpText()
    assert dialog.book.GetHelpText()
    search = dialog.dialog._quill_preferences_search
    assert dialog.first_focus() is search.search
    assert search.search.GetName() == "Find a setting"
    # Tab order: the search's panel comes before the category list.
    children = list(dialog.dialog.GetChildren())
    assert children.index(search.panel) < children.index(dialog.book)


def test_preferences_opens_with_focus_in_the_search_on_the_last_page(
    player: Any, monkeypatch: pytest.MonkeyPatch, wx_call_after: Any
) -> None:
    """The real show(): what holds focus once the window is up, and which page shows."""
    from quill.ui import dialog_contract

    monkeypatch.setattr(pages, "_EXTRA", [])
    pages.remember_category("Volume")
    seen: dict[str, Any] = {}
    queued: list[Any] = []
    wx_call_after(queued.append)

    def fake_show(_dialog: Any, *_a: Any, **_k: Any) -> int:
        for call in list(queued):  # the deferred first focus runs inside the modal loop
            call()
        return wx.ID_CANCEL

    focused: list[Any] = []
    monkeypatch.setattr(dialog_contract, "show_modal_dialog", fake_show)
    real_init = app_preferences_dialog.PreferencesDialog.__init__

    def spy_init(self: Any, *args: Any, **kwargs: Any) -> None:
        real_init(self, *args, **kwargs)
        seen["dialog"] = self
        field = self.first_focus()
        original = field.SetFocus

        def set_focus() -> None:
            focused.append(field)
            original()

        field.SetFocus = set_focus  # type: ignore[method-assign]

    monkeypatch.setattr(app_preferences_dialog.PreferencesDialog, "__init__", spy_init)
    player_preferences.open_preferences(player)
    dialog = seen["dialog"]
    assert focused and focused[-1].GetName() == "Find a setting"
    assert dialog.category == "Volume"  # the page last open still comes back


def test_ctrl_tab_and_ctrl_page_down_move_between_pages(player: Any, built: dict[str, Any]) -> None:
    dialog = _open(player, built)

    def key(code: int, *, shift: bool = False) -> Any:
        event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        event.SetKeyCode(code)
        event.SetControlDown(True)
        event.SetShiftDown(shift)
        return event

    assert dialog._category_step(key(wx.WXK_TAB)) == 1
    assert dialog._category_step(key(wx.WXK_TAB, shift=True)) == -1
    assert dialog._category_step(key(wx.WXK_PAGEDOWN)) == 1
    assert dialog._category_step(key(wx.WXK_PAGEUP)) == -1
    plain = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    plain.SetKeyCode(wx.WXK_TAB)
    assert dialog._category_step(plain) == 0
    dialog.go_to_category(0)
    dialog._on_char_hook(key(wx.WXK_TAB))
    assert dialog.category == "Playback" and dialog.book.GetSelection() == 1
    dialog._on_char_hook(key(wx.WXK_TAB, shift=True))
    dialog._on_char_hook(key(wx.WXK_TAB, shift=True))
    assert dialog.category == "Keyboard"  # it wraps


def test_the_page_last_open_comes_back(player: Any, built: dict[str, Any]) -> None:
    built["while_open"] = lambda dialog: dialog.go_to_category(_SIX.index("Volume"))
    _open(player, built).dialog.Destroy()
    assert pages.last_category() == "Volume"
    built["while_open"] = None
    dialog = _open(player, built)
    assert dialog.category == "Volume"
    assert dialog.book.GetSelection() == _SIX.index("Volume")


def test_find_a_setting_brings_its_page_forward(player: Any, built: dict[str, Any]) -> None:
    from quill.ui.preferences_search import PreferencesSearch

    dialog = _open(player, built)
    dialog.go_to_category(0)
    search = PreferencesSearch(dialog.dialog)
    try:
        search._navigate(dialog.controls_by_key["player.winamp_ctrl_b"])
        assert dialog.book.GetPageText(dialog.book.GetSelection()) == "Keyboard"
        assert dialog.category == "Keyboard"
    finally:
        search.close()


def test_layout_only_the_results_are_the_ones_they_were(
    player: Any, built: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """OK with nothing changed saves what was there: the positions still line up."""
    from quill.apps import player_deck_prefs, player_default_volume

    saved: dict[str, Any] = {}
    monkeypatch.setattr(
        player_deck_prefs, "save_deck_pref", lambda key, value: saved.__setitem__(key, value)
    )
    monkeypatch.setattr(
        player_default_volume,
        "save_deck_pref",
        lambda key, value: saved.__setitem__(key, value),
    )
    built["answer"] = "ok"
    _open(player, built)
    from quill.core.media import deck_settings as ds

    assert saved[ds.SEEK_STEP_KEY] == str(ds.DEFAULT_SEEK_STEP_SECONDS)
    assert saved[ds.VOLUME_STEP_KEY] == str(ds.DEFAULT_VOLUME_STEP)
    assert saved[ds.CROSSFADE_KEY] == "off"
    assert saved[ds.spoken_key("volume")] == "on"


def test_when_closing_the_window_is_saved_on_ok(player: Any, built: dict[str, Any]) -> None:
    from quill.apps import player_close

    labels = ["Ask every time", "Exit", "Minimize to Tray"]
    built["while_open"] = lambda dialog: dialog.controls_by_key["player.close_action"].SetSelection(
        labels.index("Minimize to Tray")
    )
    built["answer"] = "ok"
    dialog = _open(player, built)
    choice = dialog.controls_by_key["player.close_action"]
    assert choice.GetStrings() == labels
    assert choice.GetHelpText().startswith("When closing the window:")
    assert player_close.saved_close_action() == "minimize"


def test_the_equalizer_and_effects_buttons_leave_for_the_main_window(
    player: Any, built: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    left: list[str] = []
    monkeypatch.setattr(
        app_preferences_dialog.PreferencesDialog,
        "leave_for",
        lambda _self, entry: left.append(entry.key),
    )
    dialog = _open(player, built)
    for key in ("player.to_equalizer", "player.to_effects"):
        button = dialog.controls_by_key[key]
        button.ProcessWindowEvent(wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId()))
    assert left == ["player.eq_preset", "player.effects"]


def test_the_effects_route_lands_on_the_effects_page(player: Any) -> None:
    from quill.core.app_settings_index import PLAYER_SETTINGS

    entry = next(entry for entry in PLAYER_SETTINGS if entry.key == "player.effects")
    player_preferences.go_to_setting(player, entry)
    focused = wx.Window.FindFocus()
    assert focused is None or focused.GetParent() is player._effects_panel
    assert "Effects" in player.said[-1]


def test_a_later_page_can_be_added_and_saves_on_ok_only(player: Any, built: dict[str, Any]) -> None:
    saved: list[bool] = []

    def _build(_host: Any, page: Any, sizer: Any) -> Any:
        check = wx.CheckBox(page, label="Use &plugins")
        check.SetHelpText("Use plugins: a test page.")
        sizer.Add(check, 0, wx.ALL, 8)
        return lambda: saved.append(check.GetValue())

    pages.add_category(pages.PlayerCategory("Plugins", "Plugins: a test page.", _build))
    dialog = _open(player, built)
    names = [dialog.book.GetPageText(i) for i in range(dialog.book.GetPageCount())]
    assert names == [*_SIX, "Plugins"]
    assert saved == []  # Cancel
    dialog.dialog.Destroy()
    built["answer"] = "ok"
    pages.add_category(
        pages.PlayerCategory("Plugins", "Plugins: a test page.", _build, before="Keyboard")
    )
    dialog = _open(player, built)
    names = [dialog.book.GetPageText(i) for i in range(dialog.book.GetPageCount())]
    assert names[-2:] == ["Plugins", "Keyboard"]
    assert saved == [False]


def test_a_category_with_nothing_on_it_is_not_drawn(wx_session_app: Any) -> None:
    frame = wx.Frame(None)
    try:
        dialog = app_preferences_dialog.PreferencesDialog(
            frame,
            app_title="Test",
            checkboxes=[
                app_preferences_dialog.PreferenceCheckbox("&One", "One.", True, category="B"),
                app_preferences_dialog.PreferenceCheckbox("&Two", "Two.", False, category="Z"),
            ],
            categories=[
                app_preferences_dialog.PreferenceCategory("A"),
                app_preferences_dialog.PreferenceCategory("B"),
                app_preferences_dialog.PreferenceCategory("Empty"),
            ],
        )
        book = dialog.book
        # "Z" is not a category, so its row goes on the first page rather than nowhere.
        assert [book.GetPageText(i) for i in range(book.GetPageCount())] == ["A", "B"]
        dialog._capture_result()
        assert dialog._result[0] == [True, False]
        dialog.dialog.Destroy()
    finally:
        frame.Destroy()


def test_startup_session_choices_are_accessible(player: Any, built: dict[str, Any]) -> None:
    from quill.apps import player_session

    player_session.register_preferences()
    dialog = _open(player, built)
    startup = next(
        dialog.book.GetPage(i)
        for i in range(dialog.book.GetPageCount())
        if dialog.book.GetPageText(i) == "Startup"
    )
    choice = next(c for c in _controls(startup) if isinstance(c, wx.Choice))
    assert list(choice.GetItems()) == list(player_session.LABELS)
    assert choice.GetSelection() == 0
    assert choice.GetHelpText()
