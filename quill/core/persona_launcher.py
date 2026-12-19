"""Launch commands and shortcuts for Work Personas (#896).

``build_launch_argv`` is pure and platform-agnostic -- the thing under test.
``write_launch_shortcut`` is the one function that touches disk/COM, and it
degrades gracefully: a genuine Windows ``.lnk`` when ``comtypes`` and COM are
available, a plain ``.bat`` launcher otherwise. Either way a persona is
reachable without QUILL already running, which is the actual requirement --
the file format is an implementation detail.
"""

from __future__ import annotations

import shlex
import subprocess
import sys
from pathlib import Path

__all__ = ["build_launch_argv", "write_launch_shortcut"]


def build_launch_argv(persona_name: str) -> list[str]:
    """The argv that launches QUILL directly into *persona_name*.

    Frozen builds (``quill.exe``) run ``sys.executable`` directly; running
    from source needs ``-m quill`` so Python resolves the package.
    """
    from quill.core.app_command import is_generic_interpreter

    if getattr(sys, "frozen", False) and not is_generic_interpreter(sys.executable):
        return [sys.executable, "--persona", persona_name]
    return [sys.executable, "-m", "quill", "--persona", persona_name]


#: Characters a launcher file cannot carry safely: in a ``.bat`` ``%`` and ``!``
#: expand even inside quotes and ``"`` ends the quoting, and a line break would
#: start a new command. A persona can be imported or shared, so its name is
#: untrusted text that would otherwise run on double-click (#4704 Row 14).
_UNSAFE_NAME_CHARS = frozenset('"%!^')


def check_launchable_name(persona_name: str) -> None:
    """Raise ``ValueError`` when *persona_name* cannot go into a launcher safely."""
    bad = sorted({c for c in persona_name if c in _UNSAFE_NAME_CHARS or ord(c) < 32})
    if bad or not persona_name.strip():
        shown = " ".join(repr(c) for c in bad) or "an empty name"
        raise ValueError(
            f"A shortcut cannot be made for this persona name because it contains {shown}. "
            "Rename the persona and try again."
        )


def _bat_quote(part: str) -> str:
    """Quote one argument for a ``.bat`` line; the name was already checked."""
    return f'"{part}"'


def _write_bat_shortcut(persona_name: str, target_dir: Path) -> Path:
    check_launchable_name(persona_name)
    argv = build_launch_argv(persona_name)
    # Every part quoted, always: unquoted, a name such as ``A&calc`` ran calc.
    quoted = " ".join(_bat_quote(part) for part in argv)
    safe_name = "".join(c if c.isalnum() or c in " -_" else "_" for c in persona_name).strip()
    path = target_dir / f"QUILL - {safe_name}.bat"
    path.write_text(f'@echo off\r\nstart "" {quoted}\r\n', encoding="utf-8")
    return path


def _write_command_shortcut(persona_name: str, target_dir: Path) -> Path:
    """Write a macOS-launchable ``.command`` file for *persona_name* (#38).

    Finder runs ``.command`` files in Terminal (unlike ``.sh``, which opens
    in a text editor), so a double-click launches the persona -- but only
    when the file has a shell shebang and the executable bit set.
    """
    import os

    check_launchable_name(persona_name)
    argv = build_launch_argv(persona_name)
    # shlex.quote: inside double quotes ``$(...)`` and backticks still ran.
    quoted = " ".join(shlex.quote(part) for part in argv)
    safe_name = "".join(c if c.isalnum() or c in " -_" else "_" for c in persona_name).strip()
    path = target_dir / f"QUILL - {safe_name}.command"
    path.write_text(f"#!/bin/sh\nexec {quoted}\n", encoding="utf-8")
    os.chmod(path, 0o755)
    return path


def write_launch_shortcut(persona_name: str, target_dir: Path) -> Path:
    """Write a launcher for *persona_name* into *target_dir*, returning its path.

    On macOS a double-clickable ``.command`` shell script (Finder runs it in
    Terminal). On Windows, tries a real ``.lnk`` (via the ``WScript.Shell`` COM
    object, the standard way to build one); any failure -- not on Windows,
    ``comtypes`` missing, COM unavailable -- falls back to a ``.bat`` file that
    runs the exact same command. Never raises: a persona is always left with
    *some* double-clickable launcher -- except for a name that cannot be put
    in a launcher safely, which raises ``ValueError`` before anything is written.
    """
    check_launchable_name(persona_name)
    target_dir.mkdir(parents=True, exist_ok=True)
    if sys.platform == "darwin":
        return _write_command_shortcut(persona_name, target_dir)
    try:
        import comtypes.client  # type: ignore[import-untyped]

        argv = build_launch_argv(persona_name)
        safe_name = "".join(c if c.isalnum() or c in " -_" else "_" for c in persona_name).strip()
        lnk_path = target_dir / f"QUILL - {safe_name}.lnk"
        # ``dynamic=True`` keeps this on late-bound IDispatch, so comtypes never
        # generates a wrapper module for the WScript.Shell type library. That
        # means no generated-code cache to write (no need for the
        # ``comtypes_setup`` gen_dir redirect here) and nothing a frozen or
        # compiled build could fail to import at runtime.
        shell = comtypes.client.CreateObject("WScript.Shell", dynamic=True)
        shortcut = shell.CreateShortCut(str(lnk_path))
        shortcut.TargetPath = argv[0]
        shortcut.Arguments = subprocess.list2cmdline(argv[1:])
        shortcut.Description = f"Launch QUILL with the {persona_name} persona"
        shortcut.Save()
        return lnk_path
    except Exception:  # noqa: BLE001 - any COM/comtypes failure falls back to .bat
        return _write_bat_shortcut(persona_name, target_dir)
