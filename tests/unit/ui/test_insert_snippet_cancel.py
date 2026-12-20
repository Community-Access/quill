"""Cancelling the Insert Snippet picker is not "No snippets available" (#4690 row 17)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.snippets import Snippet, SnippetLibrary
from quill.ui.main_frame import MainFrame


@pytest.mark.parametrize(
    ("snips", "expected"),
    [
        (
            [Snippet(id="a", name="a", trigger=";a", body="x")],
            "Insert snippet cancelled",
        ),
        ([], "No snippets available. Open Manage Snippets to add one."),
    ],
)
def test_picker_cancel_vs_empty(snips: list[Snippet], expected: str) -> None:
    status: list[str] = []
    frame = SimpleNamespace(
        _prompt_for_snippet=lambda: None,
        _snippet_library=SnippetLibrary(version=1, snippets=snips),
        _set_status=status.append,
    )
    MainFrame.insert_snippet(frame)
    assert status == [expected]
