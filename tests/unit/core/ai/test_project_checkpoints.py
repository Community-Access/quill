"""Checkpoints and Undo Last Turn (code.md 4.5, Phase 2 gates)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.ai.change_set import ChangeSet
from quill.core.ai.checkpoints import CheckpointStore
from quill.core.ai.project import Project


@pytest.fixture
def setup(tmp_path: Path) -> tuple[Project, CheckpointStore]:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "a.py").write_text("a = 1\n", encoding="utf-8")
    (root / "b.py").write_text("b = 1\n", encoding="utf-8")
    (root / ".env").write_text("SECRET=1\n", encoding="utf-8")
    project = Project(root)
    return project, CheckpointStore(project, tmp_path / "data")


def _tree(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def test_apply_some_then_undo_is_byte_identical(setup) -> None:
    project, store = setup
    before = _tree(project.root)
    changes = ChangeSet()
    changes.propose_edit("a.py", "a = 1\n", "a = 2\n")
    changes.propose_create("new/c.py", "c = 1\n")
    changes.propose_delete("b.py", "b = 1\n")
    store.ensure_turn()
    assert changes.apply(project.resolve).ok
    store.record_after()
    store.close_turn()
    assert _tree(project.root) != before
    report = store.undo_last()
    assert report.ok, report.sentence
    after = _tree(project.root)
    # The empty folder the turn made may stay; every file is exactly as it was.
    assert after == before
    assert report.sentence.startswith("Undid turn 1.")
    assert "new/c.py" in report.removed


def test_undo_refuses_when_the_person_edited_since(setup) -> None:
    project, store = setup
    changes = ChangeSet()
    changes.propose_edit("a.py", "a = 1\n", "a = 2\n")
    store.ensure_turn()
    changes.apply(project.resolve)
    store.close_turn()
    (project.root / "a.py").write_text("a = 99  # mine\n", encoding="utf-8")
    report = store.undo_last()
    assert not report.ok
    assert report.edited_since == ("a.py",)
    assert "a.py has changed since the agent's turn" in report.sentence
    assert (project.root / "a.py").read_text(encoding="utf-8") == "a = 99  # mine\n"


def test_secrets_are_never_copied(setup) -> None:
    project, store = setup
    store.ensure_turn()
    turn = store.open_turn
    assert turn is not None and ".env" not in turn.before
    objects = store.folder / "objects"
    stored = b"".join(p.read_bytes() for p in objects.iterdir()) if objects.exists() else b""
    assert b"SECRET=1" not in stored


def test_store_lives_outside_the_project(setup) -> None:
    project, store = setup
    assert project.root not in store.folder.parents


def test_nothing_to_undo(setup) -> None:
    _project, store = setup
    report = store.undo_last()
    assert not report.ok and "no agent turn to undo" in report.sentence


def test_two_turns_undo_newest_first(setup) -> None:
    project, store = setup
    for value in ("2", "3"):
        changes = ChangeSet()
        current = (project.root / "a.py").read_text(encoding="utf-8")
        changes.propose_edit("a.py", current, f"a = {value}\n")
        store.ensure_turn()
        changes.apply(project.resolve)
        store.close_turn()
    assert store.undo_last().ok
    assert (project.root / "a.py").read_text(encoding="utf-8") == "a = 2\n"
    assert store.undo_last().ok
    assert (project.root / "a.py").read_text(encoding="utf-8") == "a = 1\n"


@pytest.mark.parametrize("seed", range(12))
def test_any_mix_of_accepted_changes_undoes_byte_for_byte(tmp_path: Path, seed: int) -> None:
    """The property behind Undo Last Turn: whatever was taken, the tree comes back exactly."""
    import random

    rng = random.Random(seed)
    root = tmp_path / "proj"
    root.mkdir()
    for n in range(4):
        newline = "\r\n" if rng.random() < 0.3 else "\n"
        lines = [f"line {n}.{i} = {rng.randint(0, 99)}" for i in range(rng.randint(3, 12))]
        (root / f"f{n}.py").write_bytes((newline.join(lines) + newline).encode("utf-8"))
    project = Project(root)
    store = CheckpointStore(project, tmp_path / "data")
    before = _tree(root)
    changes = ChangeSet()
    for n in range(4):
        if rng.random() < 0.7:
            original = project.read_text(f"f{n}.py")
            lines = original.replace("\r\n", "\n").split("\n")
            for i in rng.sample(range(len(lines) - 1), k=min(3, len(lines) - 1)):
                lines[i] = lines[i] + " # changed"
            change = changes.propose_edit(f"f{n}.py", original, "\n".join(lines))
            for hunk in change.hunks:
                hunk.accepted = rng.random() < 0.6
    if rng.random() < 0.5:
        changes.propose_create("new/made.py", "print('new')\n")
    if rng.random() < 0.3 and changes.get("f3.py") is None:
        changes.propose_delete("f3.py", project.read_text("f3.py"))
    store.ensure_turn()
    report = changes.apply(project.resolve)
    assert report.ok, report.error
    store.close_turn()
    undo = store.undo_last()
    if not undo.ok:
        assert undo.sentence == "There is no agent turn to undo in this project."
    assert _tree(root) == before


def test_undo_never_deletes_a_file_that_was_too_large_to_copy(setup) -> None:
    # #4689 row 14: a file over the copy limit had no "before" entry, so a turn
    # that shrank it looked like one that created it, and Undo deleted it.
    from quill.core.ai import checkpoints

    project, store = setup
    big = project.root / "big.txt"
    big.write_bytes(b"x" * (checkpoints.MAX_COPY_BYTES + 1))
    store.ensure_turn()
    big.write_bytes(b"small now\n")
    store.close_turn()
    report = store.undo_last()
    assert report.ok, report.sentence
    assert big.exists() and big.read_bytes() == b"small now\n"
    assert "big.txt" not in report.removed
    assert "too large" in report.sentence


def test_an_untouched_large_file_is_not_called_edited_since(setup) -> None:
    from quill.core.ai import checkpoints

    project, store = setup
    (project.root / "big.txt").write_bytes(b"x" * (checkpoints.MAX_COPY_BYTES + 1))
    changes = ChangeSet()
    changes.propose_edit("a.py", "a = 1\n", "a = 2\n")
    store.ensure_turn()
    assert changes.apply(project.resolve).ok
    store.close_turn()
    report = store.undo_last()
    assert report.ok, report.sentence
    assert (project.root / "a.py").read_text(encoding="utf-8") == "a = 1\n"
