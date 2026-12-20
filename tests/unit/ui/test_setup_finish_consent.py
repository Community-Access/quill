"""Navigate Setup without live settings writes or an actual data move."""

from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

from quill.ui import setup_wizard_pages as pages


@pytest.mark.parametrize("outcome", ["cancel", "finish", "failed"])
def test_only_successful_finish_commits_the_draft(outcome, monkeypatch, tmp_path):
    live = NS(
        keyboard_pack="Old",
        sound_enabled=True,
        sound_pack_path="",
        indent_tone_scale="old",
        unrelated="unchanged",
    )
    wizard = pages.SetupWizardDialog.__new__(pages.SetupWizardDialog)
    wizard._settings = live
    wizard._pending_overrides = {}
    wizard._current_idx = 0
    wizard._feature_manager = Mock()
    wizard.EndModal = Mock()
    wizard._show_page = lambda i: setattr(wizard, "_current_idx", i)
    wizard._announce = Mock()
    location = NS(_custom_radio=Mock(), _portable_radio=Mock(), _custom_path=str(tmp_path))
    location._custom_radio.GetValue.return_value = True
    location.collect = lambda settings, overrides: pages._DataLocationPage.collect(
        location, settings, overrides
    )
    sound = NS(collect=lambda settings, _pending: setattr(settings, "keyboard_pack", "New"))
    wizard._active = [sound, location, Mock()]
    request = Mock()
    monkeypatch.setattr(pages, "request_data_location_change", request)
    wizard._on_next(None)
    wizard._on_next(None)
    wizard._on_back(None)
    wizard._on_next(None)
    request.assert_not_called()
    assert live.keyboard_pack == "Old"
    live.unrelated = "changed while open"
    if outcome == "cancel":
        wizard._on_dismiss(None)
        request.assert_not_called()
        assert live.keyboard_pack == "Old"
    else:
        if outcome == "failed":
            request.side_effect = OSError("unavailable")
        wizard._on_finish(None)
        request.assert_called_once_with("custom", tmp_path)
        if outcome == "failed":
            wizard.EndModal.assert_not_called()
            wizard._announce.assert_called_once()
            assert live.keyboard_pack == "Old"
        else:
            wizard.EndModal.assert_called_once_with(pages.wx.ID_OK)
            assert live.keyboard_pack == "New"
    assert live.unrelated == "changed while open"
