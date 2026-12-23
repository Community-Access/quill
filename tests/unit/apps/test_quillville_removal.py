# ruff: noqa: F811 - the fixtures are imported from test_quillville_app.py
"""Tools > Emergency Removal in QuillVille, driven through the real frame.

The frame, its world and its harness are the ones ``test_quillville_app.py``
builds (a fake computer and network; modals answer Cancel unless told
otherwise). Nothing is started: the one subprocess call is
``subprocess.Popen`` inside :mod:`quill.stability.safe_subprocess`, replaced
here, so the test sees the exact argv and flags the real launch would use.
"""

from __future__ import annotations

import dataclasses
import subprocess
from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.quillville import removal_tool  # noqa: E402
from quill.platform.windows.authenticode import (  # noqa: E402
    INVALID,
    UNSIGNED,
    VALID,
    SignatureCheck,
)
from tests.unit.apps.test_quillville_app import (  # noqa: E402,F401 - fixtures
    harness,
    make_frame,
    world,
)


class _Popen:
    """Records what would have started."""

    calls: list[tuple[list[str], dict[str, Any]]] = []

    def __init__(self, args: list[str], **kwargs: Any) -> None:
        _Popen.calls.append((list(args), kwargs))


@pytest.fixture
def started(monkeypatch: pytest.MonkeyPatch) -> list[tuple[list[str], dict[str, Any]]]:
    from quill.stability import safe_subprocess

    _Popen.calls = []
    monkeypatch.setattr(safe_subprocess.subprocess, "Popen", _Popen)
    return _Popen.calls


@pytest.fixture
def tool(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    folder = tmp_path / "QuillVille" / "tools"
    folder.mkdir(parents=True)
    path = folder / removal_tool.TOOL_NAME
    path.write_text("# the tool\n", encoding="utf-8")
    monkeypatch.setattr(removal_tool, "find_tool", lambda *_a, **_k: path)
    return path


def _frame(make_frame: Any, world: Any, *, check: SignatureCheck, dev: bool = False) -> Any:
    frame = make_frame(world)
    services = frame._services
    services.action_env = dataclasses.replace(
        services.action_env, verify_signature=lambda _p: check
    )
    services.dev_build = lambda: dev
    frame.exits = []
    frame._exit_application = lambda: frame.exits.append(True)
    return frame


_SIGNED = SignatureCheck(VALID, signer="Jeffrey Bishop")


def test_cancel_starts_nothing_and_keeps_quillville_open(
    make_frame, world, harness, tool, started
) -> None:
    frame = _frame(make_frame, world, check=_SIGNED)
    frame.cmd_emergency_removal()  # the modal answers Cancel (Close)
    assert harness.modals == ["Emergency Removal"]
    assert started == []
    assert frame.exits == []
    assert harness.asked == []


def test_run_the_tool_starts_the_signed_copy_in_its_own_console_then_closes(
    make_frame, world, harness, tool, started
) -> None:
    frame = _frame(make_frame, world, check=_SIGNED)
    harness.modal_answers = [wx.ID_OK]
    frame.cmd_emergency_removal()
    assert len(started) == 1
    argv, kwargs = started[0]
    assert argv == [
        removal_tool.powershell_exe(),
        "-NoProfile",
        "-ExecutionPolicy",
        "RemoteSigned",
        "-File",
        str(tool),
    ]
    assert argv[0].lower().endswith(r"system32\windowspowershell\v1.0\powershell.exe")
    assert kwargs["cwd"] == str(tool.parent)
    assert "shell" not in kwargs  # an argv list, never a shell
    assert "stdout" not in kwargs and "stdin" not in kwargs  # the console is the person's
    if hasattr(subprocess, "CREATE_NEW_CONSOLE"):
        assert kwargs["creationflags"] & subprocess.CREATE_NEW_CONSOLE
    assert frame.exits == [True]
    assert harness.asked == []  # nothing extra said or asked (GATE-13)


@pytest.mark.parametrize(
    "check",
    [
        SignatureCheck(INVALID, detail="WinVerifyTrust 0x80096010"),  # a tampered copy
        SignatureCheck(UNSIGNED),
        SignatureCheck(VALID, signer="Somebody Else"),
    ],
    ids=["tampered", "unsigned", "another-signer"],
)
def test_a_copy_not_signed_by_the_family_is_refused_in_one_sentence(
    make_frame, world, harness, tool, started, check
) -> None:
    frame = _frame(make_frame, world, check=check)
    assert frame.run_removal_tool() is False
    assert started == []
    assert frame.exits == []
    assert harness.asked == [("Emergency Removal", removal_tool.REFUSED_SENTENCE)]


def test_a_dev_build_may_run_an_unsigned_copy_but_never_a_tampered_one(
    make_frame, world, harness, tool, started
) -> None:
    frame = _frame(make_frame, world, check=SignatureCheck(UNSIGNED), dev=True)
    assert frame.run_removal_tool() is True
    assert len(started) == 1
    frame = _frame(make_frame, world, check=SignatureCheck(INVALID), dev=True)
    assert frame.run_removal_tool() is False
    assert len(started) == 1


def test_a_missing_copy_says_so_and_starts_nothing(
    make_frame, world, harness, started, monkeypatch
) -> None:
    monkeypatch.setattr(removal_tool, "find_tool", lambda *_a, **_k: None)
    frame = _frame(make_frame, world, check=_SIGNED)
    assert frame.run_removal_tool() is False
    assert started == []
    assert harness.asked and "not in this copy of QuillVille" in harness.asked[0][1]


def test_a_launch_that_fails_says_so_and_keeps_quillville_open(
    make_frame, world, harness, tool, monkeypatch
) -> None:
    from quill.stability import safe_subprocess

    def fail(*_a: Any, **_k: Any) -> None:
        raise OSError("no PowerShell")

    monkeypatch.setattr(safe_subprocess.subprocess, "Popen", fail)
    frame = _frame(make_frame, world, check=_SIGNED)
    assert frame.run_removal_tool() is False
    assert frame.exits == []
    assert "could not be started" in harness.asked[0][1]


def test_read_the_guide_opens_the_site_and_leaves_the_window_open(make_frame, world) -> None:
    frame = _frame(make_frame, world, check=_SIGNED)
    frame.open_removal_guide()
    assert world.opened == [removal_tool.GUIDE_URL]
    assert removal_tool.GUIDE_URL.endswith("/docs/emergency-removal.html")


def test_the_window_explains_first_and_its_buttons_keep_the_contract(make_frame, world) -> None:
    from quill.apps.quillville_removal import EMERGENCY_REMOVAL_TEXT, EmergencyRemovalDialog

    frame = make_frame(world)
    opened: list[bool] = []
    dialog = EmergencyRemovalDialog(frame.frame, open_guide=lambda: opened.append(True))
    try:
        assert dialog.GetTitle() == "Emergency Removal"
        assert dialog.box.GetValue() == EMERGENCY_REMOVAL_TEXT
        assert dialog.box.HasFlag(wx.TE_READONLY) and dialog.box.HasFlag(wx.TE_MULTILINE)
        assert dialog.box.GetHelpText()
        assert "closes QuillVille" in EMERGENCY_REMOVAL_TEXT
        labels = {
            child.GetId(): child.GetLabel()
            for child in dialog.GetChildren()
            if isinstance(child, wx.Button)
        }
        assert labels[wx.ID_OK] == "&Run the Tool"
        assert labels[wx.ID_CANCEL] == "Close"  # no access key (GATE-14)
        assert "Read the &Guide" in labels.values()
        dialog.guide_button.Command(wx.CommandEvent(wx.wxEVT_BUTTON, dialog.guide_button.GetId()))
        assert opened == [True]
    finally:
        dialog.Destroy()


def test_tools_menu_has_emergency_removal_on_its_key(make_frame, world) -> None:
    frame = make_frame(world)
    bar = frame.frame.GetMenuBar()
    tools = bar.GetMenu(bar.FindMenu("Tools"))
    labels = [item.GetItemLabel() for item in tools.GetMenuItems()]
    assert "&Emergency Removal...\tCtrl+Shift+X" in labels


def test_check_the_family_points_to_emergency_removal(make_frame, world, harness) -> None:
    frame = make_frame(world)
    shown: list[str] = []
    frame.show_text_report = lambda _title, intro, _text, **_k: shown.append(intro)
    frame.cmd_check_family()
    assert "Tools, Emergency Removal" in shown[0]
