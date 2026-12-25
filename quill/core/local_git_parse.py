"""Pure text parsing for :mod:`quill.core.local_git`: status output and conflict markers.

No git call and no I/O here: ``local_git`` runs the command or the caller
reads the file, and this module turns the text into something a dialog can
walk. Kept apart so the engine stays under its size cap (GATE-11).
"""

from __future__ import annotations

from dataclasses import dataclass

#: Two-letter codes that mean "both sides touched this file" (unmerged).
CONFLICT_CODES = frozenset({"DD", "AU", "UD", "UA", "DU", "AA", "UU"})

_C_ESCAPES = {
    "a": 7,
    "b": 8,
    "t": 9,
    "n": 10,
    "v": 11,
    "f": 12,
    "r": 13,
    '"': 34,
    "\\": 92,
}


def _unquote_path(path: str) -> str:
    """Undo git's C-style quoting of a path (``"caf\\303\\251.md"`` -> ``café.md``).

    Without ``-z`` git quotes any path holding a space, a quote or a byte
    above 127, and the quoted form is not a name ``git add`` accepts (#2692).
    """
    if len(path) < 2 or not (path.startswith('"') and path.endswith('"')):
        return path
    body = path[1:-1]
    raw = bytearray()
    i = 0
    while i < len(body):
        char = body[i]
        if char != "\\" or i + 1 >= len(body):
            raw.extend(char.encode("utf-8"))
            i += 1
            continue
        nxt = body[i + 1]
        if nxt in "01234567":
            digits = body[i + 1 : i + 4]
            j = 0
            while j < len(digits) and digits[j] in "01234567":
                j += 1
            raw.append(int(digits[:j], 8) & 0xFF)
            i += 1 + j
            continue
        raw.append(_C_ESCAPES.get(nxt, ord(nxt) & 0xFF))
        i += 2
    return raw.decode("utf-8", errors="replace")


def status_entries(porcelain: str) -> list[tuple[str, str]]:
    """``(code, path)`` for each entry of ``git status --porcelain=v1`` output.

    Reads the ``-z`` form (NUL-separated, names verbatim, a rename's old name
    as its own following field) and, for a runner that answers in the line
    form, the quoted ``old -> new`` one.
    """
    entries: list[tuple[str, str]] = []
    if "\0" in porcelain:
        fields = porcelain.split("\0")
        i = 0
        while i < len(fields):
            entry = fields[i]
            i += 1
            if len(entry) < 4:
                continue
            code = entry[:2]
            if "R" in code or "C" in code:
                i += 1  # the name it was renamed or copied from
            entries.append((code, entry[3:]))
        return entries
    for line in porcelain.splitlines():
        if len(line) < 4:
            continue
        code = line[:2]
        path = line[3:].strip()
        if ("R" in code or "C" in code) and " -> " in path:
            path = path.split(" -> ", 1)[1]
        entries.append((code, _unquote_path(path)))
    return entries


@dataclass(frozen=True, slots=True)
class ConflictHunk:
    """One ``<<<<<<<``/``=======``/``>>>>>>>`` block in a conflicted file."""

    start_line: int  # 0-indexed line of the opening marker
    end_line: int  # 0-indexed line of the closing marker (inclusive)
    ours: tuple[str, ...]
    theirs: tuple[str, ...]
    ours_label: str = "yours"
    theirs_label: str = "theirs"
    #: The common ancestor's lines, present only in a diff3-style conflict
    #: (``|||||||``). Kept apart from ``ours`` so choosing "ours" never writes
    #: the ancestor's text into the file.
    base: tuple[str, ...] = ()


def _is_marker(line: str, marker: str) -> bool:
    """True when *line* is exactly a conflict marker, optionally with a label.

    Git writes seven marker characters and then nothing or a space and a
    label. A Markdown setext underline (``==========``) starts with the same
    seven characters and is ordinary text (#2692).
    """
    return line == marker or line.startswith(marker + " ")


def parse_conflict_hunks(text: str) -> list[ConflictHunk]:
    """Parse a conflicted file's raw text into structured hunks.

    Pure string parsing, no git call -- callers read the file themselves
    (it's already on disk, mid-conflict) and hand the text here. A block
    with no closing marker is not a hunk: it is left as ordinary text.
    """
    lines = text.splitlines()
    hunks: list[ConflictHunk] = []
    i = 0
    while i < len(lines):
        if not _is_marker(lines[i], "<<<<<<<"):
            i += 1
            continue
        start = i
        ours: list[str] = []
        base: list[str] = []
        theirs: list[str] = []
        section = ours
        closed = False
        j = i + 1
        while j < len(lines):
            line = lines[j]
            if section is ours and _is_marker(line, "|||||||"):
                section = base
            elif section is not theirs and line == "=======":
                section = theirs
            elif section is theirs and _is_marker(line, ">>>>>>>"):
                closed = True
                break
            elif _is_marker(line, "<<<<<<<"):
                break  # a new block opened before this one closed
            else:
                section.append(line)
            j += 1
        if not closed:
            i += 1
            continue
        hunks.append(
            ConflictHunk(
                start_line=start,
                end_line=j,
                ours=tuple(ours),
                theirs=tuple(theirs),
                ours_label=lines[start][len("<<<<<<<") :].strip() or "yours",
                theirs_label=lines[j][len(">>>>>>>") :].strip() or "theirs",
                base=tuple(base),
            )
        )
        i = j + 1
    return hunks
