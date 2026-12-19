"""Exercise the setup handlers with an offline download and synthetic controls."""

from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from quill.ui import local_ai_wizard as ui
from tests.wx_session import patch_call_after


@pytest.mark.parametrize("phase", ["download", "verification", "success"])
def test_only_a_live_setup_can_start_the_verified_installer(tmp_path, monkeypatch, phase):
    wizard = ui.LocalAISetupWizard.__new__(ui.LocalAISetupWizard)
    wizard.dialog = Mock()
    wizard._closing = wizard._busy = False
    wizard._install_btn = Mock()
    wizard._set_status = Mock()
    wizard._on_installer_started = Mock()
    patch_call_after(monkeypatch)
    monkeypatch.setattr(
        ui.threading, "Thread", lambda target, daemon: SimpleNamespace(start=target)
    )
    candidate = tmp_path / "synthetic.exe"
    candidate.write_bytes(b"fixture")
    seen = []

    def download(**options):
        if phase == "download":
            wizard.close()
            if "should_cancel" in options:
                seen.append(options["should_cancel"]())
        return candidate

    @contextmanager
    def verify(path):
        if phase == "verification":
            wizard.close()
        yield path

    monkeypatch.setattr(ui.ls, "download_ollama_installer", download)
    monkeypatch.setattr(ui.ls, "verified_installer", verify)
    with patch.object(ui.ls.subprocess, "Popen") as start:
        wizard._download_and_install()
        assert start.call_count == int(phase == "success")
        assert wizard._on_installer_started.call_count == int(phase == "success")
        if phase == "download":
            assert seen == [True]
        if phase != "success":
            assert not wizard._alive()


@pytest.mark.parametrize("focused", ["check", "disabled", "outside"])
def test_render_restores_only_a_replaced_control(monkeypatch, focused):
    wizard = ui.LocalAISetupWizard.__new__(ui.LocalAISetupWizard)
    wizard._status_snapshot = SimpleNamespace(
        headline="Step", next_step="Continue", can_install=False, can_pull=False, can_finish=False
    )
    wizard.dialog = wizard._body = Mock()
    wizard._body_sizer = Mock()
    wizard._install_btn, wizard._check_btn = Mock(), Mock()
    active = {"disabled": wizard._install_btn, "check": wizard._check_btn, "outside": Mock()}[
        focused
    ]
    wizard._body_sizer.GetChildren.return_value = [
        Mock(GetWindow=Mock(return_value=c)) for c in (wizard._install_btn, wizard._check_btn)
    ]
    wizard._fit = SimpleNamespace(summary="Ready")
    wizard._add_text = Mock()
    wizard._heading = Mock()
    wizard._busy = False
    wizard._last_banner = ""
    monkeypatch.setattr(ui.wx, "Window", SimpleNamespace(FindFocus=lambda: active))
    install, check = Mock(), Mock()
    install.IsEnabled.return_value = False
    monkeypatch.setattr(ui.wx, "Button", Mock(side_effect=[install, check]))
    wizard._render()
    assert check.SetFocus.call_count == int(focused != "outside")
    install.SetFocus.assert_not_called()
