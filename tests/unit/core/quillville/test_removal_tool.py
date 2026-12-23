"""The Emergency Removal Tool's copy: found, judged and started (wx-free)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from quill.core.quillville import removal_tool
from quill.platform.windows.authenticode import INVALID, UNSIGNED, VALID, SignatureCheck

_FAMILY = "Jeffrey Bishop"


def test_the_app_folder_copy_wins_over_a_checkout(tmp_path: Path) -> None:
    app = tmp_path / "QuillVille"
    repo = tmp_path / "repo"
    for folder in (app, repo):
        (folder / "tools").mkdir(parents=True)
        (folder / "tools" / removal_tool.TOOL_NAME).write_text("x", encoding="utf-8")
    assert removal_tool.find_tool([app], repo_root=repo) == app / "tools" / removal_tool.TOOL_NAME
    assert (
        removal_tool.find_tool([tmp_path / "elsewhere"], repo_root=repo)
        == repo / "tools" / removal_tool.TOOL_NAME
    )
    assert removal_tool.find_tool([tmp_path / "elsewhere"], repo_root=None) is None


def test_this_checkout_finds_its_source() -> None:
    found = removal_tool.find_tool([])
    assert found is not None and found.name == removal_tool.TOOL_NAME


@pytest.mark.parametrize(
    ("check", "dev", "runs"),
    [
        (SignatureCheck(VALID, signer=_FAMILY), False, True),
        (SignatureCheck(VALID, signer="jeffrey bishop"), False, True),
        (SignatureCheck(UNSIGNED), False, False),
        (SignatureCheck(UNSIGNED), True, True),  # a Dev build runs its own source
        (SignatureCheck(INVALID), False, False),  # tampered
        (SignatureCheck(INVALID), True, False),  # tampered, even in a Dev build
        (SignatureCheck(VALID, signer="Somebody Else"), False, False),
        (SignatureCheck("unavailable"), False, False),  # a check not made is no pass
    ],
)
def test_only_the_familys_signature_runs(check: SignatureCheck, dev: bool, runs: bool) -> None:
    problem = removal_tool.tool_problem(
        Path("x.ps1"), publisher=_FAMILY, dev_build=dev, verify=lambda _p: check
    )
    assert (problem == "") is runs


def test_the_argv_is_windows_powershell_by_full_path_under_remote_signed() -> None:
    exe = removal_tool.powershell_exe({"SystemRoot": r"D:\Win"})
    assert exe == str(
        Path(r"D:\Win") / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    )
    assert removal_tool.launch_argv(Path(r"C:\Q\tools\t.ps1"), powershell=exe) == [
        exe,
        "-NoProfile",
        "-ExecutionPolicy",
        "RemoteSigned",
        "-File",
        str(Path(r"C:\Q\tools\t.ps1")),
    ]


def test_start_tool_hands_the_argv_and_folder_to_the_starter(tmp_path: Path) -> None:
    seen: list[tuple[list[str], dict[str, Any]]] = []
    path = tmp_path / removal_tool.TOOL_NAME
    removal_tool.start_tool(
        path, start=lambda argv, **kw: seen.append((argv, kw)), powershell="ps.exe"
    )
    assert seen == [
        (
            ["ps.exe", "-NoProfile", "-ExecutionPolicy", "RemoteSigned", "-File", str(path)],
            {"cwd": str(tmp_path)},
        )
    ]


def test_start_console_safely_opens_a_new_console_with_no_pipes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.stability import safe_subprocess

    calls: list[tuple[list[str], dict[str, Any]]] = []
    monkeypatch.setattr(
        safe_subprocess.subprocess, "Popen", lambda args, **kw: calls.append((args, kw))
    )
    safe_subprocess.start_console_safely(["tool.exe", "a"], cwd=str(tmp_path))
    args, kwargs = calls[0]
    assert args == ["tool.exe", "a"]
    assert not {"stdin", "stdout", "stderr", "shell"} & set(kwargs)
    if hasattr(subprocess, "CREATE_NEW_CONSOLE"):
        assert kwargs["creationflags"] & subprocess.CREATE_NEW_CONSOLE
    with pytest.raises(ValueError):
        safe_subprocess.start_console_safely([])
    with pytest.raises(ValueError):
        safe_subprocess.start_console_safely(["tool.exe"], cwd=str(tmp_path / "missing"))
