"""Folder and show names with ' (' in them survive the tree-label round trip (#3809)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.ui.radio.browse_podcast_actions import selected_name


def _dialog(text: str, data: Any) -> Any:
    tree = SimpleNamespace(GetSelection=lambda: object(), GetItemText=lambda _n: text)
    return SimpleNamespace(_tree=tree, _node_data=lambda _n: data)


@pytest.mark.parametrize(
    ("text", "data", "expected"),
    [
        ("Tech (news) (3)", {"label": "Tech (news)"}, "Tech (news)"),
        ("Tech (news)", {"label": "Tech (news)"}, "Tech (news)"),
        ("Tech (news) (3)", None, "Tech (news)"),
        ("Plain (12)", None, "Plain"),
        ("Plain", None, "Plain"),
    ],
)
def test_the_name_keeps_parentheses_that_belong_to_it(text: str, data: Any, expected: str) -> None:
    assert selected_name(_dialog(text, data)) == expected
