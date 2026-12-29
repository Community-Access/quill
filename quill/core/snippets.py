from __future__ import annotations

import logging
import math
import re
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.core.list_search import SearchTerms
from quill.core.paths import app_data_dir
from quill.core.storage import (
    StoreUnreadableError,
    quarantine_damaged,
    read_json_strict,
    write_json_atomic,
)

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class Snippet:
    id: str
    name: str
    trigger: str
    body: str
    description: str = ""
    tags: list[str] | None = None
    enabled: bool = True
    source: str = "user"

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "name": self.name,
            "trigger": self.trigger,
            "body": self.body,
            "description": self.description,
            "tags": list(self.tags or []),
            "enabled": bool(self.enabled),
            "source": self.source,
        }


@dataclass(slots=True)
class SnippetLibrary:
    version: int
    snippets: list[Snippet]

    def to_dict(self) -> dict[str, object]:
        return {
            "version": self.version,
            "snippets": [snippet.to_dict() for snippet in self.snippets],
        }


@dataclass(slots=True)
class Placeholder:
    token: str
    kind: str
    name: str
    options: list[str]


@dataclass(slots=True)
class ExpansionResult:
    text: str
    cursor: int


_PLACEHOLDER_PATTERN = re.compile(r"\$\{((?:[^{}]|\{[^{}]*\})*)\}")
_DEFAULT_LIBRARY_VERSION = 1
_SNIPPETS_RELATIVE_PATH = Path("snippets") / "snippets.json"


def _mermaid_snippet(key: str, name: str, header: str, body: str) -> Snippet:
    """A fenced Mermaid diagram that opens with accTitle and accDescr.

    The title and description fields come straight after the diagram type, so
    they are the first two things the snippet form asks for.
    """

    text = (
        f"```mermaid\n{header}\n"
        "    accTitle: ${input:accessible title}\n"
        "    accDescr: ${input:accessible description}\n"
        f"{body}\n```\n"
    )
    return Snippet(
        id=f"mermaid-{key}",
        name=f"Mermaid {name}",
        trigger=f";mm{key}",
        body=text,
        description=f"A Mermaid {name.lower()} with an accessible title and description.",
        tags=["mermaid", "diagram", "accessibility"],
        source="starter-pack",
    )


_STARTER_PACKS: dict[str, list[Snippet]] = {
    "daily-writing": [
        Snippet(
            id="daily-journal-header",
            name="Daily Journal Header",
            trigger=";journal",
            body="# ${input:title}\nDate: ${date}\n\n${cursor}",
            description="Start a daily journal entry with title and date.",
            tags=["writing", "journal"],
            source="starter-pack",
        ),
        Snippet(
            id="meeting-notes",
            name="Meeting Notes",
            trigger=";meeting",
            body="# Meeting: ${input:topic}\nAttendees: ${input:attendees}\n\n## Notes\n${cursor}",
            description="Capture a meeting topic, attendees, and notes.",
            tags=["writing", "meeting"],
            source="starter-pack",
        ),
    ],
    "developer-flow": [
        Snippet(
            id="bug-report-template",
            name="Bug Report Template",
            trigger=";bug",
            body=(
                "## Summary\n${input:summary}\n\n"
                "## Steps to Reproduce\n1. ${cursor}\n\n"
                "## Expected Result\n${input:expected}\n\n"
                "## Actual Result\n${input:actual}\n"
            ),
            description="Structured bug report skeleton.",
            tags=["developer", "reporting"],
            source="starter-pack",
        ),
        Snippet(
            id="commit-message",
            name="Commit Message Blueprint",
            trigger=";commit",
            body="type(scope): ${input:summary}\n\n${input:details}",
            description="Conventional commit message helper.",
            tags=["developer", "git"],
            source="starter-pack",
        ),
    ],
    "support-and-accessibility": [
        Snippet(
            id="screen-reader-checklist",
            name="Screen Reader QA Checklist",
            trigger=";srqa",
            body=(
                "Screen reader: ${choice:NVDA|JAWS|Narrator}\n"
                "Workflow tested: ${input:workflow}\n"
                "Result: ${choice:Pass|Needs Follow-up}\n"
                "Notes: ${cursor}"
            ),
            description="Capture screen-reader validation notes quickly.",
            tags=["accessibility", "qa"],
            source="starter-pack",
        ),
    ],
    # Every diagram asks for its accessible title and description first, so the
    # rendered picture is never an unnamed graphic to a screen reader.
    "mermaid-diagrams": [
        _mermaid_snippet(
            "flowchart",
            "Flowchart",
            "flowchart TD",
            "    A[${input:first step}] --> B[${cursor}]",
        ),
        _mermaid_snippet(
            "sequence",
            "Sequence Diagram",
            "sequenceDiagram",
            "    participant ${input:first participant}\n"
            "    participant ${input:second participant}\n"
            "    ${cursor}",
        ),
        _mermaid_snippet(
            "class",
            "Class Diagram",
            "classDiagram",
            "    class ${input:class name} {\n        ${cursor}\n    }",
        ),
        _mermaid_snippet(
            "state",
            "State Diagram",
            "stateDiagram-v2",
            "    [*] --> ${input:first state}\n    ${cursor}",
        ),
        _mermaid_snippet(
            "er",
            "Entity Relationship Diagram",
            "erDiagram",
            "    ${input:first entity} ||--o{ ${input:second entity} : ${input:relationship}\n"
            "    ${cursor}",
        ),
        _mermaid_snippet(
            "gantt",
            "Gantt Chart",
            "gantt",
            "    dateFormat YYYY-MM-DD\n"
            "    section ${input:section name}\n"
            "    ${input:first task} :${date}, 7d\n"
            "    ${cursor}",
        ),
        _mermaid_snippet(
            "mindmap",
            "Mind Map",
            "mindmap",
            "    root((${input:central idea}))\n        ${cursor}",
        ),
        _mermaid_snippet(
            "timeline",
            "Timeline",
            "timeline",
            "    ${input:first period} : ${input:first event}\n    ${cursor}",
        ),
    ],
}


def snippet_library_path() -> Path:
    return app_data_dir() / _SNIPPETS_RELATIVE_PATH


def starter_pack_names() -> list[str]:
    return sorted(_STARTER_PACKS)


def starter_pack_snippets(name: str) -> list[Snippet]:
    return [
        replace(snippet, tags=list(snippet.tags) if snippet.tags is not None else None)
        for snippet in _STARTER_PACKS.get(name, [])
    ]


def snippet_library_from_dict(payload: object) -> SnippetLibrary:
    """Reconstruct a :class:`SnippetLibrary` from a serialized mapping.

    Mirrors the parsing in :func:`load_snippet_library` so a library read from
    a share package or any in-memory dict is validated identically to one read
    from disk.  Malformed entries are skipped rather than raising.
    """
    if not isinstance(payload, dict):
        return SnippetLibrary(version=_DEFAULT_LIBRARY_VERSION, snippets=[])
    version = _library_version(payload.get("version", _DEFAULT_LIBRARY_VERSION))
    snippets: list[Snippet] = []
    raw_snippets = payload.get("snippets", [])
    if not isinstance(raw_snippets, list):
        raw_snippets = []
    for item in raw_snippets:
        if not isinstance(item, dict):
            continue
        tags_raw = item.get("tags", [])
        if isinstance(tags_raw, list):
            tags = [str(tag).strip() for tag in tags_raw if str(tag).strip()]
        else:
            tags = []
        snippet = Snippet(
            id=str(item.get("id", "")).strip(),
            name=str(item.get("name", "")).strip(),
            trigger=str(item.get("trigger", "")).strip(),
            body=str(item.get("body", "")),
            description=str(item.get("description", "")).strip(),
            tags=tags,
            enabled=bool(item.get("enabled", True)),
            source=str(item.get("source", "user")).strip() or "user",
        )
        if snippet.id and snippet.name and snippet.trigger and snippet.body:
            snippets.append(snippet)
    return SnippetLibrary(version=version, snippets=snippets)


class SnippetLibraryUnavailableError(CodedError, OSError):
    """``save_snippet_library`` refused: the library could not be read when loaded.

    An ``OSError`` so a caller that already absorbs a failed write absorbs
    this too. Saving then would have replaced the user's snippets with the
    empty library the failed load produced (finding #2669).
    """

    code = "QUILL-CORE-SNIPPETS-STORE-UNAVAILABLE"


# Library files that could not be read at load time; a save to one is refused
# until a later load reads it.
_UNSAVABLE: set[Path] = set()


def _library_version(value: object) -> int:
    """A stored version as an int; anything hand-edited or hostile is the default."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return _DEFAULT_LIBRARY_VERSION
    if isinstance(value, float) and not math.isfinite(value):
        return _DEFAULT_LIBRARY_VERSION
    return int(value)


def load_snippet_library(path: Path | None = None) -> SnippetLibrary:
    """Read a snippet library. Never raises over the file's contents.

    For the user's own library (the default path) a damaged file -- not JSON,
    not UTF-8, not an object -- is moved aside as ``<name>.bad-<n>`` and the
    library starts empty; a file that could not be *read* (a sharing
    violation) is left exactly as it is and a save to it is refused. A
    damaged file somebody chose to import is read as empty and left alone.
    """
    target = path or snippet_library_path()
    own_library = path is None or target == snippet_library_path()
    empty = SnippetLibrary(version=_DEFAULT_LIBRARY_VERSION, snippets=[])
    try:
        payload = read_json_strict(target, default=None)
    except StoreUnreadableError as exc:
        if not own_library:
            logger.warning("snippets: %s", exc)
            return empty
        if exc.damaged and quarantine_damaged(target) is not None:
            logger.warning("snippets: %s Kept it aside and started empty.", exc)
            _UNSAVABLE.discard(target)
        else:
            logger.warning("snippets: %s Not saving over it this session.", exc)
            _UNSAVABLE.add(target)
        return empty
    if payload is not None and not isinstance(payload, dict) and own_library:
        moved = quarantine_damaged(target)
        logger.warning("snippets: %s is not a JSON object; kept it as %s.", target.name, moved)
        if moved is None:
            _UNSAVABLE.add(target)
            return empty
    _UNSAVABLE.discard(target)
    return snippet_library_from_dict(payload)


def save_snippet_library(library: SnippetLibrary, path: Path | None = None) -> Path:
    target = path or snippet_library_path()
    if target in _UNSAVABLE:
        raise SnippetLibraryUnavailableError(
            f"{target.name} could not be read when it was loaded, so it was not saved "
            "over; your snippets in it are unchanged. Restart QUILL to try again."
        )
    write_json_atomic(target, library.to_dict())
    return target


def merge_starter_pack(library: SnippetLibrary, pack_name: str) -> SnippetLibrary:
    starter = starter_pack_snippets(pack_name)
    if not starter:
        return library
    by_id = {snippet.id: snippet for snippet in library.snippets}
    for snippet in starter:
        by_id.setdefault(snippet.id, snippet)
    merged = sorted(by_id.values(), key=lambda item: item.name.lower())
    return SnippetLibrary(version=library.version, snippets=merged)


def snippet_import_conflicts(library: SnippetLibrary, incoming: SnippetLibrary) -> list[Snippet]:
    """Incoming snippets whose id is already in ``library`` with different content."""
    existing = {snippet.id: snippet for snippet in library.snippets}
    return [
        snippet
        for snippet in incoming.snippets
        if snippet.id in existing and existing[snippet.id] != snippet
    ]


def merge_imported_snippets(
    library: SnippetLibrary, incoming: SnippetLibrary, *, replace_existing: bool
) -> SnippetLibrary:
    """Merge an imported library. Same-id snippets replace only when asked to."""
    by_id = {snippet.id: snippet for snippet in library.snippets}
    for snippet in incoming.snippets:
        if replace_existing:
            by_id[snippet.id] = snippet
        else:
            by_id.setdefault(snippet.id, snippet)
    merged = sorted(by_id.values(), key=lambda item: item.name.lower())
    return SnippetLibrary(version=library.version, snippets=merged)


def search_snippets(snippets: list[Snippet], query: str) -> list[Snippet]:
    needle = query.strip().lower()
    filtered = [snippet for snippet in snippets if snippet.enabled]
    if not needle:
        return sorted(filtered, key=lambda item: item.name.lower())

    terms = SearchTerms(needle)
    exact_trigger: list[Snippet] = []
    starts_with_name: list[Snippet] = []
    tag_matches: list[Snippet] = []
    other_matches: list[Snippet] = []
    for snippet in filtered:
        trigger = snippet.trigger.lower()
        name = snippet.name.lower()
        description = snippet.description.lower()
        body = snippet.body.lower()
        tags = [tag.lower() for tag in (snippet.tags or [])]
        if trigger == needle:
            exact_trigger.append(snippet)
        elif name.startswith(needle):
            starts_with_name.append(snippet)
        elif any(needle in tag for tag in tags):
            tag_matches.append(snippet)
        elif terms.found_in_fields((name, trigger, description, body, *tags)):
            # The whole search anywhere, or every word of it in any order:
            # "notes meeting" finds "Meeting notes" (quill.core.list_search).
            other_matches.append(snippet)
    return [
        *sorted(exact_trigger, key=lambda item: item.name.lower()),
        *sorted(starts_with_name, key=lambda item: item.name.lower()),
        *sorted(tag_matches, key=lambda item: item.name.lower()),
        *sorted(other_matches, key=lambda item: item.name.lower()),
    ]


def find_snippet_by_trigger(snippets: list[Snippet], trigger: str) -> Snippet | None:
    needle = trigger.strip().lower()
    if not needle:
        return None
    for snippet in snippets:
        if snippet.enabled and snippet.trigger.lower() == needle:
            return snippet
    return None


#: A snippet's ``${time}`` has always been the 24-hour clock; only ``${date}``
#: moved, to the long date abbreviations type (one meaning for ``${date}``).
#: A plain time style other than "as before" overrides it, in snippets as in
#: abbreviations (:func:`quill.core.expansion.dates.set_plain_time_style`).
_SNIPPET_BARE_TIME = ":HH:mm"


def _date_kind(token: str) -> str:
    """``date``/``time``/``datetime`` when *token* is one for the date engine."""
    from quill.core.expansion.dates import DATE_TOKEN

    match = DATE_TOKEN.fullmatch("${" + token + "}")
    return match.group(1) if match else ""


def render_snippet_date(token: str, now: datetime | None = None) -> str:
    """The text a snippet's date or time token types, through the one date engine.

    ``${date}`` is the long date ("December 08, 2026"), the same as in an
    abbreviation; ``${date:yyyy-MM-dd}``, ``${date+7d}`` and the rest of the
    date language work here too. ``${time}`` keeps the snippet meaning, 14:30,
    unless the plain time style chooses another clock.
    """
    from quill.core.expansion.dates import plain_time_pattern, render_token

    kind = _date_kind(token)
    rest = token[len(kind) :]
    if kind == "time" and not rest.strip() and plain_time_pattern() is None:
        rest = _SNIPPET_BARE_TIME
    return render_token(kind, rest, now)


def resolve_snippet_dates(text: str, now: datetime | None = None) -> str:
    """Every date and time token in a snippet body, written out."""
    from quill.core.expansion.dates import DATE_TOKEN, DateSyntaxError

    def _one(match: re.Match[str]) -> str:
        try:
            return render_snippet_date(match.group(0)[2:-1], now)
        except DateSyntaxError:
            return match.group(0)

    return DATE_TOKEN.sub(_one, text)


def extract_placeholders(body: str) -> list[Placeholder]:
    placeholders: dict[str, Placeholder] = {}
    for match in _PLACEHOLDER_PATTERN.finditer(body):
        token = match.group(1).strip()
        if not token:
            continue
        if token == "cursor":
            placeholders.setdefault(
                token,
                Placeholder(token=token, kind="cursor", name="cursor", options=[]),
            )
            continue
        date_kind = _date_kind(token)
        if date_kind:
            kind = "time" if date_kind == "time" else "date"
            placeholders.setdefault(
                token,
                Placeholder(token=token, kind=kind, name=token, options=[]),
            )
            continue
        if ":" in token:
            kind, rest = token.split(":", 1)
            kind = kind.strip().lower()
            rest = rest.strip()
            if not rest:
                raise ValueError(
                    f"Snippet placeholder '${{{token}}}' has no name after ':' "
                    "(e.g. ${input:title}, not ${input:})"
                )
            if kind == "choice":
                options = [part.strip() for part in rest.split("|") if part.strip()]
                if not options:
                    raise ValueError(
                        f"Snippet placeholder '${{{token}}}' has no choice options "
                        "(e.g. ${choice:Yes|No})"
                    )
                placeholders.setdefault(
                    token,
                    Placeholder(token=token, kind="choice", name=rest, options=options),
                )
                continue
            if kind in {"input", "name"}:
                placeholders.setdefault(
                    token,
                    Placeholder(token=token, kind="input", name=rest, options=[]),
                )
                continue
        placeholders.setdefault(
            token,
            Placeholder(token=token, kind="input", name=token, options=[]),
        )
    return list(placeholders.values())


def render_snippet(body: str, values: dict[str, str]) -> ExpansionResult:
    placeholders_by_token = {p.token: p for p in extract_placeholders(body)}
    chunks: list[str] = []
    cursor: int | None = None
    index = 0
    for match in _PLACEHOLDER_PATTERN.finditer(body):
        chunks.append(body[index : match.start()])
        token = match.group(1).strip()
        placeholder = placeholders_by_token.get(token)
        if placeholder is None:
            chunks.append(match.group(0))
        elif placeholder.kind == "cursor":
            if cursor is None:
                cursor = len("".join(chunks))
        elif placeholder.kind in ("date", "time"):
            try:
                chunks.append(render_snippet_date(token))
            except ValueError:
                chunks.append(match.group(0))
        elif token in values:
            chunks.append(values[token])
        else:
            raise ValueError(
                f"No value supplied for snippet placeholder '{placeholder.name}' (${{{token}}})"
            )
        index = match.end()
    chunks.append(body[index:])
    text = "".join(chunks)
    if cursor is None:
        cursor = len(text)
    elif cursor > len(text):
        cursor = len(text)
    return ExpansionResult(text=text, cursor=cursor)
