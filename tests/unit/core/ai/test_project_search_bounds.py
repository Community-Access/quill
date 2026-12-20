"""Project search should report refused or interrupted searches distinctly."""

from unittest.mock import Mock

import pytest
import regex

from quill.core.ai.project import Project, ProjectError
from quill.core.ai.project_tools import _search


def test_search_timeout_has_an_action(tmp_path, monkeypatch):
    (tmp_path / "notes.txt").write_text("chapter one", encoding="utf-8")
    project = Project(tmp_path)
    pattern = Mock()
    pattern.search.side_effect = TimeoutError
    monkeypatch.setattr(regex, "compile", Mock(return_value=pattern))
    with pytest.raises(ProjectError, match="timed out.*simpler"):
        _search(project, {"query": "chapter", "regex": True})
    assert 0 < pattern.search.call_args.kwargs["timeout"] <= 1


def test_search_limits_pattern_before_reading(tmp_path):
    with pytest.raises(ProjectError, match="shorter"):
        _search(Project(tmp_path), {"query": "a" * 1025, "regex": True})


@pytest.mark.parametrize("use_pattern", [False, True])
def test_project_search_retains_line_and_literal_behavior(tmp_path, use_pattern):
    (tmp_path / "notes.txt").write_text("intro\nChapter.\nChapter!", encoding="utf-8")
    result = _search(Project(tmp_path), {"query": "chapter.", "regex": use_pattern})
    assert "notes.txt:2: Chapter." in result
    assert ("notes.txt:3:" in result) == use_pattern
