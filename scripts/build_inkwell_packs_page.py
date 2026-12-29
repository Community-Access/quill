"""Write the catalogue on Quill Inkwell's community libraries page from the pack data.

``docs/site/inkwell/packs/index.html`` is an authored page: its welcome, its
how-to and its little playground script are written by hand. Five regions of it
are not, because they repeat what the published libraries say, and a hand copy
of 36 libraries and 1,689 abbreviations is a copy that is wrong the first time a
library gains an entry:

- ``summary`` -- the counts in the opening ("36 libraries, 1,689 abbreviations"),
- ``examples`` -- the semicolon examples (``caf;eacute`` gives café),
- ``contents`` -- the list of groups and libraries to jump to,
- ``catalogue`` -- every library: its description, who it is for, how many
  abbreviations, how its abbreviations are made, a few to try, and the link to
  its full table in the community libraries reference,
- ``try-data`` -- the same samples as JSON, for the "Try it" box.

Each lives between ``<!-- inkwell-packs:<name>:start -->`` and
``<!-- inkwell-packs:<name>:end -->``; everything outside the markers is never
touched. The data is the pack modules in ``scripts/community_libraries/``, the
same source ``build.py`` writes ``docs/site/libraries/`` from, so the page and
the files Inkwell subscribes to cannot disagree:
``tests/unit/docs/test_inkwell_packs_page.py`` fails when a region is stale and
when the page and ``docs/site/libraries/`` disagree.

Usage::

    python scripts/build_inkwell_packs_page.py          # rewrite the regions
    python scripts/build_inkwell_packs_page.py --check  # exit 1 if stale
"""

from __future__ import annotations

import argparse
import html
import importlib
import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
_PACKS = _REPO / "scripts" / "community_libraries"
for _p in (str(_REPO), str(_PACKS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from framework import Pack  # noqa: E402
from userdoc import anchor as _reference_anchor  # noqa: E402

import build as _build  # noqa: E402  (scripts/community_libraries/build.py)

PAGE = _REPO / "docs" / "site" / "inkwell" / "packs" / "index.html"
REFERENCE = "/docs/inkwell-community-libraries.html"
REGIONS = ("summary", "examples", "contents", "catalogue", "try-data")


@dataclass(frozen=True)
class Group:
    key: str
    title: str
    blurb: str
    modules: tuple[str, ...]


#: How the page groups the libraries. Every module in build.ORDER is used once;
#: :func:`groups` raises otherwise, so a new pack module cannot be left off.
GROUPS = (
    Group(
        "symbols",
        "Symbols, letters and emoji",
        "The characters a keyboard leaves out, each by its well-known name. These expand the "
        "moment you type the last letter, with no space needed.",
        ("p_symbols",),
    ),
    Group(
        "writing",
        "Writing at work, at school and at home",
        "Replies, greetings, signatures, dates, agendas, cover letters and report comments: the "
        "sentences you type again and again, many of them asking for a name or a date before they "
        "type.",
        ("p_support", "p_work"),
    ),
    Group(
        "accessibility",
        "Accessibility",
        "The words of our own field, spelled out properly: terms and laws, every WCAG 2.2 success "
        "criterion, test findings, alt text, braille, and orientation and mobility.",
        ("p_a11y",),
    ),
    Group(
        "technical",
        "Technical writing",
        "Markdown, accessible HTML that is right the first time, and the comments a good code "
        "review is made of.",
        ("p_web",),
    ),
    Group(
        "specialist",
        "Specialist words",
        "Medical abbreviations written out, legal and formal phrases, and borrowed words with "
        "their accents where they belong.",
        ("p_specialist",),
    ),
    Group(
        "languages",
        "Languages",
        "Greetings, courtesies, letters and the everyday words with accents, for writing Spanish, "
        "French, German, Portuguese and Italian on an English keyboard.",
        ("p_lang",),
    ),
    Group(
        "family",
        "For the people the QUILL family is made for",
        "Podcasters and radio presenters, ham radio operators, weather watchers and musicians: the"
        " listeners of Quill Radio, QUILL Cast, Quill Weather and QUILL Player.",
        ("p_hobby",),
    ),
)

#: The language a library's expansions are written in, for the lang attribute.
LANGS = {"spanish": "es", "french": "fr", "german": "de", "portuguese": "pt", "italian": "it"}

#: Hand-picked samples where the first of each group is not the best showcase.
#: The generator raises for a trigger the pack does not have.
PREFERRED: dict[str, tuple[str, ...]] = {
    "typography": (";mdash", ";hellip", ";copy", ";rsquo"),
    "accented-letters": (";eacute", ";ntilde", ";ccedil", ";uuml"),
    "greek-letters": (";alpha", ";greekpi", ";delta", ";omega"),
    "currency-symbols": (";eur", ";gbp", ";jpy", ";inr"),
    "units": (";degc", ";m2", ";microg", ";ohm"),
    "emoji": (";tada", ";guidedog", ";thumbsup", ";heart"),
    "help-desk-replies": (";hdthanks", ";hdrestart", ";hdresolved"),
    "email": (";emregards", ";emthanks", ";emhope"),
    "wcag-22": (";wc1101", ";wc1403", ";wc2101", ";wcaa"),
    "spanish": (";esgracias", ";escumple", ";esmanana"),
    "french": (";frmerci", ";frbonjour", ";frtres"),
    "german": (";dedanke", ";degeburtstag", ";defuer"),
    "portuguese": (";ptobrigado", ";ptaniversario", ";ptnao"),
    "italian": (";itgrazie", ";itcompleanno", ";itperche"),
    "music-terms": (";msallegro", ";msforte", ";msdacapo", ";msflat"),
    "ham-radio": (";am73", ";amqth", ";amcq"),
}

#: The semicolon examples: (what you type, the trigger it uses, how the result
#: is made from that trigger's expansion, a sentence about it).
EXAMPLES = (
    (
        "caf;eacute",
        ";eacute",
        "inside",
        "Type it in the middle of a word and the letter lands in place.",
    ),
    (";Eacute", ";eacute", "capital", "Start with a capital and you get the capital letter."),
    (";eur", ";eur", "plain", "The currency's own code, in small letters."),
    (";delta", ";delta", "plain", "Greek letters by their English names."),
    (";tada", ";tada", "plain", "Emoji by the name your screen reader uses, near enough."),
    (
        ";esgracias",
        ";esgracias",
        "plain",
        "Spanish, French, German, Portuguese and Italian, accents and all.",
    ),
    (";hdthanks", ";hdthanks", "plain", "A whole help desk sentence from nine keys."),
)

_MAX_SAMPLE = 110
_PER_PACK = 4
_TEMPLATE = re.compile(r"\$\{([a-z]+)(?::([^}]*))?\}")


def packs_by_module() -> dict[str, list[Pack]]:
    return {name: list(importlib.import_module(name).PACKS) for name in _build.ORDER}


def groups() -> list[tuple[Group, list[Pack]]]:
    by_module = packs_by_module()
    used = [m for g in GROUPS for m in g.modules]
    if sorted(used) != sorted(by_module) or len(used) != len(set(used)):
        raise SystemExit(
            f"GROUPS must use every module in build.ORDER once: {used} vs {list(by_module)}"
        )
    return [(g, [p for m in g.modules for p in by_module[m]]) for g in GROUPS]


def reference_anchors() -> dict[str, str]:
    """Each pack's heading id in the reference document, which numbers them in build order."""
    return {p.key: _reference_anchor(i, p) for i, p in enumerate(_build.all_packs(), 1)}


def entry(pack: Pack, trigger: str) -> tuple[str, str, str]:
    for row in pack.entries():
        if row[0] == trigger:
            return row
    raise SystemExit(f"{pack.key}: no abbreviation {trigger}")


def find(trigger: str) -> tuple[Pack, tuple[str, str, str]]:
    for pack in _build.all_packs():
        for row in pack.entries():
            if row[0] == trigger:
                return pack, row
    raise SystemExit(f"no pack has {trigger}")


# -- turning an expansion into something a person can read ---------------------


def _ask_label(kind: str, arg: str) -> tuple[str, str]:
    """(visible words, what a screen reader hears before them) for a template code."""
    if kind in ("field", "area", "datefield"):
        name = arg.split(";")[0].split("=")[0].strip()
        return name, "asks for"
    if kind == "choice":
        parts = arg.split("|")
        options = parts[1:]
        shown = ", ".join(options[:-1]) + " or " + options[-1] if len(options) > 1 else parts[0]
        return shown, "asks you to choose"
    if kind == "date":
        spec = arg.split(":")[0].strip().lower()
        if spec in ("", "long", "short") or not re.match(r"^[+-]|tomorrow|yesterday|next|\d", spec):
            return "today's date", "types"
        if spec == "tomorrow":
            return "tomorrow's date", "types"
        return "a date", "types"
    if kind == "time":
        return "the time", "types"
    if kind == "clipboard":
        return "what you copied", "types"
    return "", ""


def parts(expansion: str) -> list[tuple[str, str, str]]:
    """The expansion as (kind, text, spoken prefix) pieces: kind is "text" or "ask"."""
    out: list[tuple[str, str, str]] = []
    pos = 0
    for m in _TEMPLATE.finditer(expansion):
        if m.start() > pos:
            out.append(("text", expansion[pos : m.start()], ""))
        kind, arg = m.group(1), m.group(2) or ""
        if kind != "cursor":
            shown, prefix = _ask_label(kind, arg)
            out.append(("ask", shown, prefix) if shown else ("text", m.group(0), ""))
        pos = m.end()
    if pos < len(expansion):
        out.append(("text", expansion[pos:], ""))
    return out


def plain(expansion: str) -> str:
    """For the Try it box, which shows text: a field reads as [Name]."""
    return "".join(f"[{t}]" if k == "ask" else t for k, t, _ in parts(expansion)).strip()


def _emoji(ch: str) -> bool:
    return any(unicodedata.category(c) == "So" and ord(c) > 0x2BFF for c in ch)


def types_html(pack: Pack, trigger: str, expansion: str, note: str) -> str:
    """The "Types" cell: the text, a question as a dashed box, a date or time underlined."""
    if pack.key == "emoji" or (_emoji(expansion) and len(expansion) <= 3):
        # The label is the glyph's own name; the "What it is" cell beside it
        # carries the full note, so the row does not say the whole note twice
        # (for ;tada the label is "Party popper", not "Party popper:
        # congratulations").
        name = note.split(":")[0].rstrip(".").strip()
        return (
            f'<span class="glyph-big" role="img" aria-label="{html.escape(name)}">'
            f"{html.escape(expansion)}</span>"
        )
    out = []
    for kind, text, prefix in parts(expansion):
        if kind == "ask":
            css = "fill" if prefix == "types" else "ask"
            spoken = "fills in" if prefix == "types" else prefix
            # The visually-hidden span is absolutely positioned, so a space at
            # the end of it is trailing whitespace of its own box and is
            # dropped, which can give a screen reader or braille display
            # "(asks forYour name)". Outside the span the space still separates
            # the words for a reader and collapses away visually.
            out.append(
                f'<span class="{css}"><span class="visually-hidden">({spoken}</span> '
                f'{html.escape(text)}<span class="visually-hidden">)</span></span>'
            )
        else:
            shown = html.escape(text).replace("\n", "<br>")
            if text == " ":
                shown = "&nbsp;"
            out.append(shown)
    body = "".join(out).strip() or html.escape(expansion)
    symbolic = pack.immediate or trigger in pack.symbol_triggers
    if symbolic and len(expansion) <= 3:
        return f'<code class="glyph">{body}</code>'
    return body


def samples(pack: Pack) -> list[tuple[str, str, str]]:
    if pack.key in PREFERRED:
        return [entry(pack, t) for t in PREFERRED[pack.key]]

    def fits(row: tuple[str, str, str]) -> bool:
        return "\n" not in row[1] and len(plain(row[1])) <= _MAX_SAMPLE

    picked: list[tuple[str, str, str]] = []
    for _, rows in pack.groups:
        good = [r for r in rows if fits(r)]
        if good:
            picked.append(good[0])
        if len(picked) == _PER_PACK:
            break
    if len(picked) < 3:
        rest = sorted(
            (r for r in pack.entries() if r not in picked),
            key=lambda r: (not fits(r), len(r[1])),
        )
        picked += rest[: 3 - len(picked)]
    return picked


def _code(text: str) -> str:
    """Markdown `code` spans in pack prose as HTML."""
    pieces = re.split(r"`([^`]*)`", text)
    return "".join(
        f"<code>{html.escape(p)}</code>" if i % 2 else html.escape(p) for i, p in enumerate(pieces)
    )


def _behaviour(pack: Pack) -> str:
    if pack.immediate and pack.anywhere:
        return "They expand the moment you type the last letter, even in the middle of a word."
    if pack.immediate:
        return "They expand the moment you type the last letter."
    text = "They expand when you type a space or punctuation after them."
    if pack.symbol_triggers:
        text += " The symbols among them expand at once, even inside a word."
    return text


def _n(count: int, one: str, many: str) -> str:
    return f"{count:,} {one if count == 1 else many}"


# -- the regions -----------------------------------------------------------------


def summary_html() -> str:
    packs = _build.all_packs()
    total = sum(len(p.entries()) for p in packs)
    return (
        f'<p class="pack-stats"><strong>{len(packs)} libraries</strong>, '
        f"<strong>{total:,} abbreviations</strong>, in {len(GROUPS)} groups. "
        "Every one is free, and every one is optional.</p>"
    )


def examples_html() -> str:
    rows = []
    for typed, trigger, how, why in EXAMPLES:
        pack, (_, expansion, note) = find(trigger)
        if how == "inside":
            prefix = typed[: -len(trigger)]
            result = prefix + expansion
            types = html.escape(result)
            what = f"{html.escape(prefix)} and {html.escape(note.split(':')[0].rstrip('.'))}"
        elif how == "capital":
            if len(expansion) != 1 or expansion.upper() == expansion:
                raise SystemExit(f"{trigger}: not a single small letter")
            types = f'<code class="glyph">{html.escape(expansion.upper())}</code>'
            what = "Capital " + html.escape(note.split(":")[0].rstrip("."))
        else:
            types = types_html(pack, trigger, expansion, note)
            if pack.key in LANGS:
                types = f'<span lang="{LANGS[pack.key]}">{types}</span>'
            what = html.escape(note.rstrip("."))
        rows.append(
            f'          <tr><th scope="row"><kbd>{html.escape(typed)}</kbd></th>'
            f"<td>{types}</td><td>{what}</td><td>{html.escape(why)}</td></tr>"
        )
    return "\n".join([
        '      <div class="cmp-scroll">',
        '        <table class="cmp pack-try">',
        "          <caption>Seven abbreviations from the community libraries, and what each "
        "one types</caption>",
        "          <thead><tr>"
        '<th scope="col">You type</th><th scope="col">Inkwell types</th>'
        '<th scope="col">What it is</th><th scope="col">Why it is handy</th></tr></thead>',
        "          <tbody>",
        *rows,
        "          </tbody>",
        "        </table>",
        "      </div>",
    ])


def contents_html() -> str:
    lines = ['      <ul class="pack-contents">']
    for g, packs in groups():
        lines.append(
            f'        <li><a href="#group-{g.key}">{html.escape(g.title)}</a> '
            f"({_n(len(packs), 'library', 'libraries')})"
        )
        lines.append("          <ul>")
        for p in packs:
            lines.append(f'            <li><a href="#pack-{p.key}">{html.escape(p.name)}</a></li>')
        lines.append("          </ul>")
        lines.append("        </li>")
    lines.append("      </ul>")
    return "\n".join(lines)


def _pack_html(pack: Pack, anchor: str) -> list[str]:
    count = len(pack.entries())
    lang = LANGS.get(pack.key)
    lang_attr = f' lang="{lang}"' if lang else ""
    search = " ".join(
        [pack.name, pack.description, pack.who]
        + [t for t, _, _ in samples(pack)]
        + [h for h, _ in pack.groups if h]
    )
    convention = _code(pack.convention[0].upper() + pack.convention[1:])
    lines = [
        f'        <article class="pack" id="pack-{pack.key}" aria-labelledby="pack-{pack.key}-h"'
        f' data-search="{html.escape(search.lower())}">',
        f'          <h4 id="pack-{pack.key}-h">{html.escape(pack.name)}</h4>',
        f'          <p class="pack-desc">{html.escape(pack.description)}</p>',
        '          <dl class="pack-facts">',
        f"            <div><dt>For</dt><dd>{html.escape(pack.who)}</dd></div>",
        f"            <div><dt>Abbreviations</dt><dd>{count:,}</dd></div>",
        "            <div><dt>How they are made</dt>"
        f"<dd>{convention} {_behaviour(pack)}</dd></div>",
        "          </dl>",
        '          <div class="cmp-scroll">',
        '            <table class="cmp pack-samples">',
        f"              <caption>Abbreviations to try from {html.escape(pack.name)}</caption>",
        '              <thead><tr><th scope="col">You type</th><th scope="col">Inkwell types</th>'
        '<th scope="col">What it is</th></tr></thead>',
        "              <tbody>",
    ]
    for trigger, expansion, note in samples(pack):
        lines.append(
            f'                <tr><th scope="row"><kbd>{html.escape(trigger)}</kbd></th>'
            f"<td{lang_attr}>{types_html(pack, trigger, expansion, note)}</td>"
            f"<td>{html.escape(note)}</td></tr>"
        )
    lines += [
        "              </tbody>",
        "            </table>",
        "          </div>",
        f'          <p class="pack-more"><a href="{REFERENCE}#{anchor}">All {count:,} abbreviations'
        f" in {html.escape(pack.name)}, in the community libraries reference</a></p>",
        "        </article>",
    ]
    return lines


def catalogue_html() -> str:
    anchors = reference_anchors()
    lines: list[str] = []
    for g, packs in groups():
        total = sum(len(p.entries()) for p in packs)
        # The seven groups sit inside the "The 36 libraries" band; naming each
        # made seven nested region landmarks whose names repeat the h3 directly
        # after them, so they are plain sections and the h3 (plus the contents
        # nav) is how a listener moves between groups.
        lines += [
            f'      <section class="pack-group" id="group-{g.key}">',
            f'        <h3 id="group-{g.key}-h">{html.escape(g.title)}</h3>',
            f'        <p class="intro">{html.escape(g.blurb)} '
            f"{_n(len(packs), 'library', 'libraries')}, "
            f"{_n(total, 'abbreviation', 'abbreviations')}.</p>",
        ]
        for p in packs:
            lines += _pack_html(p, anchors[p.key])
        lines.append("      </section>")
    return "\n".join(lines)


def try_data_html() -> str:
    rows = []
    for p in _build.all_packs():
        for trigger, expansion, note in samples(p):
            rows.append({
                "t": trigger,
                "x": plain(expansion),
                "n": note,
                "p": p.name,
                "w": bool(p.anywhere or trigger in p.symbol_triggers),
                "c": bool(p.immediate and len(expansion) == 1),
                "l": LANGS.get(p.key, ""),
            })
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    # Inside <script>, "</" would end the element; JSON allows "\/" in its place.
    data = data.replace("</", "<\\/")
    return f'  <script type="application/json" id="try-data">{data}</script>'


def rendered() -> dict[str, str]:
    return {
        "summary": summary_html(),
        "examples": examples_html(),
        "contents": contents_html(),
        "catalogue": catalogue_html(),
        "try-data": try_data_html(),
    }


def _markers(name: str) -> tuple[str, str]:
    return f"<!-- inkwell-packs:{name}:start -->", f"<!-- inkwell-packs:{name}:end -->"


def apply(text: str, regions: dict[str, str]) -> str:
    """*text* with each region between its markers replaced (LF line endings)."""
    text = text.replace("\r\n", "\n")
    for name in REGIONS:
        start, end = _markers(name)
        a = text.index(start) + len(start)
        b = text.index(end, a)
        # Keep the end marker's indentation.
        line_start = text.rfind("\n", 0, b) + 1
        indent = text[line_start:b] if text[line_start:b].strip() == "" else ""
        text = text[:a] + "\n" + regions[name] + "\n" + indent + text[b:]
    return text


def current() -> str:
    return PAGE.read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 if stale")
    args = parser.parse_args(argv)
    old = current()
    new = apply(old, rendered())
    if args.check:
        if old.replace("\r\n", "\n") != new:
            print(
                "docs/site/inkwell/packs/index.html is out of date. "
                "Run: python scripts/build_inkwell_packs_page.py",
                file=sys.stderr,
            )
            return 1
        print("The Inkwell community libraries page is up to date.")
        return 0
    if old != new:
        PAGE.write_text(new, encoding="utf-8", newline="\n")
        print("wrote docs/site/inkwell/packs/index.html")
    else:
        print("docs/site/inkwell/packs/index.html is up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
