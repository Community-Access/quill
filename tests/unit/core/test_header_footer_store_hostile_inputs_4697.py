"""#4697 row 9: a stored start page number that is absurd costs only itself."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.header_footer_store import MAX_START_PAGE, HeaderFooterStore


def _load(tmp_path: Path, start: object) -> HeaderFooterStore:
    path = tmp_path / "header_footer.json"
    path.write_text(
        json.dumps({"doc": {"header_left": "Kept", "start_page_number": start}}),
        encoding="utf-8",
    )
    return HeaderFooterStore.load(path)


@pytest.mark.parametrize(
    "start", [float("inf"), float("-inf"), float("nan"), "abc", [3], {"n": 1}, None, True]
)
def test_unreadable_start_page_keeps_the_entry_and_starts_at_one(
    tmp_path: Path, start: object
) -> None:
    # json.dumps writes the bare Infinity/NaN tokens Python's reader accepts.
    spec = _load(tmp_path, start).get("doc")
    assert spec is not None
    assert spec.header_left == "Kept"
    assert spec.start_page_number == 1


def test_huge_start_page_is_clamped_to_what_the_dialog_offers(tmp_path: Path) -> None:
    spec = _load(tmp_path, 10**200).get("doc")
    assert spec is not None and spec.start_page_number == MAX_START_PAGE


def test_ordinary_start_page_is_kept(tmp_path: Path) -> None:
    spec = _load(tmp_path, 7).get("doc")
    assert spec is not None and spec.start_page_number == 7
