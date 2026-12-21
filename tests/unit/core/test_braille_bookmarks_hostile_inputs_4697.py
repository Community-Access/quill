"""#4697 row 3 (and #2929): braille manifest, BRF page anchors, bookmark positions.

Each helper must cope with a damaged or absurd value on its own: a non-object
manifest, a page anchor with thousands of digits, a nan/inf player position,
and a bookmark snippet sitting inside a huge run of one repeated character.
"""

from __future__ import annotations

import random
from pathlib import Path

import pytest

from quill.core import bookmark_anchor, bookmark_ops
from quill.core import braille_pack as pack
from quill.core.bookmark_anchor import BookmarkAnchor, capture_anchor, locate_anchor
from quill.core.brf_validator import KIND_PAGE_INDICATOR, validate_brf


@pytest.mark.parametrize("payload", ['["a", "list"]', '"just a string"', "42"])
def test_non_object_braille_manifest_is_not_a_crash(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, payload: str
) -> None:
    # Already fixed on main (#2643): proven here so it stays fixed.
    monkeypatch.setattr(pack.shutil, "which", lambda _name: None)
    monkeypatch.setattr(pack.importlib.util, "find_spec", lambda _name: None)
    managed = tmp_path / "braille-pack"
    managed.mkdir()
    (managed / "lou_translate.exe").write_bytes(b"x")
    (managed / "manifest.json").write_text(payload, encoding="utf-8")
    monkeypatch.setattr(pack, "managed_braille_dir", lambda: managed)
    monkeypatch.delenv("QUILL_APP_ROOT", raising=False)
    assert pack.braille_pack_version() == "unknown"


def test_page_anchor_with_thousands_of_digits_is_a_warning_not_an_abort() -> None:
    text = "first page\n---#" + "1" * 5000 + "\nsecond page\n---#2\nthird\n"
    warnings = validate_brf(text)
    assert any(w.kind == KIND_PAGE_INDICATOR for w in warnings)


def test_ordinary_page_anchors_are_still_accepted() -> None:
    text = "a\n---#1\nb\n---#2a\nc\n---#123456789\nd\n"
    assert not [w for w in validate_brf(text) if w.kind == KIND_PAGE_INDICATOR]


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_media_position_reads_as_zero(value: float) -> None:
    assert bookmark_ops.spoken_position(value) == bookmark_ops.spoken_position(0)
    assert bookmark_ops.written_position(value) == bookmark_ops.written_position(0)


def test_snippet_in_a_huge_repeated_run_resolves_without_listing_every_match(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text = "a" * 200_000
    anchor = BookmarkAnchor(offset=150_000, before="x" * 40, after="a" * 40, line=0)
    found = []
    real_find = str.find

    class _Counting(str):
        def find(self, *args: object) -> int:  # type: ignore[override]
            found.append(args)
            return real_find(self, *args)  # type: ignore[arg-type]

    position, ok = locate_anchor(_Counting(text), anchor)
    assert ok and position == 150_000
    assert len(found) <= 2  # bounded searches, not one per overlapping occurrence


def _brute_nearest(text: str, needle: str, target: int) -> int:
    hits = [i for i in range(len(text) - len(needle) + 1) if text.startswith(needle, i)]
    return min(hits, key=lambda pos: abs(pos - target)) if hits else -1


def test_nearest_occurrence_matches_the_old_exhaustive_choice() -> None:
    rng = random.Random(4697)
    for _ in range(3000):
        text = "".join(rng.choice("ab\n") for _ in range(rng.randint(0, 30)))
        needle = "".join(rng.choice("ab") for _ in range(rng.randint(1, 3)))
        target = rng.randint(-5, 40)
        assert bookmark_anchor._nearest_index(text, needle, target) == _brute_nearest(
            text, needle, target
        ), (text, needle, target)


def test_anchor_still_follows_text_moved_by_an_edit_above() -> None:
    original = "intro\n" + "filler line\n" * 5 + "Chapter Two begins here.\n"
    anchor = capture_anchor(original, original.index("Chapter Two"))
    edited = "a brand new preface paragraph\n" + original
    assert locate_anchor(edited, anchor) == (edited.index("Chapter Two"), True)
