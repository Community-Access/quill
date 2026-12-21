from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import regex as regex_module

from quill.core.error_codes import CodedError
from quill.stability.safe_regex import RegexTimeoutError, safe_finditer, safe_subn


@dataclass(frozen=True, slots=True)
class SearchOptions:
    case_sensitive: bool = False
    whole_word: bool = False
    use_regex: bool = False
    wildcard: bool = False


class SearchPatternError(CodedError):
    code = "QUILL-SEARCH-PATTERN-INVALID"


def find_matches_cached(
    owner: Any,
    text: str,
    query: str,
    options: SearchOptions,
) -> list[tuple[int, int]]:
    """Reuse matches for unchanged document, query and options."""
    document = getattr(owner, "document", None)
    cache_key = (document, text, query, options)
    if getattr(owner, "_find_match_cache_key", None) == cache_key:
        return getattr(owner, "_find_match_cache_matches", [])
    matches = find_matches(text, query, options)
    owner._find_match_cache_key = cache_key
    owner._find_match_cache_matches = matches
    return matches


def find_matches(
    text: str,
    query: str,
    options: SearchOptions | None = None,
) -> list[tuple[int, int]]:
    options = options or SearchOptions()
    if not query:
        return []
    pattern = _pattern(query, options)
    try:
        if options.use_regex or options.wildcard:
            flags = 0 if options.case_sensitive else re.IGNORECASE
            return [
                (match.start(), match.end()) for match in safe_finditer(pattern, text, flags=flags)
            ]
        flags = 0 if options.case_sensitive else re.IGNORECASE
        return [(match.start(), match.end()) for match in re.finditer(pattern, text, flags)]
    except RegexTimeoutError as error:
        raise SearchPatternError(str(error)) from error
    except regex_module.error as error:
        raise SearchPatternError(_friendly_regex_error(error)) from error
    except re.error as error:
        raise SearchPatternError(_friendly_regex_error(error)) from error


def replace_all(
    text: str,
    query: str,
    replacement: str,
    options: SearchOptions | None = None,
) -> tuple[str, int]:
    options = options or SearchOptions()
    if not query:
        return text, 0
    pattern = _pattern(query, options)
    # Only a regular-expression search treats the replacement as a template
    # (``\1``, ``\g<name>``). Everywhere else it is the text the user typed: a
    # string handed to ``sub`` would turn ``C:\new`` into a line break and make
    # ``\1`` raise, so it goes in through a function, which ``sub`` never expands.
    template: str | Callable[[Any], str] = (
        replacement if options.use_regex else (lambda _match: replacement)
    )
    try:
        if options.use_regex or options.wildcard:
            flags = 0 if options.case_sensitive else re.IGNORECASE
            return safe_subn(pattern, template, text, flags=flags)
        flags = 0 if options.case_sensitive else re.IGNORECASE
        return re.subn(pattern, template, text, flags=flags)
    except RegexTimeoutError as error:
        raise SearchPatternError(str(error)) from error
    except regex_module.error as error:
        raise SearchPatternError(_friendly_regex_error(error)) from error
    except re.error as error:
        raise SearchPatternError(_friendly_regex_error(error)) from error


def _pattern(query: str, options: SearchOptions) -> str:
    if options.use_regex:
        base = query
    elif options.wildcard:
        base = _wildcard_to_regex(query)
    else:
        base = re.escape(query)
    if options.whole_word:
        # Grouped, so the boundaries hold every alternative of a regex such as
        # "cat|dog", not only the first and the last (#4714 row 30). Leading
        # global flags like "(?i)" stay in front: inside the group they are an
        # error.
        flags = _LEADING_GLOBAL_FLAGS.match(base)
        head = flags.group(0) if flags else ""
        return rf"{head}\b(?:{base[len(head) :]})\b"
    return base


_LEADING_GLOBAL_FLAGS = re.compile(r"(?:\(\?[aiLmsux]+\))*")


def _wildcard_to_regex(query: str) -> str:
    pieces: list[str] = []
    for character in query:
        if character == "*":
            pieces.append(".*?")
        elif character == "?":
            pieces.append(".")
        else:
            pieces.append(re.escape(character))
    return "".join(pieces)


def _friendly_regex_error(error: re.error) -> str:
    message = str(error)
    pos = error.pos if getattr(error, "pos", None) is not None else None
    if "unterminated subpattern" in message or "missing )" in message:
        if pos is not None:
            return (
                f"The opening parenthesis at character {pos + 1} "
                "does not have a closing parenthesis."
            )
        return (
            "The search pattern has an opening parenthesis "
            "that does not have a closing parenthesis."
        )
    if "unterminated character set" in message or "missing ]" in message:
        if pos is not None:
            return (
                f"The character class starting at character {pos + 1} is missing a closing bracket."
            )
        return "The search pattern has a character class that is missing a closing bracket."
    if "nothing to repeat" in message:
        if pos is not None:
            return f"The repeat marker at character {pos + 1} has nothing to repeat."
        return "A repeat marker has nothing to repeat."
    if "bad escape" in message:
        return "The search pattern uses an invalid escape sequence."
    if "invalid group reference" in message:
        return "The replacement refers to a capture group that the search pattern does not define."
    return "The regular expression is invalid."
