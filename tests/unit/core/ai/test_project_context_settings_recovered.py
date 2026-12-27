"""Synthetic projects only, no provider calls, test/build execution, or permission changes."""

import pytest

from quill.core.ai.project import Project, ProjectError
from quill.core.ai.project_context import (
    build_project_file_index,
    preview_project_attachment,
)
from quill.core.ai.project_context_draft import ProjectContextDraft
from quill.core.ai.project_run_choices import detect_project_commands
from quill.core.ai.project_run_settings import ProjectRunSettings, ProjectRunSettingsStore


def test_file_index_and_exact_selected_preview(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    (root / "source.py").write_text("old")
    (root / ".env").write_text("invisible")
    (root / "binary.txt").write_bytes(b"a\x00b")
    project = Project(root)
    index = build_project_file_index(project)
    assert [row.path for row in index.filter("source")] == ["source.py"]
    assert not index.filter(".env")
    assert preview_project_attachment(project, "source.py").text == "old"
    with pytest.raises(ProjectError):
        preview_project_attachment(project, ".env")
    with pytest.raises(ProjectError):
        preview_project_attachment(project, "binary.txt")


def test_pins_fresh_preview_and_stale_selection_refused(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    path = root / "source.py"
    path.write_text("old")
    project = Project(root)
    draft = ProjectContextDraft(project)
    pin = draft.add_file(project, "source.py", pinned=True)
    selected = draft.add_snapshot(project, "source.py", "selected passage", kind="selection")
    preview = draft.prepare(project)
    assert "old" in preview.preview.text and "selected passage" in preview.preview.text
    path.write_text("new")
    next_preview = draft.prepare(project)
    assert "new" in next_preview.preview.text and "old" not in next_preview.preview.text
    assert draft.submitted(project, next_preview)
    assert draft.items == (pin,)
    assert not draft.is_current(project, preview)
    assert selected.id != pin.id


def test_redacts_and_refuses_cross_project_and_too_large(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    other = tmp_path / "other"
    other.mkdir()
    (root / "file.txt").write_text("content")
    project = Project(root)
    draft = ProjectContextDraft(project)
    token = "sk-proj-" + "abc" * 40
    draft.add_snapshot(project, "file.txt", token, kind="heading", pinned=True)
    prepared = draft.prepare(project)
    assert token not in prepared.preview.text and prepared.preview.redaction_triggered
    with pytest.raises(ProjectError):
        draft.prepare(Project(other))
    with pytest.raises(ProjectError):
        draft.add_snapshot(project, "file.txt", "word " * 10_000, kind="selection")


def test_private_settings_optimistic_save_and_denied_command(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    other = tmp_path / "other"
    other.mkdir()
    data = tmp_path / "private"
    project = Project(root)
    store = ProjectRunSettingsStore(data, project)
    empty = store.load()
    store.save(ProjectRunSettings("pytest", "cargo build"), expected=empty)
    assert store.load().test == "pytest"
    assert store.request(project, "test").assessment.command == "pytest"
    assert ProjectRunSettingsStore(data, Project(other)).load() == ProjectRunSettings()
    with pytest.raises(ProjectError):
        store.request(Project(other), "test")
    with pytest.raises(ProjectError):
        store.save(ProjectRunSettings("pytest", ""), expected=empty)
    with pytest.raises(ProjectError):
        store.save(ProjectRunSettings("git push origin main", ""))
    assert not list(root.iterdir())


def test_settings_refuse_data_inside_project_and_bad_schema(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    project = Project(root)
    with pytest.raises(ProjectError):
        ProjectRunSettingsStore(root, project).load()
    store = ProjectRunSettingsStore(tmp_path / "private", project)
    path = store._path()
    path.parent.mkdir(parents=True)
    path.write_text('{"version":99,"test":"pytest"}')
    with pytest.raises(ProjectError):
        store.save(ProjectRunSettings("pytest", ""))
    assert path.read_text() == '{"version":99,"test":"pytest"}'


def test_private_run_settings_preserve_unknown_fields_and_corrupt_bytes(tmp_path):
    import json

    from quill.core.storage import StoreUnreadableError

    root = tmp_path / "project"
    root.mkdir()
    store = ProjectRunSettingsStore(tmp_path / "private", Project(root))
    path = store._path()
    path.parent.mkdir(parents=True)
    path.write_text(
        '{"version":1,"test":"pytest","build":"","future_field":{"keep":[1,2]}}',
        encoding="utf-8",
    )
    before = store.load()
    store.save(ProjectRunSettings("pytest", "cargo build"), expected=before)
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "version": 1,
        "test": "pytest",
        "build": "cargo build",
        "future_field": {"keep": [1, 2]},
    }
    corrupted = b'{"version":1,"test":'
    path.write_bytes(corrupted)
    with pytest.raises(StoreUnreadableError):
        store.save(ProjectRunSettings("pytest", ""))
    assert path.read_bytes() == corrupted
    assert not list(root.iterdir())


def test_private_run_settings_serialize_competing_expected_saves(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    root = tmp_path / "project"
    root.mkdir()
    project = Project(root)
    data = tmp_path / "private"
    expected = ProjectRunSettingsStore(data, project).load()
    barrier = Barrier(2)

    def save(command):
        store = ProjectRunSettingsStore(data, project)
        barrier.wait(timeout=5)
        try:
            store.save(ProjectRunSettings(command, ""), expected=expected)
        except ProjectError as error:
            assert "changed" in str(error)
            return False
        return True

    commands = ("pytest", "python -m pytest")
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = tuple(executor.map(save, commands))
    assert results.count(True) == 1
    assert ProjectRunSettingsStore(data, project).load().test == commands[results.index(True)]
    assert not list(root.iterdir())


@pytest.mark.parametrize("escaped_into_project", [False, True])
def test_private_run_settings_rechecks_a_transient_resolve(
    tmp_path, monkeypatch, escaped_into_project
):
    from pathlib import Path

    data = tmp_path / "private"
    root = (data if escaped_into_project else tmp_path) / "project"
    root.mkdir(parents=True)
    store = ProjectRunSettingsStore(data, Project(root))
    path = store._path()
    escaped = root / path.name if escaped_into_project else tmp_path / "foreign" / path.name
    original = Path.resolve
    calls = []

    def resolve(candidate, *args, **kwargs):
        if candidate == path:
            calls.append(candidate)
            if len(calls) == 1:
                return escaped
        return original(candidate, *args, **kwargs)

    monkeypatch.setattr(Path, "resolve", resolve)
    store.save(ProjectRunSettings("pytest", ""), expected=ProjectRunSettings())
    assert len(calls) >= 2
    assert store.load().test == "pytest"
    assert not escaped.exists()
    assert not list(root.iterdir())


@pytest.mark.parametrize("escaped_into_project", [False, True])
def test_private_run_settings_refuses_a_stable_escape(tmp_path, monkeypatch, escaped_into_project):
    from pathlib import Path

    data = tmp_path / "private"
    root = (data if escaped_into_project else tmp_path) / "project"
    root.mkdir(parents=True)
    store = ProjectRunSettingsStore(data, Project(root))
    path = store._path()
    escaped = root / path.name if escaped_into_project else tmp_path / "foreign" / path.name
    original = Path.resolve
    calls = []

    def resolve(candidate, *args, **kwargs):
        if candidate == path:
            calls.append(candidate)
            return escaped
        return original(candidate, *args, **kwargs)

    monkeypatch.setattr(Path, "resolve", resolve)
    with pytest.raises(ProjectError, match="private data, outside the project"):
        store.save(ProjectRunSettings("pytest", ""))
    assert calls == [path, path]
    assert data.exists() == escaped_into_project
    assert not escaped.exists()
    assert not list(root.iterdir())


def test_private_run_settings_refuses_symlink_parent_into_project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    store = ProjectRunSettingsStore(tmp_path / "private", Project(root))
    path = store._path()
    path.parent.parent.mkdir(parents=True)
    try:
        path.parent.symlink_to(root, target_is_directory=True)
    except OSError:
        pytest.skip("symlinks need developer mode on this machine")
    with pytest.raises(ProjectError, match="private data, outside the project"):
        store.save(ProjectRunSettings("pytest", ""))
    assert not list(root.iterdir())


def test_manifest_suggestions_are_not_executed_and_no_script_body_is_copied(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    (root / "package.json").write_text('{"scripts":{"test":"jest","build":"git push origin main"}}')
    (root / "pytest.ini").write_text("[pytest]\n")
    project = Project(root)
    choices = detect_project_commands(project)
    assert any(choice.command == "python -m pytest" for choice in choices)
    assert any(choice.command == "npm test" for choice in choices)
    assert not any(
        "git push" in choice.command or choice.command == "npm run build" for choice in choices
    )
    assert sorted(p.name for p in root.iterdir()) == ["package.json", "pytest.ini"]
