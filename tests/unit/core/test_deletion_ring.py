from __future__ import annotations

from quill.core.deletion_ring import DeletionRing, removed_span


def test_removed_span_finds_contiguous_deletion() -> None:
    assert removed_span("hello world", "ho world") == "ell"
    assert removed_span("hello world", "hello") == " world"
    assert removed_span("hello world", " world") == "hello"


def test_removed_span_handles_no_change_and_insertions() -> None:
    assert removed_span("abc", "abc") == ""
    assert removed_span("abc", "abXc") == ""  # insertion, not a deletion
    assert removed_span("", "") == ""


def test_removed_span_whole_string() -> None:
    assert removed_span("gone", "") == "gone"


def test_ring_newest_first_and_capped() -> None:
    ring = DeletionRing(max_entries=3)
    ring.record("one")
    ring.record("two")
    ring.record("three")
    ring.record("four")
    assert ring.entries() == ["four", "three", "two"]
    assert ring.most_recent() == "four"


def test_ring_ignores_empty_and_collapses_repeats() -> None:
    ring = DeletionRing()
    ring.record("")
    assert ring.is_empty()
    ring.record("x")
    ring.record("x")
    assert ring.entries() == ["x"]


def test_ring_clear() -> None:
    ring = DeletionRing()
    ring.record("a")
    ring.clear()
    assert ring.is_empty()
    assert ring.most_recent() is None


def _naive_removed_span(before: str, after: str) -> str:
    """The character-by-character original, kept as the reference answer."""
    if len(after) >= len(before):
        return ""
    prefix = 0
    while prefix < len(after) and before[prefix] == after[prefix]:
        prefix += 1
    suffix = 0
    max_suffix = min(len(after) - prefix, len(before) - prefix)
    while suffix < max_suffix and before[-1 - suffix] == after[-1 - suffix]:
        suffix += 1
    return before[prefix : len(before) - suffix]


def test_removed_span_agrees_with_the_character_walk() -> None:
    """#2841: the slice comparison returns exactly what the old walk did,
    including repeated text where prefix and suffix could overlap."""
    import random

    rng = random.Random(2841)
    for _ in range(500):
        before = "".join(rng.choice("ab\n") for _ in range(rng.randint(0, 40)))
        start = rng.randint(0, len(before))
        end = rng.randint(start, len(before))
        after = before[:start] + before[end:]
        assert removed_span(before, after) == _naive_removed_span(before, after)


def test_removed_span_on_a_large_buffer_across_chunk_edges() -> None:
    """#2841: a delete near the end of a big buffer, and one straddling the
    64 KB chunk boundary, still return the right text."""
    line = "The quick brown fox jumps over the lazy dog.\n"
    before = line * 200_000  # about 9 MB
    cut = len(before) - 3 * len(line)
    after = before[:cut] + before[cut + len(line) :]
    assert removed_span(before, after) == line
    small = line * 2_000  # past one chunk, small enough for the reference walk
    for edge in (64 * 1024 - 2, 64 * 1024, len(small) - 64 * 1024 - 1):
        after = small[:edge] + small[edge + 5 :]
        assert removed_span(small, after) == _naive_removed_span(small, after)
