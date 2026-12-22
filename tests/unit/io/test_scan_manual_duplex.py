from pathlib import Path

import pytest

from quill.io.scanning.manual_duplex import plan_manual_duplex


def test_manual_duplex_interleaves_passes():
    front = [Path("front-1"), Path("front-2")]
    back = [Path("back-1"), Path("back-2")]
    plan = plan_manual_duplex(front, back)
    assert plan.paths == (
        Path("front-1"),
        Path("back-1"),
        Path("front-2"),
        Path("back-2"),
    )


def test_manual_duplex_can_reverse_back_from_bottom():
    plan = plan_manual_duplex(
        [Path("front-1"), Path("front-2")],
        [Path("back-a"), Path("back-b")],
        back_from_bottom=True,
    )
    assert plan.paths == (
        Path("front-1"),
        Path("back-b"),
        Path("front-2"),
        Path("back-a"),
    )


def test_manual_duplex_rejects_count_mismatch():
    with pytest.raises(ValueError, match="differ"):
        plan_manual_duplex([Path("front-1")], [])
