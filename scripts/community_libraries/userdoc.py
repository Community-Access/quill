"""The user reference document for the community libraries, made from the pack data."""

from __future__ import annotations

import re

from framework import Pack, char_note, code_span


def anchor(i: int, p: Pack) -> str:
    t = f"{i}. {p.name}".lower()
    t = re.sub(r"[^\w\- ]", "", t).strip().replace(" ", "-")
    return t


def render_user_doc(packs: list[Pack]) -> str:
    """``standalone/inkwell/docs/inkwell-community-libraries.md``, exactly."""
    total = sum(len(p.entries()) for p in packs)
    L = [
        "# Quill Inkwell community libraries",
        "",
        "Ready-made sets of abbreviations for Quill Inkwell. Each one is a library you can subscribe to: its abbreviations expand like your own, and when a new version comes out it reaches you without changing anything of yours.",
        "",
        f"There are {len(packs)} libraries with {total} abbreviations in all. Subscribe only to the ones you want; each is separate.",
        "",
        "## Contents",
        "",
    ]
    L.append("- [Subscribing to a community library](#subscribing-to-a-community-library)")
    L.append("- [How the abbreviations are made](#how-the-abbreviations-are-made)")
    L.append("- [Reading the tables](#reading-the-tables)")
    L.append("- [The libraries](#the-libraries)")
    for i, p in enumerate(packs, 1):
        L.append(f"  - [{i}. {p.name}](#{anchor(i, p)})")
    L += [
        "",
        "## Subscribing to a community library",
        "",
        "1. In Inkwell, open **Abbreviations > Libraries...** (Ctrl+L).",
        "2. Choose **Community Libraries...** (Alt+M). Inkwell asks before it fetches the list from the QUILL website; nothing is fetched until you agree.",
        "3. Arrow to a library and subscribe. Its abbreviations start working straight away.",
        "",
        'Every community library is signed by QUILL, and Inkwell checks the signature before it uses one, so a changed or damaged copy is refused. Inkwell checks for a new version about once a day and tells you what changed, such as "4 new, 1 changed".',
        "",
        "Your own abbreviations always come first. If one of yours has the same trigger as a library entry, yours is the one that expands, and Inkwell tells you so. To change a library entry, open **Entries...** (Alt+E) in the Libraries window, select it and choose **Copy to My Abbreviations**; your copy wins over the original. **Remove** (Alt+R) takes a library away and never touches your own abbreviations. Section 8a of the user guide has the whole Libraries window.",
        "",
        "None of these libraries presses keys or waits, so none of them asks you to allow keys.",
        "",
        "## How the abbreviations are made",
        "",
        "**Every abbreviation starts with a semicolon**, such as `;mdash` or `;emregards`. In ordinary writing a semicolon is always followed by a space, so none of these can fire by accident in the middle of a word you are typing. It is the same rule as the Markdown, HTML and Folders libraries that come with Inkwell.",
        "",
        "**Libraries of symbols and letters** (the first eight) use the character's well-known name: `;mdash` for an em dash, `;eacute` for é, `;rarr` for →, `;eur` for €. These expand the moment you type the last letter, with no space after them, and all but the emoji also work in the middle of a word: type `caf;eacute` and you get café.",
        "",
        "**Libraries of words and templates** start with a two-letter code for the library, then a short word: `;hd` for help desk replies, `;em` for email, `;es` for Spanish. Type the code in Quick Insert to see that library's abbreviations. These expand when you type a space or punctuation after them, like most abbreviations.",
        "",
        "**Capitals follow your typing.** `;eacute` gives é and `;Eacute` gives É; `;delta` gives δ and `;Delta` gives Δ. For words, a capital first letter capitalizes each word, and all capitals give all capitals (user guide section 7).",
        "",
        '**Templates ask before they type.** Many entries ask for a name, a date or a choice in a small form, then type the finished text. Entries marked "remember" offer what you typed last time, so your name and signature fill themselves in after the first use (user guide section 6a).',
        "",
        "If an abbreviation expands when you did not want it, press Backspace straight away to put back what you typed (user guide section 9a).",
        "",
        "## Reading the tables",
        "",
        "Each table lists the abbreviation, exactly what it types, and a note. In the middle column:",
        "",
        "- `\\n` means a new line.",
        "- `${field:Name}` asks you for a value labelled Name; `${field:Name=Ana}` starts the box with Ana; `${area:...}` is a box for several lines; `${choice:Tone|Formal|Friendly}` offers a list; `${datefield:...}` asks for a date.",
        "- `${date}`, `${time}` and the forms after them type today's date or the time.",
        "- `${cursor}` is where the cursor is left afterwards.",
        "",
        "Symbols that are hard to see or hear, such as a non-breaking space, have their Unicode name in the note.",
        "",
        "## The libraries",
        "",
        "| # | Library | For | Abbreviations |",
        "| --- | --- | --- | --- |",
    ]
    for i, p in enumerate(packs, 1):
        L.append(f"| {i} | [{p.name}](#{anchor(i, p)}) | {p.who} | {len(p.entries())} |")
    L.append("")
    for i, p in enumerate(packs, 1):
        L += [
            f"### {i}. {p.name}",
            "",
            p.description,
            "",
            f"**For:** {p.who}",
            "",
            f"**Abbreviations:** {p.convention}",
            "",
        ]
        if p.intro:
            L += [p.intro.strip(), ""]
        for heading, rows in p.groups:
            if heading:
                L += [f"#### {p.name}: {heading}", ""]
            L += ["| Abbreviation | Types | Note |", "| --- | --- | --- |"]
            for trig, exp, note in rows:
                extra = char_note(exp) if (p.immediate or trig in p.symbol_triggers) else ""
                if trig in p.symbol_triggers:
                    extra = (extra + "; " if extra else "") + "expands at once, inside a word"
                n = note if not extra else f"{note} ({extra})"
                L.append(f"| `{trig}` | {code_span(exp)} | {n.replace('|', '/')} |")
            L.append("")
    return "\n".join(L)
