"""The engine command box, read and written by the platform's own rules -- wx-free.

A command a person types in Settings becomes the argument list QUILL launches,
and the saved list is shown back as text. Both directions follow the platform:
on Windows the Microsoft C runtime's rules, which are the ones the launched
program itself applies to its command line; elsewhere a POSIX shell line.

POSIX splitting on Windows treated every backslash in a path as an escape, so
a full path to the program lost its separators and the engine could never start
(#4689 row 15).
"""

from __future__ import annotations

import os
import shlex
import subprocess

__all__ = ["command_line_text", "split_command_line"]


def _windows_rules(windows: bool | None) -> bool:
    """Whether command lines follow Windows rules: the platform, unless a test says."""
    return os.name == "nt" if windows is None else windows


def _split_windows_command_line(text: str) -> list[str]:
    """Split *text* the way a Windows program splits its own command line.

    These are the Microsoft C runtime rules, which is what the engine itself
    applies to the line QUILL launches it with: a backslash is an ordinary
    character (so ``C:\\Tools\\node.exe`` survives) unless a run of them sits
    directly before a double quote, where each pair is one backslash and an odd
    one out makes the quote literal. Double quotes group; inside them ``""`` is
    one quote. Raises ``ValueError`` for a quote that never closes.
    """

    arguments: list[str] = []
    current: list[str] = []
    started = False
    quoted = False
    index = 0
    length = len(text)
    while index < length:
        char = text[index]
        if char == "\\":
            end = index
            while end < length and text[end] == "\\":
                end += 1
            run = end - index
            started = True
            if end < length and text[end] == '"':
                current.append("\\" * (run // 2))
                if run % 2:
                    current.append('"')
                else:
                    quoted = not quoted
                index = end + 1
            else:
                current.append("\\" * run)
                index = end
        elif char == '"':
            started = True
            if quoted and index + 1 < length and text[index + 1] == '"':
                current.append('"')
                index += 2
            else:
                quoted = not quoted
                index += 1
        elif char in " \t" and not quoted:
            if started:
                arguments.append("".join(current))
                current = []
                started = False
            index += 1
        else:
            current.append(char)
            started = True
            index += 1
    if quoted:
        raise ValueError("No closing quotation")
    if started:
        arguments.append("".join(current))
    return arguments


def split_command_line(text: str, *, windows: bool | None = None) -> tuple[str, ...]:
    """The command box's text as arguments, by this platform's own rules.

    On Windows a path is written with backslashes, and POSIX splitting treats
    each one as an escape: ``C:\\Tools\\node.exe`` came back as
    ``C:Toolsnode.exe`` and the engine could never start (#4689 row 15).
    Elsewhere the rules stay POSIX (:func:`shlex.split`).
    """

    cleaned = text.strip()
    if _windows_rules(windows):
        return tuple(_split_windows_command_line(cleaned))
    return tuple(shlex.split(cleaned))


def command_line_text(command: tuple[str, ...] | list[str], *, windows: bool | None = None) -> str:
    """*command* as text :func:`split_command_line` reads back to the same arguments.

    This is what the Settings field shows for a saved engine. Joining with
    spaces instead dropped the quotes round a path with a space in it, so
    opening Settings and pressing OK re-saved a different, broken command.
    """

    if _windows_rules(windows):
        return subprocess.list2cmdline(list(command))
    return shlex.join(list(command))
