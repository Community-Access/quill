"""Clipman exports (``.clipdb`` from ``clipman --export`` or File > Export, and JSON).

Format, read from Clipman's own source (the Windows app's
``ClipDatabaseFile.cs`` and ``ClipStore.cs``, and the cross-platform
``ClipmanCli/internal/clipdb/codec.go``, ``internal/model/model.go`` and
``internal/template/resolver.go``):

- ``.clipdb`` is ``CLIPDB1`` followed by gzip, or bare gzip, around a JSON
  database; ``CLIPDB2`` is the same encrypted with the history password.
- The JSON is ``{"Version", "UpdatedUnixMs", "Entries": [...], "Deleted"}``;
  an entry has ``Id``, ``Text``, ``Name``, ``Group``, ``Pinned``,
  ``IsTemplate`` and timestamps.
- A template entry's ``{{name}}`` variables (``year_full``,
  ``month_name_full``, ``day_of_month`` and the rest) resolve at paste time;
  an unknown name is left as written.

Clipman is clipboard history first, so only **named** entries come across --
the name is how a person finds a saved piece of text there -- and they come
across for **Quick Insert only**: a name was never something anyone typed, and
making "Address" fire whenever someone types the word would be a surprise.
Unnamed history is counted in one remark, not listed. The text export
(``.txt``) carries no names, so it is refused with that explanation, and an
encrypted export is refused rather than asking for a password here.
"""

from __future__ import annotations

import re
import zlib

from quill.core.expansion.importers._text import (
    DAY,
    DAY_PADDED,
    HOUR12,
    HOUR12_PADDED,
    HOUR24,
    HOUR24_PADDED,
    MINUTE,
    MINUTE_PADDED,
    MONTH_NAME,
    MONTH_NUMBER,
    MONTH_PADDED,
    MONTH_SHORT,
    SECOND,
    SECOND_PADDED,
    WEEKDAY,
    WEEKDAY_SHORT,
    YEAR,
    YEAR_SHORT,
    DatePart,
    as_text,
    decode_text,
    literal,
    load_json,
    normalise_newlines,
    part,
    render_date_parts,
)
from quill.core.expansion.importers.model import (
    MAX_FILE_BYTES,
    EntrySkipped,
    ImportedEntry,
    ImportRefusedError,
    ImportReport,
    SkipKind,
    literal_notes,
    unsupported,
)

FORMAT_NAME = "Clipman"

_COMPRESSED_MAGIC = b"CLIPDB1"
_ENCRYPTED_MAGIC = b"CLIPDB2"
_GZIP_MAGIC = b"\x1f\x8b"

#: A compressed export may unpack to this much, and no more.
_MAX_UNPACKED_BYTES = 4 * MAX_FILE_BYTES

#: Clipman's own ceiling on entries in one database.
_MAX_SOURCE_ENTRIES = 100_000

_VARIABLE = re.compile(r"\{\{([A-Za-z0-9_]+)\}\}")

#: Clipman variables that are a date or time part Inkwell can type.
_DATE_VARIABLES: dict[str, str] = {
    "year_full": YEAR,
    "month_name": MONTH_NAME,
    "month_name_full": MONTH_NAME,
    "day_of_month": DAY,
    "day_of_month_padded": DAY_PADDED,
    "hour_12_padded": HOUR12_PADDED,
    "minute_padded": MINUTE_PADDED,
    "year_short": YEAR_SHORT,
    "month_name_short": MONTH_SHORT,
    "month_num": MONTH_NUMBER,
    "month_num_padded": MONTH_PADDED,
    "day_name_full": WEEKDAY,
    "day_name_short": WEEKDAY_SHORT,
    "hour_24": HOUR24,
    "hour_24_padded": HOUR24_PADDED,
    "hour_12": HOUR12,
    "minute": MINUTE,
    "second": SECOND,
    "second_padded": SECOND_PADDED,
}

#: Every name Clipman resolves (resolver.go), so an unknown one stays literal.
_KNOWN = frozenset({
    *_DATE_VARIABLES,
    "utc_offset",
    "time_zone",
    "time_zone_short",
    "os_name",
    "os_version",
    "username",
})


def looks_like(document: object) -> bool:
    return isinstance(document, dict) and isinstance(document.get("Entries"), list)


def _gunzip(data: bytes, source_name: str) -> bytes:
    inflater = zlib.decompressobj(16 + zlib.MAX_WBITS)
    try:
        out = inflater.decompress(data, _MAX_UNPACKED_BYTES + 1)
    except zlib.error as exc:
        raise ImportRefusedError(f"{source_name} is a damaged Clipman export.") from exc
    if len(out) > _MAX_UNPACKED_BYTES or inflater.unconsumed_tail:
        raise ImportRefusedError(
            f"{source_name} unpacks to more than any snippet library needs, so it was not read."
        )
    return out


def _unpack(data: bytes, source_name: str) -> bytes:
    if data.startswith(_ENCRYPTED_MAGIC):
        raise ImportRefusedError(
            f"{source_name} is protected with a Clipman history password. In Clipman, "
            "export again and choose to export without a password, then import that file."
        )
    if data.startswith(_COMPRESSED_MAGIC):
        return _gunzip(data[len(_COMPRESSED_MAGIC) :], source_name)
    if data.startswith(_GZIP_MAGIC):
        return _gunzip(data, source_name)
    return data


def _template(text: str) -> str:
    """A template's text in Inkwell syntax, or :class:`EntrySkipped`."""
    parts: list[DatePart] = []
    position = 0
    for match in _VARIABLE.finditer(text):
        parts.append(literal(text[position : match.start()]))
        position = match.end()
        name = match.group(1).lower()
        if name in _DATE_VARIABLES:
            parts.append(part(_DATE_VARIABLES[name]))
        elif name == "username":
            parts.append(literal("${username}"))
        elif name in _KNOWN:
            raise EntrySkipped(
                SkipKind.UNSUPPORTED, unsupported(f"the Clipman variable {{{{{name}}}}}")
            )
        else:
            parts.append(literal(match.group(0)))
    parts.append(literal(text[position:]))
    rendered, problem = render_date_parts(parts)
    if problem:
        raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported(problem))
    return rendered


def parse(data: bytes, *, source_name: str) -> ImportReport:
    """Every named entry in one Clipman export."""
    if source_name.lower().endswith(".txt"):
        raise ImportRefusedError(
            f"{source_name} is Clipman's text export, which has no entry names. In "
            "Clipman, export as .clipdb or JSON instead."
        )
    text, encoding_warning = decode_text(_unpack(data, source_name), source_name)
    report = ImportReport(format_name=FORMAT_NAME, source_name=source_name)
    if encoding_warning:
        report.warn(encoding_warning)
    document = load_json(text, source_name)
    if not isinstance(document, dict) or not looks_like(document):
        raise ImportRefusedError(f"{source_name} is not a Clipman export.")
    entries = document["Entries"]
    if len(entries) > _MAX_SOURCE_ENTRIES:
        raise ImportRefusedError(
            f"{source_name} has more than {_MAX_SOURCE_ENTRIES:,} entries, more than "
            "Clipman itself keeps."
        )
    unnamed = 0
    for number, row in enumerate(entries, start=1):
        if not isinstance(row, dict):
            continue
        name = " ".join(as_text(row.get("Name")).split())
        body = normalise_newlines(as_text(row.get("Text")))
        if not name:
            unnamed += 1
            continue
        ref = f"entry {number}" + (f" ({as_text(row.get('Id'))})" if row.get("Id") else "")
        if row.get("IsTemplate") is True:
            try:
                expansion = _template(body)
            except EntrySkipped as problem:
                report.skip(ref, name, problem.kind, problem.reason)
                continue
        else:
            expansion = body
        report.add(
            ImportedEntry(
                trigger=name,
                expansion=expansion,
                source_ref=ref,
                quick_insert_only=True,
                source_group=as_text(row.get("Group")),
                notes=literal_notes(body),
            )
        )
    if unnamed:
        report.warn(
            f"{unnamed} clipboard history entr{'y' if unnamed == 1 else 'ies'} without "
            "a name were left out. Name an entry in Clipman to bring it across."
        )
    return report
