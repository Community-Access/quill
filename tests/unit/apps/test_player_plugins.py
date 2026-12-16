"""Load real bundled Quillin workers. Use the Player controls with synthetic audio only."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.core import quillin_settings
from quill.core.commands import CommandRegistry
from quill.core.media.player_effects import EFFECTS, Chain, Effect
from quill.core.quillins.loader import set_enabled
from quill.core.quillins.player import checked_filter
from quill.ui.media.player_effects_dialog import PlayerEffectsDialog
from tests.unit.apps.test_player_commands import host as host
from tests.unit.apps.test_player_effects import music as music
from tests.unit.apps.test_player_resume_policy import listener as listener
from tests.unit.apps.test_player_sound import listening as listening
from tests.unit.core.test_quillins_app_host_part3 import _FakeFeatures, _make_host

NIGHT = "ext.com.quill.playernight.night"
VOICE = "ext.com.quill.playerclarity.clarity"


@pytest.fixture()
def plugins(music, monkeypatch, quill_data_dir):
    app = music
    app._safe_mode = False
    app.commands = CommandRegistry()
    app.features = _FakeFeatures()
    app.keymap = {}
    app.jobs = []
    app.later = []
    app._wx = SimpleNamespace(CallAfter=lambda fn, *args: app.later.append((fn, args)))
    app._defer_startup_tasks = Mock()
    app._run_quillin_in_background = lambda name, job: app.jobs.append(job)
    app._start_plugins()
    assert not app.jobs
    app._load_app_quillins()
    yield app
    app._close_plugins()


def _finish(app):
    app.jobs.pop(0)()
    fn, args = app.later.pop(0)
    fn(*args)


def test_actual_workers_preferences_and_speech_recipe(plugins, quill_data_dir):
    app = plugins
    _finish(app)
    assert app._plugin_labels[NIGHT] == "Night Mode"
    assert app._plugin_labels[VOICE] == "Voice Clarity"
    assert len(app._plugin_filters) >= 2
    assert "ratio=4:" in app._plugin_filters[NIGHT]
    assert app._plugin_filters[VOICE] == Effect("speech", 1).graph()
    assert not app.jobs
    quillin_settings.save_settings("com.quill.playernight", {"strong": True})
    quillin_settings.save_settings("com.quill.playerclarity", {"soften": False})
    app._resolve_effect_plugins()
    _finish(app)
    assert "ratio=6:" in app._plugin_filters[NIGHT]
    assert app._plugin_filters[VOICE] == Effect("speech", 0).graph()
    assert not any(
        r.kind == "effect" for r in _make_host("player", safe_mode=True).player_entries()
    )
    item = next(i for i in app._app_host.installed() if i.id == "com.quill.playernight")
    assert "Can add an audio effect" in app._quillin_list_label(item)


def test_effect_list_keyboard_preview_and_settings(plugins, monkeypatch):
    app = plugins
    _finish(app)
    dialog = PlayerEffectsDialog.__new__(PlayerEffectsDialog)
    dialog._host, dialog._path, dialog.chain = app, app._sound_path(), Chain()
    dialog._plugins = app._plugin_labels.copy()
    dialog._last_summary = ""
    dialog._preview = None
    dialog._presets = {}
    for attr in ("_list", "_effect", "_preset", "_up", "_down", "_remove", "_options"):
        setattr(dialog, attr, Mock())
    monkeypatch.setattr(wx, "CallLater", Mock())
    dialog._effect.GetSelection.return_value = len(EFFECTS) + list(dialog._plugins).index(VOICE)
    dialog._add(None)
    dialog._list.Set.assert_called_once_with(["1. Voice Clarity"])
    dialog._list.SetFocus.assert_called_once()
    dialog._audition()
    assert "deesser" in app._player._engine._af_chain
    dialog._list.GetSelection.return_value = 0
    app._plugin_settings = Mock()
    dialog._settings(None)
    app._plugin_settings.assert_called_once_with(VOICE, dialog)
    assert not app.jobs


def test_disabled_effect_disappears_while_reloading_and_old_reply_is_ignored(plugins):
    app = plugins
    _finish(app)
    chain = Chain((Effect(NIGHT), Effect("mono")))
    assert app._set_live_chain(chain, "item")
    assert "acompressor" in app._player._engine._af_chain
    assert "Night Mode" in app._file_info_text()
    app._resolve_effect_plugins()
    app.jobs.pop(0)()
    set_enabled("com.quill.playernight", False)
    app._load_app_quillins()
    assert "acompressor" not in app._player._engine._af_chain
    assert "pan=mono" in app._player._engine._af_chain
    fn, args = app.later.pop(0)
    fn(*args)
    assert NIGHT not in app._plugin_filters
    _finish(app)
    assert NIGHT not in app._plugin_filters
    assert app._live_chain == chain


def test_close_before_worker_does_not_spawn_or_announce(plugins):
    app = plugins
    app._close_plugins()
    app.jobs.pop(0)()
    assert not app.later
    assert not app._active_plugins()


def test_safe_mode_avoids_discovery_and_even_a_cached_effect(music):
    app = music
    app._safe_mode = True
    app._defer_startup_tasks = Mock()
    app.commands = CommandRegistry()
    app._start_plugins()
    app._defer_startup_tasks.assert_not_called()
    assert app._app_host is None
    app._plugin_filters = {NIGHT: "highpass=f=90"}
    assert app._apply_chain(Chain((Effect(NIGHT), Effect("mono"))), 0)
    assert "highpass" not in app._player._engine._af_chain
    assert "pan=mono" in app._player._engine._af_chain


def test_saved_effect_id_is_inert_and_filter_checked_again():
    chain = Chain((Effect("mono"), Effect(NIGHT)))
    copy = Chain.read(chain.data())
    assert copy == chain
    assert copy.filters() == Chain((Effect("mono"),)).filters()
    assert copy.filters(plugins={NIGHT: "amovie=bad.wav"}) == copy.filters()
    assert "highpass=f=50" in copy.filters(plugins={NIGHT: checked_filter("highpass=f=50")})[0]
    with pytest.raises(ValueError):
        Effect("ext.plugin,amovie=bad")
    with pytest.raises(ValueError):
        Effect(NIGHT, 1)
    with pytest.raises(ValueError):
        Effect(NIGHT, gains=(1,) * 10)


def test_plugins_key_keeps_ai_transport_and_page_mnemonics_on_reload(plugins):
    import ast
    import inspect
    import textwrap

    from quill.ui.media.player_access_keys import PLAYER_PANEL_LABELS

    app = plugins
    tree = ast.parse(textwrap.dedent(inspect.getsource(app._build_menu_bar)))
    labels = [
        call.args[1].value
        for call in ast.walk(tree)
        if isinstance(call, ast.Call)
        and len(call.args) >= 2
        and isinstance(call.args[1], ast.Constant)
        and ast.unparse(call.func) in {"menu_bar.Append", "self._append_app_ai_menu"}
    ]
    assert "A&I" in labels and "Plugins (&J)" in labels

    def letter(label):
        return label.partition("&")[2][:1].upper()

    used = [letter(label) for label in labels]
    assert len(set(used)) == len(used)
    # Window, Deck, bookmarks, audio and reserved Winamp Alt shortcuts.
    controls = set("WATCXRODUMKQBZEGL3")
    controls.update(letter(s) for s in PLAYER_PANEL_LABELS.values())
    assert not set(used).intersection(controls)

    app._plugins_menu_index = 6
    app.frame = Mock()
    app._build_plugins_menu = Mock()
    app._reload_quillins_menu()
    bar = app.frame.GetMenuBar.return_value
    bar.Replace.assert_called_once_with(6, app._build_plugins_menu.return_value, "Plugins (&J)")
