"""Pack data for Inkwell's community libraries, checked with Inkwell's own code.

Each ``p_*.py`` module beside this one lists its packs as :class:`Pack`
values; ``build.py`` turns them into the files the QUILL site serves
(``docs/site/libraries/``) and the user reference document
(``standalone/inkwell/docs/inkwell-community-libraries.md``).
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from quill.core.abbreviations import Abbreviation  # noqa: E402
from quill.core.expansion.libraries.builtin import BUILTIN_KEYS, builtin_library  # noqa: E402
from quill.core.expansion.libraries.content import parse_library_bytes  # noqa: E402
from quill.core.expansion.libraries.publish import uses_of  # noqa: E402
from quill.core.expansion.template_fill import template_problems  # noqa: E402

TRIGGER = re.compile(r"^;[a-z0-9]+$")
AUTHOR = "QUILL community"


@dataclass
class Pack:
    key: str  # library id, and the file name's stem
    name: str
    description: str
    who: str
    convention: str
    groups: list[tuple[str, list[tuple[str, str, str]]]]
    immediate: bool = False
    anywhere: bool = False
    intro: str = ""
    notes: str = ""  # accuracy notes, kept with the data for the next review
    version: str = "1.0.0"
    symbol_triggers: tuple[str, ...] = ()  # entries that expand at once, inside a word

    def entries(self) -> list[tuple[str, str, str]]:
        return [e for _, rows in self.groups for e in rows]

    @property
    def file_name(self) -> str:
        return f"{self.key}.inkwell-library.json"

    def library_json(self) -> dict[str, object]:
        rows: list[dict[str, object]] = []
        for trig, exp, note in self.entries():
            row: dict[str, object] = {
                "id": trig[1:],
                "abbreviation": trig,
                "expansion": exp,
                "description": note,
            }
            if self.immediate or trig in self.symbol_triggers:
                row["immediate"] = True
            if self.anywhere or trig in self.symbol_triggers:
                row["anywhere"] = True
            rows.append(row)
        abbrs = [
            Abbreviation(id=trig[1:], abbreviation=trig, expansion=exp)
            for trig, exp, _ in self.entries()
        ]
        manifest: dict[str, object] = {
            "name": self.name,
            "version": self.version,
            "author": AUTHOR,
            "description": self.description,
        }
        uses = list(uses_of(abbrs))
        if uses:
            manifest["uses"] = uses
        return {"manifest": manifest, "abbreviations": rows}

    def library_bytes(self) -> bytes:
        """The file exactly as it is published (and signed): UTF-8, LF, two-space indent."""
        text = json.dumps(self.library_json(), indent=2, ensure_ascii=False) + "\n"
        return text.encode("utf-8")


def builtin_triggers() -> dict[str, str]:
    found = {}
    for key in BUILTIN_KEYS:
        lib = builtin_library(key)
        assert lib is not None
        for e in lib.entries:
            found[e.abbreviation] = f"built-in {lib.manifest.name}"
    return found


def validate(packs: list[Pack]) -> list[str]:
    """Every problem with *packs*: trigger shape, duplicates, prefixes, templates, parsing."""
    problems: list[str] = []
    owners: dict[str, str] = dict(builtin_triggers())
    keys: set[str] = set()
    for pack in packs:
        if pack.key in keys:
            problems.append(f"{pack.key}: library id used twice")
        keys.add(pack.key)
        seen_exp: dict[str, str] = {}
        for trig, exp, note in pack.entries():
            if not TRIGGER.match(trig):
                problems.append(f"{pack.key}: bad trigger {trig!r}")
            if trig in owners:
                problems.append(f"{pack.key}: {trig} duplicates {owners[trig]}")
            owners[trig] = pack.key
            for p in template_problems(exp):
                problems.append(f"{pack.key}: {trig}: {p}")
            if not note.strip():
                problems.append(f"{pack.key}: {trig} has no note")
            if "${key:" in exp or "${wait:" in exp:
                problems.append(f"{pack.key}: {trig} uses keys or waits")
            if exp in seen_exp and len(exp) > 1:
                problems.append(f"{pack.key}: {trig} same expansion as {seen_exp[exp]}")
            seen_exp[exp] = trig
        content = parse_library_bytes(pack.library_bytes())
        if content.skipped or len(content.entries) != len(pack.entries()):
            problems.append(f"{pack.key}: library parse skipped {content.skipped}")
    trigs = sorted(owners)
    for i, a in enumerate(trigs):
        for b in trigs[i + 1 :]:
            if not b.startswith(a):
                break
            problems.append(f"prefix: {a} ({owners[a]}) is the start of {b} ({owners[b]})")
    return problems


def code_span(text: str) -> str:
    """*text* as a Markdown code span that survives backticks and table pipes."""
    shown = text.replace("\n", "\\n").replace("|", "\\|")
    longest = max((len(m) for m in re.findall(r"`+", shown)), default=0)
    fence = "`" * (longest + 1)
    pad = " " if shown.startswith("`") or shown.endswith("`") or longest else ""
    return f"{fence}{pad}{shown}{pad}{fence}"


def char_note(exp: str) -> str:
    """For a short symbol expansion, its Unicode code point(s) and name."""
    chars = list(exp)
    if len(chars) > 3 or any(c.isascii() and c.isalnum() for c in chars) and len(chars) > 1:
        return ""
    parts = []
    for c in chars:
        if c.isascii() and not c.isspace():
            continue
        try:
            name = unicodedata.name(c).lower()
        except ValueError:
            name = "unnamed"
        parts.append(f"U+{ord(c):04X} {name}")
    return "; ".join(parts)
