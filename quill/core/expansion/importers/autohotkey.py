"""AutoHotkey hotstrings (``::btw::by the way`` lines in a ``.ahk`` script).

Format, from AutoHotkey's documentation:
https://www.autohotkey.com/docs/v2/Hotstrings.htm (and the v1 page,
https://www.autohotkey.com/docs/v1/Hotstrings.htm, which reads the same for
everything used here).

The script is **read, never run**: this is a line scanner over the text that
recognises hotstring definitions and nothing else. Hotkeys, functions and
other code are passed over without being interpreted.

Mapped: ``:options:abbreviation::replacement`` on one line and continuation
sections (``(`` ... ``)``, which AutoHotkey sends as text); options ``C``
(case-sensitive), ``C0``/``C1``, ``R`` and ``T`` (raw/text), ``*``, ``?`` and
``O`` (imported with a note, since Inkwell waits for an ending character and
always types it back); the escape sequences `` `n ``, `` `t ``, `` `; `` and
`` `` ``; in ordinary mode the keys ``{Enter}``, ``{Tab}``, ``{Space}``, the
braced literals ``{!}`` ``{+}`` ``{^}`` ``{#}`` ``{{}`` ``{}}``, a
trailing ``{Left n}`` (where the caret ends), and the other keys Inkwell
presses safely -- ``{Up}``, ``{Home}``, ``{Del}``, ``+{Tab}`` (Shift+Tab),
``^{End}`` (Ctrl+End) and so on -- as ``${key:...}``, which makes the entry
Quick Insert only. ``#Hotstring`` sets the default
options for the lines beneath it, and ``#IfWinActive ahk_exe x.exe`` /
``#HotIf WinActive("ahk_exe x.exe")`` scope entries to that program.

**Skipped, with the reason:** hotstrings that run code (the ``X`` option, an
empty replacement followed by code, a ``{`` function body), keys Inkwell does
not press (anything with Alt or the Windows key, function keys), modifier
symbols before a character, ``B0``, and window conditions Inkwell cannot
express. ``#Include`` is never followed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from quill.core.expansion.importers._text import decode_text, normalise_newlines
from quill.core.expansion.importers.model import (
    ImportedEntry,
    ImportReport,
    SkipKind,
    literal_notes,
    unsupported,
)

FORMAT_NAME = "AutoHotkey"

_HOTSTRING = re.compile(r"^:(?P<opts>[^:\s]*):(?P<abbr>.+?)::(?P<rest>.*)$")
_OPTION = re.compile(r"(SI|SP|SE|[*?BCKOPRSTXZ])(-?\d*)", re.IGNORECASE)
_EXE_IFWIN = re.compile(r"^#IfWin(?:Active|Exist)\s+ahk_exe\s+(\S+?)\s*$", re.IGNORECASE)
_EXE_HOTIF = re.compile(
    r"""^#HotIf\s+WinActive\(\s*["']ahk_exe\s+([^"']+?)["']\s*\)\s*$""", re.IGNORECASE
)
_ESCAPES = {"n": "\n", "t": "\t", "r": "", ";": ";", "`": "`", ":": ":", "{": "{", "}": "}"}
_BRACE_LITERALS = {"!": "!", "+": "+", "^": "^", "#": "#", "{": "{", "}": "}"}
_KEY = re.compile(r"\{([^{}\s]+|[{}])(?:\s+(\d+))?\}")

#: AutoHotkey's own spellings of keys, to the names Inkwell's keys use.
_AHK_KEYS = {"pgup": "Page Up", "pgdn": "Page Down", "bs": "Backspace", "esc": "Escape"}
_MODIFIER_SYMBOLS = {"+": "Shift", "^": "Ctrl"}


def _key_token(name: str, modifiers: list[str]) -> str | None:
    """``${key:Shift+Tab}`` for an AutoHotkey key, or None if Inkwell does not press it."""
    from quill.core.expansion.keys import KeySyntaxError, parse_key

    spelled = _AHK_KEYS.get(name.lower(), name)
    try:
        press = parse_key("+".join([*modifiers, spelled]))
    except KeySyntaxError:
        return None
    return "${key:" + press.spoken + "}"


def looks_like(text: str) -> bool:
    """Whether *text* has at least one hotstring definition."""
    return any(_HOTSTRING.match(line.strip()) for line in text.splitlines())


@dataclass(slots=True)
class _Options:
    immediate: bool = False
    inside_word: bool = False
    case: str = ""  # "", "C", "C1"
    raw: bool = False
    omit_end: bool = False
    no_backspace: bool = False
    runs_code: bool = False

    def copy(self) -> _Options:
        return _Options(
            self.immediate,
            self.inside_word,
            self.case,
            self.raw,
            self.omit_end,
            self.no_backspace,
            self.runs_code,
        )


def _apply_options(options: _Options, text: str) -> _Options:
    result = options.copy()
    for letter, digits in _OPTION.findall(text):
        off = digits == "0"
        letter = letter.upper()
        if letter == "*":
            result.immediate = not off
        elif letter == "?":
            result.inside_word = not off
        elif letter == "C":
            result.case = "" if off else ("C1" if digits == "1" else "C")
        elif letter in {"R", "T"}:
            result.raw = not off
        elif letter == "O":
            result.omit_end = not off
        elif letter == "B":
            result.no_backspace = off
        elif letter == "X":
            result.runs_code = True
    return result


def _strip_comment(text: str) -> str:
    """Drop a `` ;`` comment. An escaped `` `; `` never matches: its ``;`` follows a backtick."""
    found = re.search(r"[ 	];", text)
    return text if found is None else text[: found.start()]


def _unescape(text: str) -> str:
    out: list[str] = []
    index = 0
    while index < len(text):
        character = text[index]
        if character == "`" and index + 1 < len(text):
            out.append(_ESCAPES.get(text[index + 1], text[index + 1]))
            index += 2
            continue
        out.append(character)
        index += 1
    return "".join(out)


def _translate_send(text: str) -> tuple[str, str]:
    """``(inkwell_text, unsupported)`` for ordinary (non-raw) replacement text."""
    out: list[str] = []
    cursor_back = 0
    index = 0
    modifiers: list[str] = []
    while index < len(text):
        character = text[index]
        if character in _MODIFIER_SYMBOLS and text.startswith("{", index + 1):
            modifiers.append(_MODIFIER_SYMBOLS[character])
            index += 1
            continue
        if character in "!+^#":
            return "", "pressing keys with Ctrl, Alt, Shift or Windows"
        if modifiers and character != "{":
            return "", "pressing keys with Ctrl, Alt, Shift or Windows"
        if character == "}":
            return "", "an unmatched } (write {}} for a brace)"
        if character != "{":
            out.append(character)
            index += 1
            continue
        match = _KEY.match(text, index)
        if match is None:
            return "", "an unmatched { (write {{} for a brace)"
        name, count = match.group(1), int(match.group(2) or 1)
        index = match.end()
        lowered = name.lower()
        if modifiers:
            token = _key_token(name, modifiers)
            modifiers = []
            if token is None:
                return "", f"pressing the {name} key with Ctrl, Alt, Shift or Windows"
            out.append(token * min(count, 20))
        elif name in _BRACE_LITERALS:
            out.append(_BRACE_LITERALS[name] * count)
        elif lowered in {"enter", "return"}:
            out.append("\n" * count)
        elif lowered == "tab":
            out.append("\t" * count)
        elif lowered == "space":
            out.append(" " * count)
        elif lowered == "left" and index == len(text):
            cursor_back = count
        elif (token := _key_token(name, [])) is not None:
            out.append(token * min(count, 20))
        else:
            return "", f"pressing the {name} key"
    result = "".join(out)
    if cursor_back:
        if cursor_back > len(result):
            return "", "moving the caret before the text"
        split = len(result) - cursor_back
        result = result[:split] + "${cursor}" + result[split:]
    return result, ""


@dataclass(slots=True)
class _Scope:
    apps: tuple[str, ...] = ()
    #: A window condition Inkwell cannot express, quoted for the reason.
    unknown: str = ""


_DIRECTIVE = re.compile(r"^#(?:IfWin\w*|HotIf|If)(?:\s|$)", re.IGNORECASE)


def _scope_from(line: str) -> _Scope | None:
    """The new scope when *line* is a window-context directive, else ``None``."""
    if not _DIRECTIVE.match(line):
        return None
    if len(line.split()) == 1:
        return _Scope()
    for pattern in (_EXE_IFWIN, _EXE_HOTIF):
        found = pattern.match(line)
        if found:
            stem = found.group(1).strip().lower()
            stem = stem[: -len(".exe")] if stem.endswith(".exe") else stem
            return _Scope(apps=(stem,))
    return _Scope(unknown=line.strip())


def parse(data: bytes, *, source_name: str) -> ImportReport:
    """Every hotstring in one AutoHotkey script."""
    text, encoding_warning = decode_text(data, source_name)
    report = ImportReport(format_name=FORMAT_NAME, source_name=source_name)
    if encoding_warning:
        report.warn(encoding_warning)
    lines = normalise_newlines(text).split("\n")
    defaults = _Options()
    scope = _Scope()
    in_block_comment = False
    index = 0
    while index < len(lines):
        number = index + 1
        stripped = lines[index].strip()
        index += 1
        if in_block_comment:
            if stripped.startswith("*/") or stripped.endswith("*/"):
                in_block_comment = False
            continue
        if stripped.startswith("/*"):
            in_block_comment = not stripped.endswith("*/")
            continue
        if not stripped or stripped.startswith(";"):
            continue
        lowered = stripped.lower()
        if lowered.startswith("#include"):
            report.warn("This script includes other files. They were not read.")
            continue
        if lowered.startswith("#hotstring"):
            defaults = _apply_options(defaults, stripped[len("#hotstring") :])
            continue
        new_scope = _scope_from(stripped)
        if new_scope is not None:
            scope = new_scope
            continue
        found = _HOTSTRING.match(stripped)
        if found is None:
            continue
        index = _one_hotstring(report, lines, index, number, found, defaults, scope)
    return report


def _skip_code(lines: list[str], index: int) -> int:
    """Pass over a hotstring's code body; return the index after it."""
    depth = 0
    while index < len(lines):
        stripped = lines[index].strip()
        if depth == 0 and (_HOTSTRING.match(stripped) or stripped.endswith("::")):
            return index
        index += 1
        depth += stripped.count("{") - stripped.count("}")
        if depth <= 0 and stripped.lower() in {"return", "}"}:
            return index
    return index


def _continuation(lines: list[str], index: int) -> tuple[str, int] | None:
    """The text of a ``(`` ... ``)`` section starting at *index*, and the index after it."""
    while index < len(lines) and not lines[index].strip():
        index += 1
    if index >= len(lines) or not lines[index].strip().startswith("("):
        return None
    options = lines[index].strip()[1:].lower()
    ltrim = "ltrim" in options and "ltrim0" not in options
    body: list[str] = []
    index += 1
    while index < len(lines):
        line = lines[index]
        index += 1
        if line.strip().startswith(")"):
            break
        body.append(line.lstrip() if ltrim else line)
    return "\n".join(body), index


def _one_hotstring(
    report: ImportReport,
    lines: list[str],
    index: int,
    number: int,
    found: re.Match[str],
    defaults: _Options,
    scope: _Scope,
) -> int:
    ref = f"line {number}"
    options = _apply_options(defaults, found.group("opts"))
    trigger = found.group("abbr")
    rest = _strip_comment(found.group("rest")).strip()
    if options.runs_code:
        report.skip(ref, trigger, SkipKind.RUNS_CODE, "runs AutoHotkey code")
        return index
    raw = options.raw
    if rest == "" or rest == "{":
        section = _continuation(lines, index) if rest == "" else None
        if section is None:
            report.skip(ref, trigger, SkipKind.RUNS_CODE, "runs AutoHotkey code")
            return _skip_code(lines, index)
        body, index = section
        raw = True
    else:
        body = rest
    body = _unescape(body)
    notes = list(literal_notes(body))
    if not raw:
        body, problem = _translate_send(body)
        if problem:
            report.skip(ref, trigger, SkipKind.UNSUPPORTED, unsupported(problem))
            return index
    if scope.unknown:
        report.skip(
            ref, trigger, SkipKind.UNSUPPORTED, unsupported(f"the window condition {scope.unknown}")
        )
        return index
    if options.no_backspace:
        report.skip(
            ref, trigger, SkipKind.UNSUPPORTED, unsupported("keeping the typed abbreviation (B0)")
        )
        return index
    if options.immediate:
        notes.append("AutoHotkey expanded it without an ending character; Inkwell waits for one.")
    if options.inside_word:
        notes.append("AutoHotkey expanded it inside words; Inkwell expands whole words.")
    if options.omit_end:
        notes.append("AutoHotkey left out the ending character; Inkwell types it after the text.")
    if options.case == "C1":
        notes.append("AutoHotkey kept its own capitals; Inkwell follows the capitals you type.")
    report.add(
        ImportedEntry(
            trigger=trigger,
            expansion=body,
            source_ref=ref,
            case_sensitive=options.case == "C",
            apps=scope.apps,
            notes=tuple(notes),
        )
    )
    return index
