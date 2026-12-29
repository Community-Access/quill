"""Abbreviation expansion library — bare-word shortcuts.

Abbreviations differ from snippets: no trigger prefix is required. The user
types "btw " and the editor silently replaces "btw" with "by the way". A
sound can be played on expansion if configured.
"""

from __future__ import annotations

import datetime
import os
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

_TRIGGER_CHARS: frozenset[str] = frozenset({
    " ",
    "\n",
    "\t",
    ".",
    ",",
    ";",
    ":",
    "!",
    "?",
    ")",
    "]",
    "}",
    '"',
    "'",
})


def is_trigger_char(character: str) -> bool:
    """Would *character*, typed after a word, end it and offer an expansion?

    Public so a caller can ask before doing anything expensive. QUILL Lite read
    the whole document on every keystroke to find out whether an expansion was
    even possible, and the answer is no for every letter anybody types
    (bad.md T1).
    """
    return character in _TRIGGER_CHARS


_ABBREVIATIONS_FILE = "abbreviations.json"

#: The category that marks an entry as an **AutoCorrect** correction rather than
#: an abbreviation. Corrections live in this same library and file -- one store,
#: one manager, one backup -- but they are not abbreviations: they fire only
#: while the separate *Correct common misspellings as I type* setting is on, by
#: the stricter word rules in :mod:`quill.core.autocorrect`, and never expand
#: through this module, Quick Insert or Quill Inkwell. Every matcher here skips
#: them, which is what keeps turning abbreviations on from also turning
#: corrections on.
AUTOCORRECT_CATEGORY = "AutoCorrect"


#: Which trigger characters an entry accepts (``triggers``). ``"manual"`` never
#: auto-expands -- the entry is only reachable from Quick Insert, which is the
#: safe home for long or destructive expansions.
TRIGGER_MODES: tuple[str, ...] = ("both", "space", "punctuation", "manual")

#: What is announced when an entry expands (``speak_mode``).
SPEAK_MODES: tuple[str, ...] = ("silent", "name", "expansion")

#: Per-entry override of the global expansion sound (``sound``).
SOUND_MODES: tuple[str, ...] = ("inherit", "on", "off")

#: Whitespace trigger characters, as opposed to punctuation ones. Used to decide
#: whether an entry whose ``triggers`` is ``"space"`` or ``"punctuation"``
#: accepts the character that actually fired.
_SPACE_TRIGGERS: frozenset[str] = frozenset({" ", "\n", "\t"})

#: The current on-disk schema. v1 files (no per-entry settings) load unchanged
#: because every v2 field has a default; a v2 file read by an older build simply
#: ignores the extra keys and still expands.
SCHEMA_VERSION = 2


@dataclass(slots=True)
class Abbreviation:
    id: str
    abbreviation: str
    expansion: str
    case_sensitive: bool = False
    enabled: bool = True
    description: str = ""
    #: Free-text grouping ("" is Uncategorised). Filters the manager list and
    #: Quick Insert; also the unit Quill Inkwell enables or disables as a set.
    category: str = ""
    #: "silent" | "name" | "expansion" -- what is spoken on expansion.
    speak_mode: str = "silent"
    #: "inherit" | "on" | "off" -- per-entry override of the global sound.
    sound: str = "inherit"
    #: Append a space after the expansion (after the trigger punctuation, when
    #: punctuation is what fired, so the text still reads correctly).
    trailing_space: bool = False
    #: "both" | "space" | "punctuation" | "manual" -- see TRIGGER_MODES.
    triggers: str = "both"
    #: Quick Insert sorts by recency of use; both are maintained at the call site.
    usage_count: int = 0
    last_used: str = ""
    #: Applications this entry may fire in, by executable name without the
    #: extension and lowercase ("outlook", "code"). Empty means everywhere,
    #: which is what every existing entry is and stays.
    #:
    #: This only bites system-wide (Quill Inkwell): inside QUILL's own editor
    #: there is one application and scoping to it would be a setting that could
    #: only ever switch an entry off. A signature belongs in a mail client, a
    #: code snippet belongs in an editor, and an expander that fires both
    #: everywhere is one people turn off.
    apps: tuple[str, ...] = ()
    #: More triggers for the same entry ("addr" and "myaddr"), beside
    #: :attr:`abbreviation`, which stays the main one the manager shows.
    aliases: tuple[str, ...] = ()
    #: :attr:`abbreviation` is a pattern matched against the end of what was
    #: typed, with ``${capture:N}`` for its parts (``quill.core.expansion.triggers``).
    pattern: bool = False
    #: Fire at the end of a longer word too, not only on a whole word (the
    #: default): "anywhere in a word" (IW-TPL-18).
    anywhere: bool = False
    #: Expand the moment the trigger's last letter is typed, with no ending
    #: key (IW-TPL-19). Off by default; only Quill Inkwell watches for it.
    immediate: bool = False
    #: Programs this entry never fires in ("never in Terminal"), the opposite
    #: of :attr:`apps` (IW-ORG-2). The Programs window sets one or the other.
    deny_apps: tuple[str, ...] = ()
    #: "inherit" | "type" | "paste": how Quill Inkwell delivers this entry; it
    #: comes before the group's choice and the program's (IW-ORG-3).
    delivery: str = "inherit"

    def matches_app(self, process_name: str) -> bool:
        """Whether this entry may fire in the application currently in front.

        An entry with no apps fires anywhere -- that is the default and the
        overwhelming majority. When the caller cannot tell what is in front
        (no process name), a *scoped* entry -- either form -- does not fire:
        the safe direction for "I do not know where this would land" is not to
        type into it.
        """
        if not self.apps and not self.deny_apps:
            return True
        name = str(process_name or "").strip().lower()
        if not name:
            return False
        stem = name.rsplit(".", 1)[0] if name.endswith(".exe") else name
        return stem not in self.deny_apps and (not self.apps or stem in self.apps)

    def accepts_trigger(self, char: str) -> bool:
        """Whether this entry may be fired by trigger character *char*."""
        if self.triggers == "manual":
            return False
        if self.triggers == "space":
            return char in _SPACE_TRIGGERS
        if self.triggers == "punctuation":
            return char not in _SPACE_TRIGGERS
        return True


@dataclass(slots=True)
class AbbreviationLibrary:
    version: int
    abbreviations: list[Abbreviation]
    #: Groups (:attr:`Abbreviation.category`) switched off as a set: none of
    #: their entries expands or appears in Quick Insert, and switching the
    #: group back on restores each entry's own on/off state (IW-ORG-1).
    disabled_groups: list[str] = field(default_factory=list)
    #: Group -> "type" or "paste": how Quill Inkwell delivers the group's
    #: entries, after an entry's own choice and before the program's (IW-ORG-3).
    group_delivery: dict[str, str] = field(default_factory=dict)
    # Recovery state belongs to this read only. Never serialize it with entries.
    _recovery: tuple[Path, Path | None] | None = field(
        default=None, init=False, repr=False, compare=False
    )

    def add(self, abbreviation: str, expansion: str, **kwargs: object) -> Abbreviation:
        abbr = Abbreviation(
            id=str(uuid.uuid4()),
            abbreviation=abbreviation,
            expansion=expansion,
            **kwargs,  # type: ignore[arg-type]
        )
        self.abbreviations.append(abbr)
        return abbr

    def remove(self, id: str) -> None:
        self.abbreviations = [a for a in self.abbreviations if a.id != id]

    def enable(self, id: str) -> None:
        for a in self.abbreviations:
            if a.id == id:
                a.enabled = True

    def disable(self, id: str) -> None:
        for a in self.abbreviations:
            if a.id == id:
                a.enabled = False

    def update(self, id: str, **fields: object) -> Abbreviation:
        for a in self.abbreviations:
            if a.id == id:
                for k, v in fields.items():
                    object.__setattr__(a, k, v)
                return a
        raise KeyError(id)

    def all(self) -> list[Abbreviation]:
        return list(self.abbreviations)

    def group_is_on(self, group: str) -> bool:
        """Whether *group* is switched on; Uncategorised ("") always is."""
        folded = group.strip().casefold()
        return not folded or all(g.casefold() != folded for g in self.disabled_groups)

    def set_group_on(self, group: str, on: bool) -> None:
        """Switch *group* on or off as a set, leaving each entry's own switch alone."""
        folded = group.strip().casefold()
        kept = [g for g in self.disabled_groups if g.casefold() != folded]
        self.disabled_groups = kept if on or not folded else [*kept, group.strip()]

    def delivery_of(self, group: str) -> str:
        """*group*'s "type" or "paste", or "inherit" when it has no choice."""
        folded = group.strip().casefold()
        found = (m for g, m in self.group_delivery.items() if g.casefold() == folded)
        return next(found, "inherit") if folded else "inherit"

    def set_delivery(self, group: str, mode: str) -> None:
        """Give *group* its own delivery; "inherit" takes it away again."""
        folded = group.strip().casefold()
        kept = {g: m for g, m in self.group_delivery.items() if g.casefold() != folded}
        if mode in ("type", "paste") and folded:
            kept[group.strip()] = mode
        self.group_delivery = kept

    def is_active(self, a: Abbreviation) -> bool:
        """Enabled, in a group that is on, and not an AutoCorrect correction."""
        return a.enabled and a.category != AUTOCORRECT_CATEGORY and self.group_is_on(a.category)

    def enabled_only(self) -> list[Abbreviation]:
        """Enabled abbreviations in groups that are on; AutoCorrect corrections are not."""
        return active_entries(self)

    def find_by_trigger(self, text: str, case_sensitive: bool = False) -> Abbreviation | None:
        for a in sorted(self.abbreviations, key=lambda x: len(x.abbreviation), reverse=True):
            if not self.is_active(a):
                continue
            if a.case_sensitive or case_sensitive:
                if a.abbreviation == text:
                    return a
            else:
                if a.abbreviation.lower() == text.lower():
                    return a
        return None


def active_entries(library: object) -> list[Abbreviation]:
    """Entries of *library* that may expand: enabled, group on, not AutoCorrect.

    Reads the data, not the methods: the per-keystroke path is handed
    library-shaped objects too, and the switched-off groups fold once, not per entry.
    """
    entries: list[Abbreviation] = getattr(library, "abbreviations", None) or []
    off = {g.strip().casefold() for g in getattr(library, "disabled_groups", None) or ()} - {""}
    return [
        a
        for a in entries
        if a.enabled
        and a.category != AUTOCORRECT_CATEGORY
        and a.category.strip().casefold() not in off
    ]


@dataclass(slots=True)
class AbbreviationMatch:
    token_start: int
    token_end: int
    resolved_text: str
    cursor_offset: int
    has_cursor: bool
    #: The entry that matched, so the call site can honor its per-entry speech
    #: and sound settings without looking it up again. Optional for backward
    #: compatibility with callers constructing a match directly.
    abbreviation: Abbreviation | None = None
    #: Insert one space *after* the trigger character. Only ever set when the
    #: entry asked for a trailing space and the trigger was punctuation -- a
    #: space trigger already leaves one, and doubling it reads badly.
    trailing_space: bool = False
    #: The entry's text as the form should ask it: captures filled and nested
    #: entries brought in (``quill.core.expansion.compose``). Callers asking
    #: fields read this rather than ``abbreviation.expansion``.
    template: str = ""
    #: Why a nested entry could not be brought in ("sig includes itself"), to
    #: be said; ``""`` when nothing went wrong.
    problem: str = ""


def resolve_expansion(
    expansion: str,
    clipboard_text: str = "",
    *,
    now: datetime.datetime | None = None,
    keep_formatting: bool = False,
) -> tuple[str, int, bool]:
    """Resolve variables in an abbreviation expansion body.

    Returns (resolved_text, cursor_offset, has_cursor_marker).
    cursor_offset is relative to the start of resolved_text.

    Dates and times go through the one date engine
    (:mod:`quill.core.expansion.dates`), so ``${date}`` types the long date it
    always has while ``${date:yyyy-MM-dd}``, ``${date+7d}`` and the rest work
    in every product. Keys, waits and formatting marks (``${key:Tab}``,
    ``${bold}``) become their plain-text form here; a surface that can press
    keys or paste formatting reads them before this
    (:mod:`quill.core.expansion.keys`, :mod:`quill.core.expansion.formatting`).
    With *keep_formatting* the formatting marks are left in, for a surface
    that pastes HTML (:func:`quill.core.expansion.formatting.to_html`).
    """
    from quill.core.expansion.dates import resolve_dates
    from quill.core.expansion.folders import resolve_folders  # ${folder:Downloads} (IW-SEL-4)
    from quill.core.expansion.formatting import plain_text_fallback
    from quill.core.expansion.keys import keys_as_text
    from quill.core.expansion.template_fill import fill_defaults

    now = now or datetime.datetime.now()
    text = fill_defaults(expansion)
    text = resolve_folders(keys_as_text(resolve_dates(text, now)))
    if not keep_formatting:
        text = plain_text_fallback(text)
    text = text.replace("${day}", now.strftime("%d").lstrip("0") or "0")
    text = text.replace("${month}", now.strftime("%B"))
    text = text.replace("${year}", now.strftime("%Y"))
    text = text.replace("${username}", os.environ.get("USERNAME", os.environ.get("USER", "")))
    # Resolve before inserting opaque clipboard data; first cursor wins, empty clipboard shows.
    before, marker, after = text.partition("${cursor}")
    after = after.replace("${cursor}", "")
    if clipboard_text:
        before = before.replace("${clipboard}", clipboard_text)
        after = after.replace("${clipboard}", clipboard_text)
    return before + after, len(before), bool(marker)


def try_expand(
    text: str,
    caret: int,
    library: AbbreviationLibrary,
    clipboard_text: str = "",
    *,
    clipboard_provider: Callable[[], str] | None = None,
    snippet_library: object | None = None,
) -> AbbreviationMatch | None:
    """Check for an abbreviation ending just before the character at caret-1.

    caret-1 must be a trigger character (space, punctuation, etc.).
    Returns an AbbreviationMatch or None.

    Matching is :func:`quill.core.expansion.triggers.find_trigger`, shared with
    Quill Inkwell: several triggers per entry, triggers containing punctuation
    and pattern triggers all work here as they do system-wide. An entry that
    presses keys (``${key:Tab}``) never fires from typing; it is Quick Insert
    only. Nested entries (``${abbr:sig}``) come in through
    :attr:`AbbreviationMatch.template`.

    *clipboard_provider*, when given, is called instead of *clipboard_text* --
    and only once an abbreviation has actually matched and its expansion
    contains ``${clipboard}`` (#1346 follow-up). The Windows clipboard is a
    shared, single-owner OS resource: opening it is a cross-process
    synchronization point that can block behind a clipboard manager or a screen
    reader's own clipboard polling. The old contract made the caller fetch it
    up front, which in practice meant one clipboard open *per keystroke*;
    matches are rare and ``${clipboard}`` expansions rarer, so the provider
    turns that into approximately never.
    """
    if caret < 2 or caret > len(text):
        return None
    trigger_char = text[caret - 1]
    if trigger_char not in _TRIGGER_CHARS:
        return None
    from quill.core.expansion.compose import entry_template
    from quill.core.expansion.keys import fires_on_its_own
    from quill.core.expansion.triggers import find_trigger

    token_end = caret - 1
    hit = find_trigger(
        text[:token_end],
        active_entries(library),
        is_boundary=str.isspace,
        accepts=lambda a: a.accepts_trigger(trigger_char) and fires_on_its_own(a.expansion),  # type: ignore[attr-defined]
    )
    if hit is None or hit.start >= token_end:
        return None
    abbr: Abbreviation = hit.entry  # type: ignore[assignment]
    template, problem = entry_template(
        abbr,
        library,
        snippet_library=snippet_library,  # type: ignore[arg-type]
        captures=hit.captures,
    )
    if not fires_on_its_own(template):
        return None
    clip = clipboard_text
    if clipboard_provider is not None and "${clipboard}" in template:
        clip = clipboard_provider()
    resolved, cursor_offset, has_cursor = resolve_expansion(template, clip)
    return AbbreviationMatch(
        token_start=hit.start,
        token_end=token_end,
        resolved_text=resolved,
        cursor_offset=cursor_offset,
        has_cursor=has_cursor,
        abbreviation=abbr,
        trailing_space=abbr.trailing_space and trigger_char not in _SPACE_TRIGGERS,
        template=template,
        problem=problem,
    )


# The starting entries moved to their own module under GATE-11 (extract, never
# rebaseline); re-exported so every existing import still works.
from quill.core.abbreviations_builtins import _make_default_library as _make_default_library  # noqa: E402

# Quillin-contributed abbreviations moved to their own module under GATE-11
# (extract, never rebaseline); re-exported so every existing import still works.
from quill.core.abbreviations_contributed import (  # noqa: E402
    build_contributed_library as build_contributed_library,
)
from quill.core.abbreviations_contributed import (  # noqa: E402
    contributed_abbreviation_id as contributed_abbreviation_id,
)

# The on-disk half moved to its own module under GATE-11 (extract, never
# rebaseline); re-exported so every existing import still works.
from quill.core.abbreviations_store import (  # noqa: E402
    load_abbreviation_library as load_abbreviation_library,
)
from quill.core.abbreviations_store import (  # noqa: E402
    save_abbreviation_library as save_abbreviation_library,
)


def record_use(library: AbbreviationLibrary, abbreviation_id: str) -> None:
    """Note that an entry was just used (Quick Insert sorts on this)."""
    for a in library.abbreviations:
        if a.id == abbreviation_id:
            a.usage_count += 1
            a.last_used = datetime.datetime.now(datetime.UTC).isoformat()
            return


def categories(library: AbbreviationLibrary) -> list[str]:
    """Every category in use, in first-seen order. "" (Uncategorised) is
    reported as the empty string and sorts first at the call site."""
    seen: list[str] = []
    for a in library.abbreviations:
        if a.category not in seen:
            seen.append(a.category)
    return seen


def quick_insert_order(library: AbbreviationLibrary) -> list[Abbreviation]:
    """Enabled entries ordered for the Quick Insert picker: most-used first,
    then alphabetically. ``manual`` entries are included -- Quick Insert is the
    only way to reach them."""
    return sorted(
        active_entries(library),
        key=lambda a: (-a.usage_count, a.abbreviation.lower()),
    )
