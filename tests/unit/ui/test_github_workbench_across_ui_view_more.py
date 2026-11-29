"""After View More the selection stays on the row it was pressed on (GX16)."""

from __future__ import annotations

from typing import Any

import pytest

pytest.importorskip("wx")

from quill.core.github import across  # noqa: E402
from quill.ui.workbench_frame import NodeRef  # noqa: E402
from tests.unit.ui.test_github_workbench_across_ui import (  # noqa: E402
    _choose,
    _fake_fetch,
    _go,
    bench,  # noqa: F401 - the fixture
)


def test_the_selected_row_is_still_selected_after_view_more(bench, monkeypatch) -> None:  # noqa: F811
    provider = bench.provider
    _choose("o/one", "o/two", "o/three")
    asked: list[dict[str, Any]] = []
    monkeypatch.setattr(across, "fetch_across", _fake_fetch(asked))
    _go(bench, NodeRef("", "across_issues"))

    # The second repository's row, not the first: a reset to the top would show.
    index = next(i for i, r in enumerate(bench.rows) if r.repo == "o/one" and r.title == "Slow")
    assert index > 0
    bench.focus_row(index)
    chosen = bench.rows[index]

    provider._do_across_view_more(None, chosen)

    assert asked[-1]["per_repo_limits"] == {"o/one": 60}
    assert bench.selected_row() is not None
    assert bench.selected_row().key == chosen.key
    assert bench.selected_indices() == [index]
