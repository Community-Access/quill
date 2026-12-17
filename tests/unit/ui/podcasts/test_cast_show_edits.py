"""Exercise the per-show Category and Save callbacks with synthetic controls."""

from unittest.mock import MagicMock, Mock

import pytest

from quill.core.podcasts import settings_catalog, subscriptions
from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.settings_resolver import set_value
from quill.core.podcasts.settings_types import CATEGORY_PLAYBACK, CATEGORY_STORAGE, LEVEL_SHOW
from quill.ui.podcasts import sync_scope
from quill.ui.podcasts.show_settings_dialog import ShowSettingsWindow


class _Field:
    """A control can display fewer digits than the underlying stored value."""

    def __init__(self, parent, *, initial=0, **kwargs):
        self.value = initial
        self.digits = None
        self.text = None
        self.Bind = Mock()
        self.SetHelpText = self.SetName = self.Enable = Mock()

    def GetValue(self):
        return self.value

    def SetValue(self, value):
        self.value = value
        self.text = None

    GetSelection = GetValue
    SetSelection = SetValue

    def SetDigits(self, digits):
        self.digits = digits

    def GetTextValue(self):
        if self.text is not None:
            return self.text
        return str(round(self.value, self.digits) if self.digits is not None else self.value)

    def HasFocus(self):
        return False

    def IsEnabled(self):
        return True


@pytest.fixture
def editor(monkeypatch, tmp_path):
    monkeypatch.setattr(sync_scope, "state", lambda show: (False, False))
    show = PodcastShow(id="test", title="Test", feed_url="https://fixture.invalid/show")
    library = subscriptions.PodcastLibrary(shows=[show])
    window = ShowSettingsWindow.__new__(ShowSettingsWindow)
    window._host = window._body = None
    window._wx = MagicMock()
    window._wx.Button.return_value.HasFocus.return_value = False
    window.frame = Mock()
    window._announce = Mock()
    for name in ("CheckBox", "Choice", "TextCtrl", "SpinCtrl", "SpinCtrlDouble"):
        setattr(window._wx, name, _Field)
    window.load(
        library=library,
        show=show,
        on_saved=lambda: subscriptions.save_library(tmp_path, library),
    )
    return window


def _select(window, category):
    window._category.SetSelection(window._categories.index(category))
    window._on_category(None)


def _row(window, key):
    return next(item for item in window._controls if item.definition.id == key)


def test_save_keeps_pending_edits_across_categories_and_reopens(editor, tmp_path):
    _select(editor, CATEGORY_PLAYBACK)
    _row(editor, "speed").control.text = "1.35"
    _select(editor, CATEGORY_STORAGE)
    _row(editor, "retention_count").control.SetValue(12)
    assert editor._library.scope_overrides == {}
    editor.menu_rows()[0][1]()  # Ctrl+S from Storage
    saved = subscriptions.load_library(tmp_path, strict=True)
    assert saved.scope_overrides["show:test"] == {"speed": 1.35, "retention_count": 12}
    assert "Saved 2 settings" in editor._announce.call_args.args[0]
    _select(editor, CATEGORY_PLAYBACK)
    assert _row(editor, "speed").read() == 1.35
    editor._on_ok(None)
    assert "Nothing was changed" in editor._announce.call_args.args[0]


def test_revisiting_and_reverting_creates_no_override(editor):
    _select(editor, CATEGORY_PLAYBACK)
    original = _row(editor, "speed").read()
    _row(editor, "speed").control.SetValue(1.55)
    _select(editor, CATEGORY_STORAGE)
    _select(editor, CATEGORY_PLAYBACK)
    assert _row(editor, "speed").read() == 1.55
    _row(editor, "speed").control.SetValue(original)
    _select(editor, CATEGORY_STORAGE)
    editor._on_ok(None)
    assert editor._library.scope_overrides == {}


def test_legacy_choice_and_rounded_speed_do_not_freeze_inherited_settings(editor):
    editor._library.settings.playback_mode = "retired"
    editor._library.settings.speed = 1.237
    _select(editor, CATEGORY_PLAYBACK)
    _row(editor, "skip_forward_seconds").control.SetValue(42)
    editor._on_ok(None)
    assert editor._library.scope_overrides["show:test"] == {"skip_forward_seconds": 42}
    # Choosing the first supported option explicitly must still work.
    choice = _row(editor, "playback_mode")
    choice.control.SetSelection(0)
    editor._on_ok(None)
    assert editor._library.scope_overrides["show:test"]["playback_mode"] == "download"


def test_follow_drops_only_that_rows_pending_edit(editor):
    speed = settings_catalog.definition("speed")
    set_value(editor._library, speed, 1.5, level=LEVEL_SHOW, scope_id="test")
    _select(editor, CATEGORY_PLAYBACK)
    _row(editor, "speed").control.SetValue(2.0)
    _row(editor, "skip_forward_seconds").control.SetValue(42)
    editor._on_follow(speed)
    editor._on_ok(None)
    assert editor._library.scope_overrides["show:test"] == {"skip_forward_seconds": 42}


def test_reloading_discards_unsaved_values_without_touching_either_show(editor):
    _select(editor, CATEGORY_PLAYBACK)
    _row(editor, "speed").control.SetValue(1.6)
    _select(editor, CATEGORY_STORAGE)
    other = PodcastShow(id="second", title="Other", feed_url="https://fixture.invalid/two")
    editor._library.shows.append(other)
    editor.load(library=editor._library, show=other)
    editor._on_ok(None)
    assert editor._library.scope_overrides == {}
