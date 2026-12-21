"""find_references stays correct and linear on text other people wrote (#2962)."""

from __future__ import annotations

import random
import re
import time

import pytest

from quill.core.github.collab_links import _strip_code, find_references

# The pre-fix regexes, kept here as the oracle for the single-pass rewrite.
_OLD_URL = re.compile(
    r"https://github\.com/([A-Za-z0-9][\w.-]*)/([\w.-]+)/(issues|pull|discussions)/(\d+)"
)
_OLD_SHORT = re.compile(r"(?<![\w/#])(?:([A-Za-z0-9][\w.-]*/[\w.-]+))?#(\d+)\b")
_OLD_FENCE = re.compile(r"```.*?```|`[^`\n]*`", re.S)


def _old_find(text: str, here: str) -> list[tuple[str, str, int]]:
    kind_words = {"issues": "issue", "pull": "pull_request", "discussions": "discussion"}
    plain = _OLD_FENCE.sub(" ", text or "")
    found: dict[tuple[str, int], tuple[str, str, int]] = {}
    for owner, name, kind, number in _OLD_URL.findall(plain):
        key = (f"{owner}/{name}".casefold(), int(number))
        found.setdefault(key, (kind_words[kind], f"{owner}/{name}", int(number)))
    for repo, number in _OLD_SHORT.findall(_OLD_URL.sub(" ", plain)):
        where = repo or here
        key = (where.casefold(), int(number))
        found.setdefault(key, ("ref", where, int(number)))
    return list(found.values())


def test_references_in_ordinary_text() -> None:
    text = (
        "Fixes #12, see octo/cat#7 and https://github.com/a/b/pull/3. "
        "Not `#99` and not\n```\n#100\n```\nbut #12 again, foo/#5 and x#6."
    )
    assert find_references(text, "me/here") == [
        ("pull_request", "a/b", 3),
        ("ref", "me/here", 12),
        ("ref", "octo/cat", 7),
    ]


@pytest.mark.parametrize("seed", range(6))
def test_matches_the_old_regexes_on_random_text(seed: int) -> None:
    rng = random.Random(seed)
    alphabet = [
        "a",
        "b",
        "Z",
        "1",
        "9",
        ".",
        "-",
        "_",
        "/",
        "#",
        "`",
        "```",
        " ",
        "\n",
        "owner/repo",
    ]
    for _ in range(400):
        text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 60)))
        assert find_references(text, "me/here") == _old_find(text, "me/here"), repr(text)


def test_repository_prefix_at_the_limit_still_resolves() -> None:
    repo = "o" * 39 + "/" + "r" * 100
    assert find_references(f"see {repo}#4", "x/y") == [("ref", repo, 4)]


@pytest.mark.parametrize(
    "hostile",
    [
        "a." * 60_000,
        "word-" * 60_000,
        "```" + "x " * 60_000,
        "`a " * 60_000,
        "``` ``` `" * 30_000,
        "#1" * 60_000,
    ],
    ids=["dots", "hyphens", "unclosed-fence", "unmatched-ticks", "fences", "hashes"],
)
def test_long_hostile_text_is_scanned_in_linear_time(hostile: str) -> None:
    started = time.perf_counter()
    find_references(hostile, "me/here")
    assert time.perf_counter() - started < 3.0


def test_strip_code_replaces_closed_spans_and_keeps_unclosed_ticks() -> None:
    assert _strip_code("a `b` c") == "a   c"
    assert _strip_code("a ```x\ny``` c") == "a   c"
    assert _strip_code("a `b\nc` d") == "a `b\nc` d"
