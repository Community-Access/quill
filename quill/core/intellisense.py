from __future__ import annotations

import re
from dataclasses import dataclass

from quill.core.spellcheck import suggest_words
from quill.core.tagging import (
    build_markdown_insertion,
    search_html_tag_choices,
    search_markdown_tag_choices,
)

_ASCII_WORD_PATTERN = re.compile(r"[A-Za-z][A-Za-z']*")


@dataclass(frozen=True, slots=True)
class IntellisenseContext:
    replacement_start: int
    replacement_end: int
    fragment: str
    mode: str


@dataclass(frozen=True, slots=True)
class IntellisenseSuggestion:
    label: str
    inserted_text: str
    caret_offset: int
    kind: str


def collect_document_words(text: str) -> set[str]:
    if text.isascii():
        return {match.group(0).lower() for match in _ASCII_WORD_PATTERN.finditer(text)}

    words: set[str] = set()
    start: int | None = None
    for index, char in enumerate(text):
        if start is None:
            if char.isalpha():
                start = index
        elif not _is_word_character(char):
            words.add(text[start:index].lower())
            start = None
    if start is not None:
        words.add(text[start:].lower())
    return words


def extract_intellisense_context(text: str, cursor: int) -> IntellisenseContext | None:
    if cursor < 0 or cursor > len(text):
        return None
    line_start = text.rfind("\n", 0, cursor) + 1
    line_prefix = text[line_start:cursor]

    html_marker = line_prefix.rfind("<")
    if html_marker >= 0:
        after_marker = line_prefix[html_marker + 1 :]
        if ">" not in after_marker:
            replacement_start = line_start + html_marker + 1
            if (
                replacement_start < cursor
                and text[replacement_start : replacement_start + 1] == "/"
            ):
                replacement_start += 1
            fragment = text[replacement_start:cursor]
            return IntellisenseContext(
                replacement_start=replacement_start,
                replacement_end=cursor,
                fragment=fragment,
                mode="html",
            )

    replacement_start = cursor
    while replacement_start > line_start and _is_word_character(text[replacement_start - 1]):
        replacement_start -= 1
    while replacement_start < cursor and not text[replacement_start].isalpha():
        replacement_start += 1
    fragment = text[replacement_start:cursor]
    if not fragment:
        return None
    return IntellisenseContext(
        replacement_start=replacement_start,
        replacement_end=cursor,
        fragment=fragment,
        mode="word",
    )


def build_intellisense_suggestions(
    text: str,
    cursor: int,
    dictionary: set[str],
    *,
    limit: int = 8,
) -> tuple[IntellisenseContext | None, list[IntellisenseSuggestion]]:
    context = extract_intellisense_context(text, cursor)
    if context is None:
        return None, []

    fragment = context.fragment.strip()
    if not fragment:
        return context, []

    suggestions: list[IntellisenseSuggestion] = []
    seen: set[tuple[str, str]] = set()

    def add_suggestion(kind: str, label: str, inserted_text: str, caret_offset: int) -> None:
        key = (kind, inserted_text.lower())
        if key in seen:
            return
        seen.add(key)
        suggestions.append(
            IntellisenseSuggestion(
                label=label,
                inserted_text=inserted_text,
                caret_offset=caret_offset,
                kind=kind,
            )
        )

    if context.mode == "html":
        for tag in search_html_tag_choices(fragment):
            add_suggestion(
                "html",
                f"HTML tag: {tag}",
                f"{tag}>",
                len(tag) + 1,
            )

    for choice in search_markdown_tag_choices(fragment):
        result = build_markdown_insertion(choice, "")
        add_suggestion(
            "markdown",
            f"Markdown: {choice}",
            result.inserted_text,
            result.caret_offset,
        )

    for word in suggest_words(fragment, dictionary, limit=limit):
        # Label is just the word: word predictions dominate the list, so a
        # "Word: " prefix makes a screen reader announce "Word" before every
        # item when arrowing. The kind ("word") still distinguishes it; the
        # rarer HTML/Markdown suggestions keep their prefixes to disambiguate.
        add_suggestion("word", word, word, len(word))

    return context, suggestions[:limit]


def _is_word_character(character: str) -> bool:
    return character.isalpha() or character == "'"


def extract_code_context(text: str, cursor: int) -> IntellisenseContext | None:
    """The identifier being typed in code: letters, digits and underscores."""
    if cursor < 0 or cursor > len(text):
        return None
    start = cursor
    while start > 0 and (text[start - 1].isalnum() or text[start - 1] == "_"):
        start -= 1
    fragment = text[start:cursor]
    if not fragment or fragment[0].isdigit():
        return None
    return IntellisenseContext(
        replacement_start=start, replacement_end=cursor, fragment=fragment, mode="code"
    )


def build_code_suggestions(
    text: str, cursor: int, alias: str, *, limit: int = 8
) -> tuple[IntellisenseContext | None, list[IntellisenseSuggestion]]:
    """Layer 1: the file's own names for the identifier under the caret.

    Each suggestion's ``kind`` is the code kind ("function", "keyword"...),
    which :func:`spoken_suggestion` says after the name.
    """
    from quill.core.code_names import complete_code_names

    context = extract_code_context(text, cursor)
    if context is None:
        return None, []
    names = complete_code_names(text, cursor, context.fragment, alias, limit=limit)
    return context, [
        IntellisenseSuggestion(
            label=item.name, inserted_text=item.name, caret_offset=len(item.name), kind=item.kind
        )
        for item in names
    ]


def spoken_suggestion(suggestion: IntellisenseSuggestion) -> str:
    """What is said for one row: the name, then its kind when it is code."""
    from quill.core.code_names import CODE_KINDS

    if suggestion.kind in CODE_KINDS:
        return f"{suggestion.label}, {suggestion.kind}"
    return suggestion.label


def suggestions_status(suggestions: list[IntellisenseSuggestion]) -> str:
    """What is said when the list opens: the count, then the first row."""
    from quill.core.code_names import CODE_KINDS

    first = suggestions[0]
    if first.kind in CODE_KINDS:
        noun = "suggestion" if len(suggestions) == 1 else "suggestions"
        return f"{len(suggestions)} {noun}. {spoken_suggestion(first)}"
    return f"{len(suggestions)} prediction(s). {first.label}"
