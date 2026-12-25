"""local_git: file names git would quote, and conflict text that looks like a marker (#2692).

The repository here is a disposable one under ``tmp_path``.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from quill.core import local_git as lg


class _Result:
    def __init__(self, proc: subprocess.CompletedProcess[str]) -> None:
        self.returncode = proc.returncode
        self.stdout = proc.stdout
        self.stderr = proc.stderr


def _runner(args: list[str], *, cwd: str, timeout_seconds: float = 30.0) -> _Result:
    # UTF-8, as the production runner (safe_subprocess) decodes.
    proc = subprocess.run(
        args,
        cwd=cwd,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout_seconds,
    )
    return _Result(proc)


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, capture_output=True, check=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-b", "main")
    _git(root, "config", "user.email", "test@example.com")
    _git(root, "config", "user.name", "Test")
    (root / "a.txt").write_text("one\n", encoding="utf-8")
    _git(root, "add", "a.txt")
    _git(root, "commit", "-m", "initial")
    return root


@pytest.mark.parametrize("name", ["café notes.md", "résumé.txt", "my chapter.md", "日本語.md"])
def test_status_gives_a_name_the_staging_commands_accept(repo: Path, name: str) -> None:
    (repo / name).write_text("text\n", encoding="utf-8")

    status = lg.get_status(str(repo), runner=_runner)
    assert [change.path for change in status.changes] == [name]

    lg.stage_file(str(repo), status.changes[0].path, runner=_runner)
    staged = lg.get_status(str(repo), runner=_runner)
    assert [(c.path, c.staged_code) for c in staged.changes] == [(name, "A")]


def test_a_rename_reports_the_new_name_only(repo: Path) -> None:
    _git(repo, "mv", "a.txt", "été.txt")

    status = lg.get_status(str(repo), runner=_runner)

    assert [(c.path, c.staged_code) for c in status.changes] == [("été.txt", "R")]


def test_line_form_output_is_unquoted_too() -> None:
    """A runner that answers without ``-z`` still yields usable names."""
    porcelain = '?? "caf\\303\\251 notes.md"\nR  old.txt -> "new name.txt"\n M plain.txt\n'

    assert lg._status_entries(porcelain) == [
        ("??", "café notes.md"),
        ("R ", "new name.txt"),
        (" M", "plain.txt"),
    ]


_SETEXT = """intro
<<<<<<< HEAD
My Title
========

mine
=======
Their Title
===========

theirs
>>>>>>> feature
outro
"""


def test_a_setext_underline_does_not_end_my_side() -> None:
    (hunk,) = lg.parse_conflict_hunks(_SETEXT)

    assert hunk.ours == ("My Title", "========", "", "mine")
    assert hunk.theirs == ("Their Title", "===========", "", "theirs")
    assert lg.resolve_conflict_hunks(_SETEXT, ["ours"]) == (
        "intro\nMy Title\n========\n\nmine\noutro\n"
    )
    assert lg.resolve_conflict_hunks(_SETEXT, ["theirs"]) == (
        "intro\nTheir Title\n===========\n\ntheirs\noutro\n"
    )


_DIFF3 = """intro
<<<<<<< HEAD
mine
||||||| 1a2b3c4
original
=======
theirs
>>>>>>> feature
outro
"""


def test_the_common_ancestor_is_kept_apart_from_my_side() -> None:
    (hunk,) = lg.parse_conflict_hunks(_DIFF3)

    assert hunk.ours == ("mine",)
    assert hunk.base == ("original",)
    assert hunk.theirs == ("theirs",)
    assert lg.resolve_conflict_hunks(_DIFF3, ["ours"]) == "intro\nmine\noutro\n"
    assert lg.resolve_conflict_hunks(_DIFF3, ["both"]) == "intro\nmine\ntheirs\noutro\n"


def test_a_block_that_never_closes_is_left_as_text() -> None:
    text = "before\n<<<<<<< HEAD\nmine\n=======\ntheirs\n"

    assert lg.parse_conflict_hunks(text) == []
    assert lg.resolve_conflict_hunks(text, []) == text


def test_a_real_diff3_conflict_resolves_to_my_side(repo: Path) -> None:
    _git(repo, "config", "merge.conflictStyle", "diff3")
    _git(repo, "checkout", "-b", "feature")
    (repo / "a.txt").write_text("feature\n", encoding="utf-8")
    _git(repo, "commit", "-am", "feature")
    _git(repo, "checkout", "main")
    (repo / "a.txt").write_text("main\n", encoding="utf-8")
    _git(repo, "commit", "-am", "main")
    subprocess.run(["git", "merge", "feature"], cwd=repo, capture_output=True)

    assert lg.list_conflicted_files(str(repo), runner=_runner) == ["a.txt"]
    text = (repo / "a.txt").read_text(encoding="utf-8")
    (hunk,) = lg.parse_conflict_hunks(text)

    assert hunk.base == ("one",)
    assert lg.resolve_conflict_hunks(text, ["ours"]) == "main\n"
