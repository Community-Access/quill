"""Exercise only metadata lookup and a mocked timeout, never launch a tool."""

import subprocess
from unittest.mock import Mock

from quill.core import audio_enhance, external_tools
from quill.core.speech import ffmpeg
from quill.stability import safe_subprocess


def test_windows_probe_asks_for_an_explicit_supported_path(tmp_path, monkeypatch):
    folder = tmp_path / "Programs"
    tool = str(folder / "pandoc.exe")
    monkeypatch.setattr(external_tools.sys, "platform", "win32")
    monkeypatch.setenv("PATH", str(folder))
    monkeypatch.setattr(external_tools, "_bundled_tool_path", lambda _: None)
    monkeypatch.setattr(external_tools, "_managed_tool_path", lambda _: None)
    version = Mock(return_value="3.0")
    monkeypatch.setattr(external_tools, "_tool_version", version)
    lookup = Mock(return_value=tool)
    monkeypatch.setattr(external_tools.shutil, "which", lookup)
    result = external_tools.get_external_tool_status("pandoc")
    lookup.assert_called_once_with(tool)
    assert result.path == tool
    version.assert_called_once_with(folder / "pandoc.exe")


def test_timed_out_duration_probe_reports_unknown(monkeypatch):
    monkeypatch.setattr(ffmpeg, "find_ffprobe", lambda: "ffprobe")
    run = Mock(side_effect=subprocess.TimeoutExpired("ffprobe", 1))
    monkeypatch.setattr(safe_subprocess, "run_subprocess_safely", run)
    assert audio_enhance.probe_source_duration_ms("sample.mp3", timeout_seconds=1) == 0
    run.assert_called_once()
