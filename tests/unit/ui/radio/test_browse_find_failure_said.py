"""#3808: a Browse Find that fails says so, after it has said "Searching..."."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.ui.radio import browse_find


def test_a_failed_folder_search_is_spoken(monkeypatch: pytest.MonkeyPatch) -> None:
    said: list[str] = []
    submitted: dict[str, Any] = {}

    def submit(_name: str, _work: Any, *, on_success: Any, on_failure: Any) -> None:
        submitted["failure"] = on_failure

    host = SimpleNamespace(
        _find_ctrl=SimpleNamespace(GetValue=lambda: "jazz"),
        _announce=said.append,
        _tree=SimpleNamespace(GetItemText=lambda _a: "Music"),
        _node_data=lambda _a: {"node_id": "music"},
        _task_manager=SimpleNamespace(submit=submit),
    )
    monkeypatch.setattr(browse_find, "_selected_node_id", lambda _h: "music")
    monkeypatch.setattr(browse_find, "find_anchor_node", lambda _h: object())
    browse_find.on_find(host)
    assert said == ["Searching Music for jazz..."]
    assert submitted["failure"] is not None
    submitted["failure"]("radio-browse-find", OSError("The network is down"))
    assert said[-1] == "Could not search Music for jazz. The network is down."
