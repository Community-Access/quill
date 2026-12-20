"""Opening a workspace snapshot checks it before closing documents (#4690 row 34)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.ui.main_frame_sessions import SessionsMixin


def _host(closed: list[str], status: list[str]):
    return SimpleNamespace(
        _wx=SimpleNamespace(),
        _set_status=status.append,
        _can_close_all_documents=lambda: closed.append("asked") or True,
        _announce=lambda m: None,
        _open_documents_from_session=lambda *a, **k: closed.append("opened"),
        _recent_sessions=[],
        settings=SimpleNamespace(recent_files_limit=5),
        _refresh_sessions_menu=lambda: None,
    )


@pytest.mark.parametrize("content", ["{not json", "[]", "{}", '{"documents": "x"}'])
def test_unreadable_snapshot_leaves_documents_alone(tmp_path: Path, content: str) -> None:
    target = tmp_path / "bad.quill-session.json"
    target.write_text(content, encoding="utf-8")
    closed: list[str] = []
    status: list[str] = []
    SessionsMixin.open_session(_host(closed, status), target)
    assert closed == []
    assert "not a readable snapshot" in status[-1]


def test_empty_document_list_is_still_honoured(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "empty.quill-session.json"
    target.write_text(json.dumps({"documents": []}), encoding="utf-8")
    closed: list[str] = []
    status: list[str] = []
    monkeypatch.setattr("quill.ui.main_frame_sessions.add_recent_session", lambda *a, **k: [])
    SessionsMixin.open_session(_host(closed, status), target)
    assert closed == ["asked", "opened"]
