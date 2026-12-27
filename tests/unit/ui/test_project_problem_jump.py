"""Only navigate when the actual opened editor matches the verified path."""

from types import SimpleNamespace

from quill.core.ai.project import Project
from quill.ui.project_problem_jump import open_verified_problem


def test_open_verified_problem_checks_actual_editor_and_exact_coordinates(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    file = root / "file.py"
    file.write_text("one\ntwo")
    other = tmp_path / "file.py"
    other.write_text("different")
    project = Project(root)
    calls = []
    editor = SimpleNamespace(
        _problems_path=lambda: other,
        _problems_text=lambda: "different",
        _problems_go_to_line=lambda *args: calls.append(args),
    )
    opened = []
    assert not open_verified_problem(project, file, 2, 1, editor, opened.append)
    assert opened == [file] and not calls
    editor._problems_path = lambda: file
    editor._problems_text = lambda: "one\ntwo"
    assert open_verified_problem(project, file, 2, 1, editor, opened.append)
    assert calls == [("one\ntwo", 2, 1)]
    assert not open_verified_problem(project, other, 1, 1, editor, opened.append)
    assert opened == [file, file]
