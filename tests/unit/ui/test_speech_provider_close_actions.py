"""Exercise the dialog's command and native-close handlers with synthetic fields."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.ui import speech_providers_dialog as page


@pytest.mark.parametrize("route", ["button", "window"])
@pytest.mark.parametrize("choice", ["YES", "NO", "CANCEL", "failed-save"])
def test_close_actions_use_the_same_decision(monkeypatch, route, choice):
    ask = Mock(return_value=getattr(page.wx, "YES" if choice == "failed-save" else choice))
    monkeypatch.setattr(page, "show_message_box", ask)
    host = SimpleNamespace(
        _dirty=True,
        _provider=Mock(return_value=SimpleNamespace(name="Fake provider")),
        EndModal=Mock(),
        IsModal=Mock(return_value=True),
    )

    def save():
        if choice == "failed-save":
            return False
        host._dirty = False
        return True

    host._save_now = Mock(side_effect=save)
    host._settle_unsaved = lambda: page.SpeechProvidersDialog._settle_unsaved(host)
    event = Mock()
    event.CanVeto.return_value = True

    if route == "button":
        page.SpeechProvidersDialog._on_close(host, event)
    else:
        page.SpeechProvidersDialog._on_window_close(host, event)
    assert ask.call_args.args[0] == "Save your changes to Fake provider?"
    assert ask.call_count == 1
    assert host._save_now.call_count == int(choice in {"YES", "failed-save"})
    stayed = choice in {"CANCEL", "failed-save"}
    assert host._dirty == stayed
    assert event.Skip.call_count == int(route == "button" and not stayed)
    assert event.Veto.call_count == int(route == "window" and stayed)
    if route == "window" and not stayed:
        host.EndModal.assert_called_once_with(page.wx.ID_CANCEL)
    else:
        host.EndModal.assert_not_called()
