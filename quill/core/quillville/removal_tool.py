"""Tools > Emergency Removal: the family's removal tool, found, checked and started.

The QUILL Emergency Removal Tool (``tools/QuillRemovalTool.ps1``, user guide
``docs/emergency-removal.md``) finds every QUILL product on the computer,
installed or portable, and removes the ones the person chooses. QuillVille
ships an Authenticode-signed copy beside its own program
(``<QuillVille folder>\\tools\\QuillRemovalTool.ps1``; the build stages the
signed site copy, ``docs/site/tools/QuillRemovalTool.ps1``), and this module is
everything about it that is not a window:

* :func:`find_tool` -- where the copy is: the app's own folder
  (:func:`quill.core.app_folders.app_folders`), else, in a checkout, the
  source in ``tools/``;
* :func:`tool_problem` -- whether it may run: Windows' own answer about its
  signature (:mod:`quill.platform.windows.authenticode`), judged by the same
  rule as every downloaded installer
  (:func:`quill.core.updater.signature_policy.signature_problem`): signed by
  the family's publisher, or, in a development build only, unsigned. A
  signature that is broken (a tampered copy) or someone else's never runs;
* :func:`launch_argv` -- Windows PowerShell 5.1 by its full path (never
  whatever ``powershell`` is first on PATH), ``-NoProfile -ExecutionPolicy
  RemoteSigned -File <copy>``. RemoteSigned asks for a signature only of a
  script that came from the internet, so the installed copy runs as it is and
  a copy unpacked from a downloaded zip runs because it is signed;
* :func:`start_tool` -- started in a console window of its own, through
  :func:`quill.stability.safe_subprocess.start_console_safely` (argv, no
  shell), because the tool asks its questions there.

wx-free and strict-typed.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from quill.core.http_client import PROJECT_URL

if TYPE_CHECKING:
    from quill.core.updater.signature_policy import Verifier

__all__ = [
    "GUIDE_URL",
    "REFUSED_SENTENCE",
    "TOOL_NAME",
    "find_tool",
    "launch_argv",
    "powershell_exe",
    "start_tool",
    "tool_problem",
]

TOOL_NAME = "QuillRemovalTool.ps1"

#: The tool's user guide on the family's site (``docs/emergency-removal.md``).
GUIDE_URL = f"{PROJECT_URL}/docs/emergency-removal.html"

#: The one sentence a copy that may not run says.
REFUSED_SENTENCE = (
    "The Emergency Removal Tool was not started: its copy is not signed by the "
    "QUILL family, so it may have been changed. Nothing on your computer was changed."
)

_REPO_ROOT = Path(__file__).resolve().parents[3]


def find_tool(
    folders: Sequence[Path] | None = None,
    *,
    repo_root: Path | None = _REPO_ROOT,
    is_file: Callable[[Path], bool] = Path.is_file,
) -> Path | None:
    """The copy to run: ``tools\\`` in the app's own folder, else a checkout's source."""
    if folders is None:
        from quill.core.app_folders import app_folders

        folders = app_folders()
    candidates = [Path(folder) / "tools" / TOOL_NAME for folder in folders]
    if repo_root is not None:
        candidates.append(repo_root / "tools" / TOOL_NAME)
    for candidate in candidates:
        try:
            if is_file(candidate):
                return candidate
        except OSError:
            continue
    return None


def tool_problem(
    path: Path,
    *,
    publisher: str,
    dev_build: bool,
    verify: Verifier | None = None,
) -> str:
    """Why the copy at *path* may not run; "" when it may.

    A development build may run an unsigned copy (its source, in a checkout),
    as a Dev build of any app runs its unsigned downloads; a broken signature
    or another signer is refused in every build.
    """
    from quill.core.updater.signature_policy import default_verify, signature_problem

    check = (verify or default_verify)(path)
    return signature_problem(check, publisher, prerelease=dev_build)


def powershell_exe(environ: Mapping[str, str] | None = None) -> str:
    """Windows PowerShell 5.1, which every Windows 10 and 11 has, by its full path."""
    env = os.environ if environ is None else environ
    root = env.get("SystemRoot") or env.get("SYSTEMROOT") or r"C:\Windows"
    return str(Path(root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe")


def launch_argv(path: Path, *, powershell: str | None = None) -> list[str]:
    """The argv that runs the tool at *path* in its own console."""
    return [
        powershell or powershell_exe(),
        "-NoProfile",
        "-ExecutionPolicy",
        "RemoteSigned",
        "-File",
        str(path),
    ]


def start_tool(
    path: Path,
    *,
    start: Callable[..., object] | None = None,
    powershell: str | None = None,
) -> None:
    """Start the tool at *path* in a console window of its own. Raises OSError."""
    if start is None:
        from quill.stability.safe_subprocess import start_console_safely

        start = start_console_safely
    start(launch_argv(path, powershell=powershell), cwd=str(path.parent))
