"""Inkwell's own libraries: Markdown, HTML and Folders (IW-WRITE-1, IW-SEL-4).

They are libraries like any other -- read-only, in the order you set, and
overridden by any entry of your own with the same trigger -- except that they
ship inside Inkwell, so there is nothing to download and nothing to watch.
Each is off until you add it from the Libraries window, so nothing new starts
expanding in anybody's typing without a choice.

Every trigger starts with a semicolon, which nobody types at the start of a
word in prose. The entries are field-based templates (section 15): ``;link``
asks for the words and the address and writes a Markdown link from the two
answers; ``;h2`` asks for the heading. The Folders library types real paths
through ``${folder:Downloads}`` and its neighbours
(:mod:`quill.core.expansion.folders`), so ``;dl`` puts your Downloads folder
into a Save As box.

Data, kept in Python rather than in files beside it, so every build that has
the code has the libraries.
"""

from __future__ import annotations

from quill.core.abbreviations import Abbreviation
from quill.core.expansion.libraries.content import LibraryContent
from quill.core.expansion.libraries.manifest import LibraryManifest

__all__ = ["BUILTIN_KEYS", "builtin_library", "builtin_title"]

_AUTHOR = "Quill Inkwell"

#: key -> (name, description, uses, entries as (trigger, expansion, description)).
_LIBRARIES: dict[str, tuple[str, str, tuple[str, ...], tuple[tuple[str, str, str], ...]]] = {
    "markdown": (
        "Markdown",
        "Links, headings, lists, tables and emphasis in Markdown, in any program.",
        ("fields",),
        (
            (
                ";link",
                "[${field:Link text}](${field:Address=https://})",
                "A link: asks for the words and the address.",
            ),
            (
                ";img",
                "![${field:Describe the picture}](${field:Picture address})",
                "A picture with its description.",
            ),
            (";h1", "# ${field:Heading}", "A heading, level 1."),
            (";h2", "## ${field:Heading}", "A heading, level 2."),
            (";h3", "### ${field:Heading}", "A heading, level 3."),
            (";h4", "#### ${field:Heading}", "A heading, level 4."),
            (";bold", "**${cursor}**", "Bold: type the words between the marks."),
            (";ital", "*${cursor}*", "Italic: type the words between the marks."),
            (";code", "`${cursor}`", "Code in a line."),
            (
                ";block",
                "```${field:Language=}\n${cursor}\n```",
                "A block of code, with its language.",
            ),
            (";quote", "> ${field:Quotation}", "A quotation."),
            (";ul", "- ${field:First item}\n- ${cursor}", "A bulleted list."),
            (";ol", "1. ${field:First item}\n2. ${cursor}", "A numbered list."),
            (
                ";table",
                "| ${field:First column} | ${field:Second column} | ${field:Third column} |\n"
                "| --- | --- | --- |\n| ${cursor} |  |  |",
                "A table: asks for three column names.",
            ),
            (";hr", "\n---\n", "A line across, between sections."),
        ),
    ),
    "html": (
        "HTML",
        "Links, headings, lists, tables and emphasis in HTML, in any program.",
        ("fields",),
        (
            (
                ";alink",
                '<a href="${field:Address=https://}">${field:Link text}</a>',
                "A link: asks for the address and the words.",
            ),
            (
                ";aimg",
                '<img src="${field:Picture address}" alt="${field:Describe the picture}">',
                "A picture with its description, which a screen reader reads.",
            ),
            (";ah1", "<h1>${field:Heading}</h1>", "A heading, level 1."),
            (";ah2", "<h2>${field:Heading}</h2>", "A heading, level 2."),
            (";ah3", "<h3>${field:Heading}</h3>", "A heading, level 3."),
            (";ap", "<p>${cursor}</p>", "A paragraph."),
            (";astrong", "<strong>${cursor}</strong>", "Strong emphasis."),
            (";aem", "<em>${cursor}</em>", "Emphasis."),
            (
                ";aul",
                "<ul>\n  <li>${field:First item}</li>\n  <li>${cursor}</li>\n</ul>",
                "A bulleted list.",
            ),
            (
                ";aol",
                "<ol>\n  <li>${field:First item}</li>\n  <li>${cursor}</li>\n</ol>",
                "A numbered list.",
            ),
            (
                ";atable",
                "<table>\n  <caption>${field:What the table shows}</caption>\n  <tr>"
                '<th scope="col">${field:First column}</th>'
                '<th scope="col">${field:Second column}</th></tr>\n'
                "  <tr><td>${cursor}</td><td></td></tr>\n</table>",
                "A table with a caption and column headings.",
            ),
            (";abr", "<br>", "A line break."),
        ),
    ),
    "folders": (
        "Folders",
        "Your folders' real paths, for a Save As or Open box in any program.",
        ("folders",),
        (
            (";dl", "${folder:Downloads}", "Your Downloads folder."),
            (";docs", "${folder:Documents}", "Your Documents folder."),
            (";desk", "${folder:Desktop}", "Your Desktop."),
            (";pics", "${folder:Pictures}", "Your Pictures folder."),
            (";music", "${folder:Music}", "Your Music folder."),
            (";vids", "${folder:Videos}", "Your Videos folder."),
            (";home", "${folder:Home}", "Your user folder."),
            (";temp", "${folder:Temp}", "Your temporary files folder."),
        ),
    ),
}

#: Every built-in library, in the order the Libraries window offers them.
BUILTIN_KEYS: tuple[str, ...] = tuple(_LIBRARIES)

#: The version of the built-in data; raised when it changes, so an update is said.
_VERSION = "1.0.0"


def builtin_title(key: str) -> str:
    entry = _LIBRARIES.get(key)
    return entry[0] if entry else key


def builtin_library(key: str) -> LibraryContent | None:
    """Built-in library *key*, or ``None`` when there is no such library."""
    found = _LIBRARIES.get(key)
    if found is None:
        return None
    name, description, uses, rows = found
    manifest = LibraryManifest(
        name=name, version=_VERSION, author=_AUTHOR, description=description, uses=uses
    )
    entries = [
        Abbreviation(
            id=trigger.lstrip(";"),
            abbreviation=trigger,
            expansion=expansion,
            description=about,
        )
        for trigger, expansion, about in rows
    ]
    return LibraryContent(manifest=manifest, entries=entries)
