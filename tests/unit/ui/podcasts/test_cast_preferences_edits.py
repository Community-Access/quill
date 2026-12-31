"""Cast Preferences keeps only final edits after rebuilding a section (#3811)."""

from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest

from quill.core.podcasts import settings_catalog
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts.preferences_window import SECTIONS, AppRow, CastPreferencesWindow


def _checkbox(*_args, **_kwargs):
    control = Mock()
    control.SetValue.side_effect = lambda value: setattr(control.GetValue, "return_value", value)
    return control


def _spin(_panel, *, initial=0.0, inc, **_kwargs):
    control = Mock()
    control.step = inc
    control.digits = 1
    control.SetDigits.side_effect = lambda digits: setattr(control, "digits", digits)
    control.SetValue.side_effect = lambda value: setattr(control.GetValue, "return_value", value)
    control.GetTextValue.side_effect = lambda: f"{control.GetValue():.{control.digits}f}"
    control.SetValue(initial)
    return control


@pytest.fixture
def window(monkeypatch):
    definitions = tuple(settings_catalog.definition(key) for key in ("check_on_launch", "speed"))
    monkeypatch.setattr(settings_catalog, "for_level", lambda _level: definitions)
    win = CastPreferencesWindow.__new__(CastPreferencesWindow)
    win._wx = MagicMock()
    win._wx.CheckBox.side_effect = _checkbox
    win._wx.SpinCtrlDouble.side_effect = _spin
    win._app_rows = [AppRow("resume_on_launch", "Resume", "Resume on launch", "opens")]
    win._history = SimpleNamespace(resume_on_launch=False)
    win._library = PodcastLibrary()
    win._library.settings.speed = 1.15
    win._panel = Mock()
    win._section = Mock()
    win.dialog = Mock()
    win._changed_app, win._changed_defs = {}, {}
    win._built = []
    return win


def _visit(window, section):
    window._section.GetSelection.return_value = [key for key, _ in SECTIONS].index(section)
    window._on_section()
    return {row.key: row.control for row in window._built}


@pytest.mark.parametrize("key", ["check_on_launch", "resume_on_launch"])
def test_reverting_after_a_section_change_discards_only_that_edit(window, key):
    _visit(window, "opens")[key].SetValue(True)
    _visit(window, "playing")["speed"].SetValue(1.5)
    reopened = _visit(window, "opens")
    assert reopened[key].GetValue() is True
    reopened[key].SetValue(False)
    window._on_save(None)
    assert window._result == ({}, {"speed": 1.5})


def test_speed_keeps_catalogue_increment_and_precision_without_creating_an_edit(window):
    speed = _visit(window, "playing")["speed"]
    assert (speed.step, speed.digits, speed.GetTextValue()) == (0.05, 2, "1.15")
    window._on_save(None)
    assert window._result == ({}, {})


def test_save_uses_typed_speed_before_focus_leaves_the_box(window):
    speed = _visit(window, "playing")["speed"]
    speed.GetTextValue.side_effect = lambda: "1,25"
    window._on_save(None)
    assert window._result == ({}, {"speed": 1.25})


def test_action_rows_are_searchable_but_never_saved(window):
    run = Mock()
    window._app_rows.append(
        AppRow(
            "interface_profile_switch",
            "Switch Interface Profile...",
            "Pick a listening interface",
            "interface",
            kind="action",
            action=run,
        )
    )
    index = [key for key, _label in SECTIONS].index("interface")
    window._section.SetSelection.side_effect = lambda value: setattr(
        window._section.GetSelection, "return_value", value
    )
    _visit(window, "opens")
    target = next(
        row
        for row in window._settings_index()
        if row.label == "Interface: Switch Interface Profile..."
    )
    button = target.reveal()
    assert window._section.GetSelection() == index
    assert button is window._wx.Button.return_value
    button.Bind.call_args.args[1](None)
    run.assert_called_once_with()
    window._on_save(None)
    assert window._result == ({}, {})


def test_native_speed_box_does_not_round_the_existing_speed(wx_session_app):
    library = PodcastLibrary()
    library.settings.speed = 1.15
    window = CastPreferencesWindow(
        None, library=library, history=SimpleNamespace(), app_rows=[], open_section="playing"
    )
    try:
        row = next(row for row in window._built if row.key == "speed")
        assert row.control.GetIncrement() == pytest.approx(0.05)
        assert row.control.GetDigits() == 2
        assert row.read() == 1.15
        window._remember()
        assert "speed" not in window._changed_defs
    finally:
        window.dialog.Destroy()
