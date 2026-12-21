from __future__ import annotations

import re
from bisect import bisect_right
from dataclasses import dataclass

CONTROLLED_VOCABULARY: dict[str, str] = {
    "utilize": "use",
    "leverage": "use",
    "aforementioned": "earlier",
    "commence": "start",
    "terminate": "end",
    "in order to": "to",
}


@dataclass(frozen=True, slots=True)
class PlainLanguageIssue:
    phrase: str
    suggestion: str
    line: int
    column: int


def lint_plain_language(
    text: str,
    vocabulary: dict[str, str] | None = None,
) -> list[PlainLanguageIssue]:
    # An empty vocabulary is a caller asking for no phrases, not for the
    # defaults (#4714 row 27): only None means "use the built-in list".
    phrase_map = CONTROLLED_VOCABULARY if vocabulary is None else vocabulary
    issues: list[PlainLanguageIssue] = []
    line_starts: list[int] | None = None
    for phrase, suggestion in phrase_map.items():
        pattern = re.compile(rf"\b{re.escape(phrase)}\b", re.IGNORECASE)
        for match in pattern.finditer(text):
            if line_starts is None:
                line_starts = _line_starts(text)
            line, column = _line_column_for_offset(line_starts, match.start())
            issues.append(
                PlainLanguageIssue(
                    phrase=match.group(0),
                    suggestion=suggestion,
                    line=line,
                    column=column,
                )
            )
    issues.sort(key=lambda issue: (issue.line, issue.column, issue.phrase.lower()))
    return issues


def _line_starts(text: str) -> list[int]:
    """Where each line begins, found once per lint (#4714 row 27): counting the
    whole prefix again for every match made a long document cost matches x
    length."""
    return [0, *(match.end() for match in re.finditer("\n", text))]


def _line_column_for_offset(line_starts: list[int], offset: int) -> tuple[int, int]:
    index = bisect_right(line_starts, offset) - 1
    return index + 1, offset - line_starts[index] + 1
