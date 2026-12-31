"""JAWS application settings that might make braille read a RichEdit box.

JAWS draws braille for a RichEdit control from its off-screen model unless an
application configuration file says otherwise: ``Default.JCF`` ships
``UseScreenModelForBrailleInRichEdits=1``. In the first round of testing
(JAWS 2027, Mantis Q40) every RichEdit box showed a cursor on a blank line,
while plain edit boxes were perfect.

This module writes a settings file for this tool's own executable, in one of
two variants, so a tester can compare the RichEdit steps with and without it:

- Setting A: the braille lines JAWS ships for WordPad. Tested on 2026-12-06:
  RichEdit stayed blank and panning stopped helping, so JAWS read the file but
  it did not fix the problem.
- Setting B: a ``[WindowClasses]`` line telling JAWS that RICHEDIT50W is a
  multi-line edit box. ``Default.JCF`` says that for the older RichEdit
  classes (RichEdit20A, RichEdit20WPT, RICHEDIT60W) but not for RICHEDIT50W,
  the class wxPython creates.
- Setting C (version 1.4): a JAWS script, not a settings line. In a rich edit
  box it builds the braille line itself from the line JAWS already speaks
  correctly, and refreshes braille whenever an arrow key moves the caret. The
  script source is written next to the settings and compiled with the
  tester's own JAWS script compiler (scompile.exe); the report says whether
  that compile worked.

It only ever touches a file it wrote itself, in the tester's own JAWS settings
folder.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

MARKER = "; Written by the QUILL Braille and Speech Probe. Safe to delete."

CONTENT_A = "\n".join([
    MARKER,
    "; Setting A: the same braille settings JAWS ships for WordPad.",
    "[Braille]",
    "UseOSM=2",
    "UseScreenModelForBrailleInRichEdits=0",
    "SimulateSpatialLayoutWhenNoOSM=1",
    "",
    "[RichEdit and Edit Control Options]",
    "UseOSM=0",
    "",
])

CONTENT_B = "\n".join([
    MARKER,
    "; Setting B: treat RICHEDIT50W as a multi-line edit box, as Default.JCF",
    "; already does for the older RichEdit classes.",
    "[WindowClasses]",
    "RICHEDIT50W=MultilineEdit",
    "",
])

SCRIPT_C = "\n".join([
    "; Written by the QUILL Braille and Speech Probe. Safe to delete.",
    "; Setting C: braille the caret line of a rich edit box from the text",
    "; JAWS speaks, because JAWS shows these boxes blank on a display.",
    'include "HjConst.jsh"',
    "",
    "int function QuillIsRichEdit (handle hWnd)",
    "var string sClass",
    "let sClass = StringLower (GetWindowClass (hWnd))",
    'return StringContains (sClass, "richedit")',
    "EndFunction",
    "",
    "int function BrailleBuildLine ()",
    "var string sLine",
    "if !QuillIsRichEdit (GetFocus ()) then",
    "\treturn BrailleBuildLine ()",
    "EndIf",
    "let sLine = GetLine ()",
    'if sLine == "" then',
    '\tlet sLine = " "',
    "EndIf",
    "; The caret's screen position lets JAWS put the braille cursor",
    "; and route the cursor keys within the line.",
    "BrailleAddString (sLine, GetCursorCol (), GetCursorRow (), 0)",
    "return true",
    "EndFunction",
    "",
    "void function SayLineUnit (int unitMovement, optional int bMoved)",
    "SayLineUnit (unitMovement, bMoved)",
    "if QuillIsRichEdit (GetFocus ()) then",
    "\tBrailleRefresh ()",
    "EndIf",
    "EndFunction",
    "",
])

LEAVE = "Leave JAWS as it is"
INSTALL_B = "Install setting B: treat rich edit boxes as edit boxes"
INSTALL_A = "Install setting A: WordPad's braille settings (already tested)"
INSTALL_C = "Install setting C: a JAWS script that brailles rich edit boxes"
REMOVE = "Remove the JAWS braille setting for this tool"
CHOICES = [LEAVE, INSTALL_C, INSTALL_B, INSTALL_A, REMOVE]
_CONTENT = {INSTALL_A: CONTENT_A, INSTALL_B: CONTENT_B}


def app_name() -> str | None:
    """The name JAWS files this program's settings under, or None from source.

    JAWS names an application's settings after its executable. Run from
    source that executable is Python itself, and a setting written for it
    would apply to every Python program, so nothing is offered there.
    """
    if not getattr(sys, "frozen", False):
        return None
    return Path(sys.executable).stem


def folders() -> list[Path]:
    """Every per-user JAWS settings folder on this computer, newest first."""
    base = Path(os.environ.get("APPDATA", "")) / "Freedom Scientific" / "JAWS"
    found: list[Path] = []
    if not base.is_dir():
        return found
    for version in sorted(base.iterdir(), reverse=True):
        settings = version / "Settings"
        if not settings.is_dir():
            continue
        for language in sorted(settings.iterdir()):
            if language.is_dir() and len(language.name) == 3:
                found.append(language)
    return found


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _ours(path: Path) -> bool:
    return _read(path).startswith(MARKER)


def _variant(path: Path) -> str:
    text = _read(path)
    if not text.startswith(MARKER):
        return "a file this tool did not write"
    return "setting B" if "[WindowClasses]" in text else "setting A"


def state() -> str:
    """One line for the report: where the setting is, which one, or why it cannot be."""
    name = app_name()
    if name is None:
        return "not available when run from source"
    places = folders()
    if not places:
        return "no JAWS settings folder found"
    scripts = [p for p in places if _ours(p / f"{name}.jss")]
    compiled = [p for p in scripts if (p / f"{name}.jsb").is_file()]
    script_note = ""
    if scripts:
        script_note = (
            f"; setting C script in {len(scripts)} folder(s), compiled in {len(compiled)}"
        )
    present = [p for p in places if (p / f"{name}.jcf").is_file()]
    if not present and scripts:
        return "on, setting C" + script_note
    if not present:
        return f"off ({name}.jcf is in none of {len(places)} JAWS settings folder(s))"
    kinds = {_variant(p / f"{name}.jcf") for p in present}
    where = ", ".join(
        f"{p.parent.parent.name}/{p.name}: {_variant(p / f'{name}.jcf')}" for p in present
    )
    kind = kinds.pop() if len(kinds) == 1 else "mixed"
    return f"on, {kind} ({name}.jcf in {where}){script_note}"


def _compiler(folder: Path) -> Path | None:
    """scompile.exe of the JAWS version that owns *folder* (e.g. .../2027/Settings/enu)."""
    version = folder.parent.parent.name
    for root in (os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", "")):
        candidate = Path(root) / "Freedom Scientific" / "JAWS" / version / "scompile.exe"
        if root and candidate.is_file():
            return candidate
    return None


def _install_script(folder: Path, name: str) -> str:
    source = folder / f"{name}.jss"
    if source.is_file() and not _ours(source):
        return "left alone, a script of yours is already there"
    # Setting C is tested alone: drop this tool's own settings file and any
    # script it compiled before.
    jcf = folder / f"{name}.jcf"
    if _ours(jcf):
        jcf.unlink()
    old = folder / f"{name}.jsb"
    if old.is_file() and _ours(source):
        old.unlink()
    source.write_text(SCRIPT_C, encoding="ascii", newline="\r\n")
    compiler = _compiler(folder)
    if compiler is None:
        return "script written, but no JAWS script compiler was found, so it is not active"
    try:
        done = subprocess.run(
            [str(compiler), source.name],
            cwd=folder, capture_output=True, text=True, timeout=60,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )  # fmt: skip
    except (OSError, subprocess.SubprocessError) as exc:
        return f"compile failed to start: {exc}"
    output = " ".join((done.stdout + " " + done.stderr).split())[:400]
    if (folder / f"{name}.jsb").is_file():
        return "script compiled"
    return f"compile failed (exit {done.returncode}): {output}"


def _remove_script(folder: Path, name: str) -> bool:
    source = folder / f"{name}.jss"
    if not _ours(source):
        return False
    for path in (source, folder / f"{name}.jsb"):
        if path.is_file():
            path.unlink()
    return True


def apply(choice: str) -> tuple[bool, str]:
    """Carry out *choice*. Returns (changed, what happened)."""
    name = app_name()
    if choice == LEAVE or name is None:
        return False, state()
    changed = False
    notes: list[str] = []
    for folder in folders():
        target = folder / f"{name}.jcf"
        label = f"{folder.parent.parent.name}/{folder.name}"
        try:
            if choice == INSTALL_C:
                notes.append(f"{label}: {_install_script(folder, name)}")
                changed = True
                continue
            if choice in _CONTENT and _remove_script(folder, name):
                changed = True
            if choice in _CONTENT:
                content = _CONTENT[choice]
                if target.is_file() and not _ours(target):
                    notes.append(f"{label}: left alone, a file of yours is already there")
                elif not target.is_file() or _read(target).replace("\r\n", "\n") != content:
                    target.write_text(content, encoding="utf-8", newline="\r\n")
                    changed = True
            if choice == REMOVE and _remove_script(folder, name):
                changed = True
            if choice == REMOVE and target.is_file():
                if _ours(target):
                    target.unlink()
                    changed = True
                else:
                    notes.append(f"{label}: left alone, the file there is not this tool's")
        except OSError as exc:
            notes.append(f"{label}: failed, {exc}")
    return changed, "; ".join([state(), *notes])
