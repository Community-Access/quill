"""Folds follow their section through an edit, or are dropped (#3223).

A fold used to be ``(start, end)`` and nothing else. Both editors kept them
that way, so both forgot a fold the moment a character was typed above it --
and, worse, could hand a fold to whichever section slid into the old offsets.
"""

from __future__ import annotations

from quill.core.code_folding import FoldSet, extract_foldable_regions

DOC = "# One\nalpha\n\n# Two\nbeta\n\n# Three\ngamma\n"


def _regions(text: str):
    return extract_foldable_regions(text, "markdown")


def _fold(folds: FoldSet, text: str, label: str) -> None:
    regions = _regions(text)
    folds.sync(text, regions)
    region = next(r for r in regions if r.label == label)
    folds.add((region.start, region.end))
    folds.sync(text, regions)


def _folded_labels(folds: FoldSet, text: str) -> list[str]:
    regions = _regions(text)
    folds.sync(text, regions)
    return [r.label for r in regions if (r.start, r.end) in folds]


def test_a_fold_stays_on_its_section_when_text_is_typed_above_it() -> None:
    folds = FoldSet()
    _fold(folds, DOC, "Two")
    edited = "A new opening paragraph.\n\n" + DOC
    assert _folded_labels(folds, edited) == ["Two"]


def test_a_fold_stays_on_its_section_when_the_section_itself_is_edited() -> None:
    folds = FoldSet()
    _fold(folds, DOC, "Two")
    edited = DOC.replace("beta", "beta, and a good deal more than beta")
    assert _folded_labels(folds, edited) == ["Two"]


def test_deleting_a_section_does_not_pass_its_fold_to_the_next_one() -> None:
    """Sections of equal length, so the old offsets name a real region afterwards."""
    text = "# Aaa\nxxxx\n# Bbb\nyyyy\n# Ccc\nzzzz\n"
    folds = FoldSet()
    _fold(folds, text, "Aaa")
    without_first = text[len("# Aaa\nxxxx\n") :]
    regions = _regions(without_first)
    # The stale key is a real region's key now: this is the trap.
    assert any((r.start, r.end) in set(folds) for r in regions)
    assert _folded_labels(folds, without_first) == []
    assert len(folds) == 0


def test_a_retitled_heading_is_safely_unfolded() -> None:
    folds = FoldSet()
    _fold(folds, DOC, "Two")
    assert _folded_labels(folds, DOC.replace("# Two", "# Second")) == []


def test_same_named_sections_are_told_apart_by_their_contents() -> None:
    text = "## Notes\nfirst\n\n## Notes\nsecond\n"
    folds = FoldSet()
    regions = _regions(text)
    second = regions[1]
    folds.add((second.start, second.end))
    folds.sync(text, regions)

    # A third "Notes" arrives above: the fold is still on the one saying "second".
    edited = "## Notes\nnew\n\n" + text
    regions = _regions(edited)
    folds.sync(edited, regions)
    folded = [edited[r.start : r.end] for r in regions if (r.start, r.end) in folds]
    assert folded == ["## Notes\nsecond\n"]


def test_same_named_sections_keep_their_order_when_one_is_edited() -> None:
    text = "## Notes\nfirst\n\n## Notes\nsecond\n"
    folds = FoldSet()
    regions = _regions(text)
    folds.add((regions[1].start, regions[1].end))
    folds.sync(text, regions)

    edited = text.replace("second", "second, revised")
    regions = _regions(edited)
    folds.sync(edited, regions)
    assert [(r.start, r.end) in folds for r in regions] == [False, True]


def test_a_fold_that_cannot_be_told_apart_is_dropped_not_guessed() -> None:
    text = "## Notes\nfirst\n\n## Notes\nsecond\n"
    folds = FoldSet()
    regions = _regions(text)
    folds.add((regions[1].start, regions[1].end))
    folds.sync(text, regions)

    # Its contents changed *and* a namesake appeared: nothing identifies it now.
    edited = "## Notes\nnew\n\n" + text.replace("second", "rewritten")
    assert folds.sync(edited, _regions(edited)) == 1
    assert len(folds) == 0


def test_it_is_still_a_set_of_start_end_pairs() -> None:
    folds = FoldSet()
    _fold(folds, DOC, "One")
    regions = _regions(DOC)
    assert folds == {(regions[0].start, regions[0].end)}
    folds.discard((regions[0].start, regions[0].end))
    assert folds == set()
    folds.sync(DOC, regions)
    assert folds == set()


def test_a_fenced_block_fold_follows_the_block() -> None:
    text = "# Code\n\n```python\nprint(1)\n```\n\ntail\n"
    folds = FoldSet()
    regions = _regions(text)
    fence = next(r for r in regions if r.level == 0)
    folds.add((fence.start, fence.end))
    folds.sync(text, regions)

    edited = "intro\n\n" + text
    regions = _regions(edited)
    folds.sync(edited, regions)
    fence = next(r for r in regions if r.level == 0)
    assert (fence.start, fence.end) in folds
