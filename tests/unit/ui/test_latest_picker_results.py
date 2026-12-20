"""Latest results win for typed searches and engine selections."""

from types import SimpleNamespace as NS
from unittest.mock import Mock

from quill.ui import off_thread
from quill.ui.vault_dialogs import VaultFilterDialog
from quill.ui.voice_browser_dialog import VoiceBrowserDialog


def _queue(monkeypatch):
    queue = []

    def submit(work, done, **kwargs):
        def deliver():
            if kwargs["current"]() and kwargs["alive"]():
                done(work())

        queue.append(deliver)

    monkeypatch.setattr(off_thread, "run_off_thread", submit)
    return queue


def test_voice_provider_switch_rejects_old_result_and_retains_filter(monkeypatch):
    queue = _queue(monkeypatch)
    dlg = VoiceBrowserDialog.__new__(VoiceBrowserDialog)
    dlg._root = Mock()
    dlg._root.IsBeingDeleted.return_value = False
    dlg._current_engine_id = Mock(return_value="first")
    dlg._voices_for_engine = Mock(side_effect=lambda name: [NS(id=name)])
    dlg._voice_lb = Mock()
    dlg._filter_ctrl = Mock()
    dlg._filter_ctrl.GetValue.return_value = "Ada"
    dlg._current_voice_id_for = Mock(return_value="")
    dlg._apply_filter = Mock()
    dlg._update_settings_panel = Mock()
    dlg._displayed_voices = [NS(id="old")]
    dlg._on_voice_selected = Mock()
    dlg._download_btn = Mock()
    dlg._export_btn = Mock()
    dlg._set_default_btn = Mock()
    dlg._detail_lbl = Mock()
    dlg._on_engine_changed()
    dlg._current_engine_id.return_value = "next"
    dlg._on_engine_changed()
    assert not dlg._displayed_voices
    assert dlg.collect_result() is None
    dlg._voices_for_engine.assert_not_called()
    queue[1]()
    queue[0]()
    assert dlg._all_voices[0].id == "next"
    dlg._apply_filter.assert_called_with("Ada")


def test_vault_typing_debounces_and_cancels_queued_or_stale_counts(monkeypatch):
    queue = _queue(monkeypatch)
    timers = []

    def later(ms, callback):
        assert ms > 0
        timers.append(callback)
        return Mock()

    say = Mock()
    provider = Mock(side_effect=lambda q: [(q, q)])
    view = VaultFilterDialog(
        NS(CallLater=later), heading="Notes", prompt="Search", provider=provider, announce=say
    )
    view._dialog = Mock()
    view._dialog.IsBeingDeleted.return_value = False
    view._field = Mock()
    view._listbox = Mock()
    provider.reset_mock()
    for q in ["b", "be"]:
        view._field.GetValue.return_value = q
        view._refresh()
    provider.assert_not_called()
    assert not view.activate_index(0)
    timers[-1]()
    view._field.GetValue.return_value = "beta"
    view._refresh()
    timers[-1]()
    queue[1]()
    queue[0]()
    assert view.labels == ["beta"]
    say.assert_called_once_with("1 match")
    view._refresh()
    view.cancel_search()
    timers[-1]()
    assert len(queue) == 2
    view._refresh()
    timers[-1]()
    view.cancel_search()
    queue[-1]()
    say.assert_called_once_with("1 match")
