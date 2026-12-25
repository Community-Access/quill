"""Paths and web links in an AI reply: what each one is, and what may be done with it (#2533).

An AI reply names files and links, and a reader will press Enter on them. A
model can be made to write any path it likes -- by a web page it was asked to
summarise, by a document, by a pasted error message -- so a path in a reply is
text from a stranger. A blind reader cannot glance at ``invoice.pdf.exe`` and
see the second extension. So nothing in a reply ever acts by itself, and what
is offered depends on what the thing **is**:

* a **document** or a **folder**: Open, Open Folder, Copy;
* a **program**, a **script** or a **shortcut**: Open Folder and Copy only, and
  Open says why. "Open" in QUILL means *open in the editor as text*, which runs
  nothing; these are refused anyway, because the name on the button is Open
  and a listener should never have to wonder which kind of open it is;
* a path on the **network**: listed without being looked at -- listing never
  touches a network path, so a reply cannot make the computer contact a server
  merely by being read -- and looked at only when the person asks to open it;
* a path that is **missing**, or **not an ordinary path** (a device name, an
  alternate data stream, hidden direction characters in the name, a relative
  path that climbs out of its folder): Copy only;
* a **web link**: ``http`` and ``https`` only, never an address that names this
  computer or a home network (:mod:`quill.core.net_public`), and only after a
  question that shows the whole address.

**Checked again at the moment of use.** A list is built when the window opens;
the file can be replaced before the button is pressed. :func:`recheck`
classifies the target afresh -- following links to the real file, and reading
its first two bytes, so a program renamed ``notes.txt`` is still a program --
and the action goes ahead only if the fresh answer still allows it.

The idea of offering Open, Open Folder and Copy for paths in a reply, and of
refusing programs, comes from Kelly Ford's The Chat Place (MIT, TheIdeaPlace);
it is written here in QUILL's own code, none of it copied.

wx-free and strict-typed. Nothing here opens anything: the window does
(:mod:`quill.ui.hosted_ai_reply_links`), after asking.
"""

from __future__ import annotations

import os
import re
import sys
import urllib.parse
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from pathlib import Path, PureWindowsPath

from quill.core import net_public

__all__ = [
    "COPY",
    "DOCUMENT",
    "FOLDER",
    "MAX_TARGETS",
    "MISSING",
    "NETWORK",
    "OPEN",
    "OTHER_LINK",
    "PROGRAM",
    "REVEAL",
    "SCRIPT",
    "SHORTCUT",
    "UNSAFE",
    "WEB",
    "WEB_REFUSED",
    "ReplyTarget",
    "actions_for",
    "classify_path",
    "describe",
    "find_in_messages",
    "find_targets",
    "open_question",
    "recheck",
    "refusal",
]

# -- kinds ------------------------------------------------------------------- #

DOCUMENT = "document"
FOLDER = "folder"
PROGRAM = "program"
SCRIPT = "script"
SHORTCUT = "shortcut"
NETWORK = "network"
MISSING = "missing"
UNSAFE = "unsafe"
WEB = "web"
WEB_REFUSED = "web_refused"
OTHER_LINK = "other_link"

# -- actions ------------------------------------------------------------------ #

OPEN = "open"
REVEAL = "reveal"  # Open Folder: show it in the file manager, selected
COPY = "copy"

#: The most targets one list holds. A reply that names more is a reply nobody
#: is going to arrow through, and the rest are still in the text.
MAX_TARGETS = 200

_PROGRAM_SUFFIXES = frozenset(
    ".exe .com .scr .msi .msp .msix .msixbundle .appx .appxbundle .dll .sys .drv .ocx .cpl "
    ".pif .jar .gadget .application .appref-ms .msc .hta .chm .hlp .reg .inf .scf .xll .wll "
    ".appinstaller .settingcontent-ms .vhd .vhdx .iso .img".split()
)
_SCRIPT_SUFFIXES = frozenset(
    ".bat .cmd .ps1 .psm1 .psd1 .ps1xml .vbs .vbe .jse .mjs .cjs .wsf .wsh .wsc .sct "
    ".pyw .pyz .pyc .sh .bash .zsh .fish .pl .rb .php .lua .tcl .ahk .au3 .applescript "
    ".command .jnlp .msh .xbap".split()
)
#: Source files that open as documents (owner decision, 2026-12-25): the AI
#: names these more than anything else, and Open here only ever means "open in
#: the editor as text" -- the file is never handed to Windows, so it cannot run.
#: Just these two; every other script kind stays refused.
_SOURCE_SUFFIXES = frozenset({".py", ".js"})
_SHORTCUT_SUFFIXES = frozenset(
    ".lnk .url .website .desktop .library-ms .search-ms .searchconnector-ms .webloc".split()
)

#: Names Windows gives to devices, with or without an extension.
_DEVICE_NAMES = frozenset(
    ["con", "prn", "aux", "nul", "conin$", "conout$"]
    + [f"com{n}" for n in range(10)]
    + [f"lpt{n}" for n in range(10)]
)
#: Characters that change the direction or visibility of the text around them:
#: "invoice[RLO]fdp.exe" is shown as "invoiceexe.pdf".
_HIDDEN_CHARS = re.compile("[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff\x00-\x1f]")

_TRAILING = ".,;:!?)]}>'\"*_"

_URL = re.compile(r"\b([A-Za-z][A-Za-z0-9+.-]{1,20})://[^\s<>\"'`]+")
_DRIVE_PATH = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/][^\s<>\"|?*`]*")
_UNC_PATH = re.compile(r"(?<![\\\w])\\\\[^\s\\/<>\"|?*`]+[\\/][^\s<>\"|?*`]*")
_RELATIVE = re.compile(r"(?<![\w\\/.:-])(?:\.{1,2}[\\/])?[\w.-]+(?:[\\/][\w.-]+)+")
_SPANS = re.compile(r"`([^`\n]+)`|\"([^\"\n]+)\"|\]\(<?([^)\n>]+)>?\)")
_BARE_FILE = re.compile(r"[\w.-]+\.[A-Za-z][A-Za-z0-9]{0,7}")

#: ``kind(path)`` for a drive: "remote" for a mapped network drive. Replaceable
#: so tests can say which drives are on the network.
DriveKind = Callable[[str], str]


@dataclass(frozen=True, slots=True)
class ReplyTarget:
    """One path or link found in a reply.

    *text* is it as the reply wrote it; *path* the absolute path it means (for
    a file or folder), or *url* the address (for a link). *kind* is what it was
    found to be; *changed* is set by :func:`recheck` when that differs from
    what the list said.
    """

    text: str
    kind: str
    path: str = ""
    url: str = ""
    changed: bool = False

    @property
    def name(self) -> str:
        """The last part of the path, or the link's host."""
        if self.path:
            return PureWindowsPath(self.path).name or self.path
        return urllib.parse.urlsplit(self.url).hostname or self.url or self.text

    @property
    def folder(self) -> str:
        """The folder the path is in, or "" for a link."""
        return str(PureWindowsPath(self.path).parent) if self.path else ""

    @property
    def copy_text(self) -> str:
        """What Copy puts on the clipboard: the path, or the address."""
        return self.path or self.url or self.text


# --------------------------------------------------------------------------- #
# What may be done with each kind
# --------------------------------------------------------------------------- #

_ACTIONS: dict[str, frozenset[str]] = {
    DOCUMENT: frozenset({OPEN, REVEAL, COPY}),
    FOLDER: frozenset({OPEN, REVEAL, COPY}),
    PROGRAM: frozenset({REVEAL, COPY}),
    SCRIPT: frozenset({REVEAL, COPY}),
    SHORTCUT: frozenset({REVEAL, COPY}),
    # Asked for by the person, a network path is looked at then (recheck).
    NETWORK: frozenset({OPEN, REVEAL, COPY}),
    MISSING: frozenset({COPY}),
    UNSAFE: frozenset({COPY}),
    WEB: frozenset({OPEN, COPY}),
    WEB_REFUSED: frozenset({COPY}),
    OTHER_LINK: frozenset({COPY}),
}

_KIND_WORDS: dict[str, str] = {
    DOCUMENT: "document",
    FOLDER: "folder",
    PROGRAM: "program",
    SCRIPT: "script",
    SHORTCUT: "shortcut",
    NETWORK: "on the network, not checked yet",
    MISSING: "not found",
    UNSAFE: "not an ordinary path",
    WEB: "web link",
    WEB_REFUSED: "web link QUILL will not open",
    OTHER_LINK: "link QUILL will not open",
}

_WHY_NOT_OPEN: dict[str, str] = {
    PROGRAM: (
        "{name} is a program. QUILL does not open programs named in an AI reply. "
        "Open Folder shows where it is, and Copy copies its path."
    ),
    SCRIPT: (
        "{name} is a script, which Windows can run. QUILL does not open scripts named "
        "in an AI reply. Open Folder shows where it is, and Copy copies its path."
    ),
    SHORTCUT: (
        "{name} is a shortcut, which can start anything. QUILL does not open shortcuts "
        "named in an AI reply. Open Folder shows where it is, and Copy copies its path."
    ),
    MISSING: "{name} was not found, so there is nothing to open. Copy copies the path.",
    UNSAFE: (
        "{name} is not an ordinary file path, so QUILL will not open it. "
        "Copy copies it as the reply wrote it."
    ),
    WEB_REFUSED: (
        "That address is on this computer or a private network, or is not one a web "
        "browser should be sent to. QUILL will not open it. Copy copies the address."
    ),
    OTHER_LINK: ("QUILL opens only links that start with http or https. Copy copies this one."),
}


def actions_for(target: ReplyTarget) -> frozenset[str]:
    """What may be done with *target*: some of OPEN, REVEAL and COPY."""
    return _ACTIONS.get(target.kind, frozenset({COPY}))


def refusal(target: ReplyTarget, action: str) -> str:
    """Why *action* is not offered for *target*, as a sentence to speak."""
    if action == REVEAL:
        if target.url:
            return "A web link has no folder. Open opens it, and Copy copies the address."
        return (
            f"{target.name} cannot be shown in a folder: "
            f"it is {_KIND_WORDS.get(target.kind, 'not available')}. Copy copies the path."
        )
    sentence = _WHY_NOT_OPEN.get(target.kind, "QUILL will not open that. Copy copies it.")
    said = sentence.format(name=target.name)
    if target.changed:
        said = "It has changed since it was listed. " + said
    return said


def describe(target: ReplyTarget) -> str:
    """One list row: the name, what it is, and where it is."""
    kind = _KIND_WORDS.get(target.kind, target.kind)
    if target.url:
        return f"{target.url}, {kind}"
    where = f", in {target.folder}" if target.folder and target.folder != target.path else ""
    return f"{target.name}, {kind}{where}"


def open_question(target: ReplyTarget, product: str = "QUILL") -> str:
    """What the person is asked before anything is opened: all of it, in words."""
    if target.url:
        host = urllib.parse.urlsplit(target.url).hostname or ""
        return (
            f"Open this link in your web browser?\n\n{target.url}\n\n"
            f"It goes to {host}. The link came from an AI reply."
        )
    if target.kind == FOLDER:
        return f"Open this folder in File Explorer?\n\n{target.path}"
    if target.kind == NETWORK:
        return (
            f"This path is on the network and has not been checked yet:\n\n{target.path}\n\n"
            f"Check it now, and open it in {product} if it is a document?"
        )
    return (
        f"Open this file in {product}?\n\n{target.path}\n\n"
        "It is opened as a document to read. Nothing is run."
    )


# --------------------------------------------------------------------------- #
# Classifying a path
# --------------------------------------------------------------------------- #


def _default_drive_kind(drive: str) -> str:
    """ "remote" when *drive* ("Z:") is a mapped network drive. A question to
    Windows about its own drive table; nothing is sent to the network."""
    if not sys.platform.startswith("win"):
        return ""
    try:
        import ctypes

        kind = ctypes.windll.kernel32.GetDriveTypeW(drive.rstrip("\\/") + "\\")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001 - an unknown drive is simply not called remote
        return ""
    return "remote" if kind == 4 else ""


def _is_network_path(path: str, drive_kind: DriveKind) -> bool:
    pure = PureWindowsPath(path)
    if str(pure).startswith("\\\\"):
        return True
    return bool(pure.drive) and drive_kind(pure.drive) == "remote"


def _is_unsafe_text(path: str) -> bool:
    """Whether *path* is something no ordinary file is called."""
    if not path or _HIDDEN_CHARS.search(path):
        return True
    lowered = path.lower().replace("/", "\\")
    if lowered.startswith(("\\\\?\\", "\\\\.\\", "\\??\\")):
        return True
    pure = PureWindowsPath(path)
    parts = pure.parts[1:] if pure.anchor else pure.parts
    for part in parts:
        if ":" in part:  # an alternate data stream: notes.txt:hidden.exe
            return True
        if part.split(".")[0].strip().lower() in _DEVICE_NAMES:
            return True
        if part != part.rstrip(" .") and part not in (".", ".."):
            return True  # Windows drops trailing dots and spaces: "a.exe." runs a.exe
    return False


def _suffix_kind(name: str) -> str:
    suffix = PureWindowsPath(name).suffix.lower()
    if suffix in _PROGRAM_SUFFIXES:
        return PROGRAM
    if suffix in _SCRIPT_SUFFIXES:
        return SCRIPT
    if suffix in _SHORTCUT_SUFFIXES:
        return SHORTCUT
    return DOCUMENT


def _looks_like_program(path: Path) -> bool:
    """Whether the file begins like a Windows program or a script with a
    ``#!`` line, whatever it is called. A ``.py`` or ``.js`` file may begin
    with ``#!`` -- that is what source looks like -- but never like a program."""
    try:
        with open(path, "rb") as handle:
            head = handle.read(2)
    except OSError:
        return False
    if head == b"#!" and path.suffix.lower() in _SOURCE_SUFFIXES:
        return False
    return head in (b"MZ", b"#!")


def classify_path(
    path: str,
    *,
    look_at_network: bool = False,
    sniff: bool = False,
    drive_kind: DriveKind | None = None,
) -> str:
    """What the absolute *path* is: one of the path kinds above.

    A network path is ``NETWORK`` and is **not touched** unless
    *look_at_network*. With *sniff*, a file that would be a document by name
    is opened and its first two bytes read, so a renamed program is caught;
    that is done only at the moment of use.
    """
    kind_of = drive_kind or _default_drive_kind
    if _is_unsafe_text(path) or not PureWindowsPath(path).is_absolute():
        return UNSAFE
    if _is_network_path(path, kind_of) and not look_at_network:
        return NETWORK
    target = Path(path)
    try:
        if not target.exists():
            return MISSING
        real = target.resolve()
    except OSError:
        return MISSING
    if not look_at_network and _is_network_path(str(real), kind_of):
        return NETWORK  # a local link that leads to the network is the network
    if real.is_dir():
        return FOLDER
    # The name it was written with and the file it really is must both pass.
    for name in (target.name, real.name):
        kind = _suffix_kind(name)
        if kind != DOCUMENT:
            return kind
    if sniff and _looks_like_program(real):
        return PROGRAM
    return DOCUMENT


def _classify_url(url: str) -> str:
    scheme = urllib.parse.urlsplit(url).scheme.lower()
    if scheme not in ("http", "https"):
        return OTHER_LINK
    try:
        net_public.check_url(url)  # no lookup: the scheme, the shape and the host's name
    except net_public.RefusedAddress:
        return WEB_REFUSED
    return WEB


def recheck(
    target: ReplyTarget,
    *,
    drive_kind: DriveKind | None = None,
    host_is_private: Callable[[str], bool] | None = None,
) -> ReplyTarget:
    """*target* classified again, now, for the action about to be taken.

    The person has asked, so a network path is looked at and a web link's host
    is looked up (a name that resolves to a private address is refused). A
    file is followed to the real file and its first bytes are read.
    """
    if target.url:
        kind = _classify_url(target.url)
        if kind == WEB:
            host = urllib.parse.urlsplit(target.url).hostname or ""
            if (host_is_private or net_public.host_is_private)(host):
                kind = WEB_REFUSED
    else:
        kind = classify_path(target.path, look_at_network=True, sniff=True, drive_kind=drive_kind)
    if kind == target.kind:
        return target
    # A network path found to be a document is the expected answer, not a change.
    return replace(target, kind=kind, changed=target.kind != NETWORK)


# --------------------------------------------------------------------------- #
# Finding them in a reply
# --------------------------------------------------------------------------- #


def _trim(found: str) -> str:
    """*found* without the sentence punctuation that followed it."""
    text = found.strip()
    while text and text[-1] in _TRAILING:
        if text[-1] == ")" and text.count("(") >= text.count(")"):
            break
        text = text[:-1]
    return text


def _path_from_file_url(url: str) -> str:
    """``file:///C:/a/b.txt`` and ``file://server/share/b.txt`` as paths."""
    parts = urllib.parse.urlsplit(url)
    path = urllib.parse.unquote(parts.path)
    if parts.netloc and parts.netloc.lower() != "localhost":
        return "\\\\" + parts.netloc + path.replace("/", "\\")
    if re.match(r"^/[A-Za-z]:", path):
        path = path[1:]
    return path.replace("/", "\\")


def _relative_target(
    text: str, base: Path | None, drive_kind: DriveKind | None
) -> ReplyTarget | None:
    """A path written relative to the project or the document's folder.

    Listed only when it is really there: prose is full of things shaped like
    relative paths ("and/or", "example.com/page.html"). One that climbs out of
    *base* is never followed. A *base* on the network is not looked at.
    """
    if base is None or not text or _is_unsafe_text(text):
        return None
    kind_of = drive_kind or _default_drive_kind
    if _is_network_path(str(base), kind_of):
        return None
    try:
        root = base.resolve()
        candidate = (root / text).resolve()
        if not candidate.is_relative_to(root) or not candidate.exists():
            return None
    except (OSError, ValueError):
        return None
    path = str(candidate)
    return ReplyTarget(text, classify_path(path, drive_kind=drive_kind), path=path)


def _absolute_target(text: str, drive_kind: DriveKind | None) -> ReplyTarget:
    path = text.replace("/", "\\")
    try:
        path = os.path.normpath(path) if not _is_unsafe_text(path) else path
    except ValueError:
        pass
    return ReplyTarget(text, classify_path(path, drive_kind=drive_kind), path=path)


def _target_for(
    text: str, base: Path | None, drive_kind: DriveKind | None, *, delimited: bool
) -> ReplyTarget | None:
    """The target *text* names, or ``None`` when it names nothing."""
    text = text.strip()
    if not text:
        return None
    url = _URL.fullmatch(text)
    if url:
        if url.group(1).lower() == "file":
            return _absolute_target(_path_from_file_url(text), drive_kind)
        return ReplyTarget(text, _classify_url(text), url=text)
    if re.match(r"^[A-Za-z]:[\\/]", text) or text.startswith("\\\\"):
        return _absolute_target(text, drive_kind)
    if _RELATIVE.fullmatch(text) or (delimited and _BARE_FILE.fullmatch(text)):
        return _relative_target(text, base, drive_kind)
    return None


def find_targets(
    text: str,
    *,
    base: Path | None = None,
    drive_kind: DriveKind | None = None,
) -> list[ReplyTarget]:
    """Every path and link in *text*, in the order written, each once.

    Something inside backticks, double quotes or a Markdown link's brackets is
    taken whole, so a path with spaces in it is found; elsewhere a path ends
    at the first space. *base* is the folder relative paths are read against
    (the open project, else the document's folder), or ``None`` for none.
    """
    found: list[tuple[int, str, bool]] = []
    taken: list[tuple[int, int]] = []
    source = text or ""
    for match in _SPANS.finditer(source):
        inner = next(group for group in match.groups() if group is not None)
        # Only a span that is one path or link, whole: quoted prose with a
        # link somewhere inside it is left for the passes below.
        if _target_for(inner, base, drive_kind, delimited=True) is not None:
            found.append((match.start(), inner, True))
            taken.append(match.span())

    def free(start: int, end: int) -> bool:
        return all(end <= a or start >= b for a, b in taken)

    for pattern in (_URL, _UNC_PATH, _DRIVE_PATH, _RELATIVE):
        for match in pattern.finditer(source):
            if free(*match.span()):
                found.append((match.start(), _trim(match.group(0)), False))
                taken.append(match.span())
    out: list[ReplyTarget] = []
    seen: set[str] = set()
    for _where, candidate, delimited in sorted(found, key=lambda item: item[0]):
        target = _target_for(
            candidate if delimited else _trim(candidate), base, drive_kind, delimited=delimited
        )
        if target is None:
            continue
        key = (target.path or target.url).casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(target)
        if len(out) >= MAX_TARGETS:
            break
    return out


def find_in_messages(
    messages: Iterable[str],
    *,
    base: Path | None = None,
    drive_kind: DriveKind | None = None,
) -> list[ReplyTarget]:
    """The targets of several replies, newest reply first, each once."""
    out: list[ReplyTarget] = []
    seen: set[str] = set()
    for message in reversed(list(messages)):
        for target in find_targets(message, base=base, drive_kind=drive_kind):
            key = (target.path or target.url).casefold()
            if key not in seen and len(out) < MAX_TARGETS:
                seen.add(key)
                out.append(target)
    return out
