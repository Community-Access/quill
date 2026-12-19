"""Fake Windows trust results at the actual Ollama launch boundary."""

import subprocess
from unittest.mock import Mock, patch

import pytest

from quill.core.ai import local_setup


def test_installer_cannot_start_without_positive_windows_trust(tmp_path):
    candidate = tmp_path / "OllamaSetup.exe"
    candidate.write_bytes(b"ordinary fixture")
    with (
        patch.object(local_setup.subprocess, "Popen") as start,
        patch(
            "quill.platform.windows.ollama_trust._verified",
            side_effect=OSError("trust service unavailable"),
        ),
    ):
        with pytest.raises(OSError, match="verify"):
            local_setup.launch_ollama_installer(candidate)
        start.assert_not_called()


def test_only_windows_verified_ollama_identity_matches(tmp_path):
    import json

    from quill.platform.windows import ollama_trust as trust

    path = tmp_path / "download with spaces.exe"
    correct = dict(
        status="Valid",
        type="Authenticode",
        name="Ollama Inc.",
        subject="CN=Ollama Inc., O=Ollama Inc., C=CA, SERIALNUMBER=2713355",
    )
    with patch.object(trust, "run_subprocess_safely") as run:
        for change in (
            {"status": "NotSigned"},
            {"type": "Catalog"},
            {"name": "Other"},
            {"subject": "O=Other, C=CA, SERIALNUMBER=2713355"},
        ):
            run.return_value = subprocess.CompletedProcess([], 0, json.dumps({**correct, **change}))
            assert not trust._verified(path, tmp_path)
        run.return_value = subprocess.CompletedProcess([], 0, json.dumps(correct))
        assert trust._verified(path, tmp_path)
        assert str(path) not in run.call_args.args[0][-1]
        assert run.call_args.kwargs["env"]["QUILL_INSTALLER_PATH"] == str(path)
        run.return_value = subprocess.CompletedProcess([], 1, json.dumps(correct))
        assert not trust._verified(path, tmp_path)


def test_launch_holds_the_checked_file_until_process_creation(tmp_path, monkeypatch):
    import sys

    monkeypatch.setattr(sys, "platform", "win32")

    from quill.platform.windows import ollama_trust as trust

    candidate = tmp_path / "fixture.exe"
    candidate.write_bytes(b"test")
    handle = Mock()
    monkeypatch.setitem(sys.modules, "win32api", Mock(GetSystemDirectory=lambda: str(tmp_path)))
    monkeypatch.setitem(sys.modules, "win32con", Mock())
    monkeypatch.setitem(sys.modules, "win32file", Mock(CreateFile=Mock(return_value=handle)))
    with (
        patch.object(local_setup.subprocess, "Popen") as start,
        patch.object(trust, "_verified") as verify,
    ):
        verify.return_value = False
        with pytest.raises(OSError, match="verify"):
            local_setup.launch_ollama_installer(candidate)
        start.assert_not_called()
        handle.Close.assert_called_once()
        handle.reset_mock()
        verify.return_value = True
        start.side_effect = lambda argv: handle.Close.assert_not_called()
        local_setup.launch_ollama_installer(candidate)
        start.assert_called_once_with([str(candidate.resolve())])
        handle.Close.assert_called_once()


def test_wizard_reports_verification_failure_and_offers_retry(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from quill.ui import local_ai_wizard as ui

    wizard = Mock(_busy=False)
    wizard._alive.return_value = True
    wizard._on_install_failed = lambda message: ui.LocalAISetupWizard._on_install_failed(
        wizard, message
    )
    monkeypatch.setattr(
        ui.threading, "Thread", lambda target, daemon: SimpleNamespace(start=target)
    )
    monkeypatch.setattr(ui.wx, "CallAfter", lambda callback, *args: callback(*args))
    monkeypatch.setattr(
        local_setup, "download_ollama_installer", lambda **kwargs: tmp_path / "missing.exe"
    )
    with patch.object(local_setup.subprocess, "Popen") as start:
        ui.LocalAISetupWizard._download_and_install(wizard)
        start.assert_not_called()
    assert "verify" in wizard._set_status.call_args.args[0]
    wizard._install_btn.Enable.assert_called_with(True)
    wizard._on_installer_started.assert_not_called()
    assert not wizard._busy
