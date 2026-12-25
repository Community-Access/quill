"""The never-list holds however a command is spelled or launched (#4714 row 3).

Every case here proves a refusal by what did *not* happen: the command runner
is replaced by one that records, and it must record nothing.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.ai.command_runner import (
    KEPT_FOR_PERSON,
    WARN_UNREADABLE,
    AllowList,
    CommandResult,
    assess_command,
)
from quill.core.ai.project import Project
from quill.core.ai.project_task import ProjectTaskRunner

# The same kept-for-the-person commands, spelled the ways a shell forgives.
_DISGUISED = [
    "g^it pu^sh origin main",  # cmd drops the caret
    'git "push" origin main',  # quotes round the verb
    'g"i"t push',  # quotes inside the program name
    "git 'push'",  # POSIX quotes
    "git pu\\sh",  # a POSIX backslash
    'cmd /c "git push origin main"',  # a shell inside the shell
    "cmd /c g^it pu^sh",
    'sh -c "git push"',
    'powershell -Command "git push"',
    "call git push",
    "cd sub && git push",
    'git -c alias.p="pu""sh" p',
    "n^pm pub^lish",
    'twine "upload" dist/*',
    "r^eg add HKCU\\Software\\X /v Y",
    '"shutdown" /s /t 0',
    "C:\\Windows\\System32\\reg.exe add HKCU\\Software\\X",
]

# Commands whose text is not all of what runs.
_UNREADABLE = [
    "set V=push& git %V%",
    'cmd /v /c "set V=push& git !V!"',
    "V=push; git $V",
    "git $(echo pu)sh",
    "git `echo pu`sh",
    "powershell -enc ZwBpAHQAIABwAHUAcwBoAA==",
    "powershell -EncodedCommand ZwBpAHQAIABwAHUAcwBoAA==",
    "pwsh -e ZwBpAHQAIABwAHUAcwBoAA==",
    'powershell -c "iex (Get-Content run.txt)"',
    'eval "$CMD"',
    "for /f %i in (cmds.txt) do %i",
]


@pytest.mark.parametrize("command", _DISGUISED)
def test_a_disguised_never_list_command_is_still_kept_for_the_person(
    tmp_path: Path, command: str
) -> None:
    assessment = assess_command(command, tmp_path)
    assert not assessment.runnable, command
    assert assessment.kept_for_person


@pytest.mark.parametrize("command", _UNREADABLE)
def test_a_command_that_builds_itself_is_marked_unreadable(tmp_path: Path, command: str) -> None:
    assessment = assess_command(command, tmp_path)
    assert assessment.unreadable and WARN_UNREADABLE in assessment.warnings
    # Never "always allow", and never matched by a remembered prefix.
    assert not assessment.may_always_allow
    allow = AllowList(tmp_path / "data", "key")
    allow.add(command.split()[0])
    assert not allow.allows(assessment)


@pytest.mark.parametrize(
    "command", ["pytest -q", "python -m pytest tests", "npm test", "git status", "git log -3"]
)
def test_ordinary_commands_are_read_as_before(tmp_path: Path, command: str) -> None:
    assessment = assess_command(command, tmp_path)
    assert assessment.runnable and not assessment.unreadable and assessment.may_always_allow


# -- through the task, with Run Commands Without Asking on ---------------------- #


class _Ui:
    def __init__(self, answer: str = "deny") -> None:
        self.answer = answer
        self.questions: list[tuple[str, tuple[str, ...]]] = []
        self.notes: list[str] = []

    def approve_command(self, assessment: Any, question: str) -> str:
        self.questions.append((assessment.command, assessment.warnings))
        return self.answer

    def review(self, changes: Any) -> bool:
        return True

    def keep_waiting(self, seconds: float) -> bool:
        return True

    def keep_going(self, steps: int) -> bool:
        return True

    def plan_ready(self, steps: list[str]) -> None:
        pass

    def note(self, text: str) -> None:
        self.notes.append(text)

    def command_done(self, sentence: str, output: Path, ok: bool = True) -> None:
        pass

    def files_changed(self, paths: list[Path]) -> None:
        pass


class _RecordingCommands:
    """Stands where the real runner is: nothing is launched, every ask is kept."""

    def __init__(self, folder: Path) -> None:
        self.ran: list[str] = []
        self._folder = folder

    def run(self, command: str) -> CommandResult:
        self.ran.append(command)
        output = self._folder / "out.txt"
        output.write_text("ok", encoding="utf-8")
        return CommandResult(command, 0, output, 0.0)

    def stop(self) -> None:
        pass


@pytest.fixture
def bypassed(tmp_path: Path) -> tuple[ProjectTaskRunner, _Ui, _RecordingCommands]:
    root = tmp_path / "proj"
    root.mkdir()
    ui = _Ui()
    runner = ProjectTaskRunner(
        harness=object(),  # type: ignore[arg-type] - no turn is started here
        approver=object(),  # type: ignore[arg-type]
        project=Project(root),
        ui=ui,  # type: ignore[arg-type]
        data_dir=tmp_path / "data",
    )
    runner.allow_list.set_bypass(True)
    commands = _RecordingCommands(tmp_path)
    runner.commands = commands  # type: ignore[assignment]
    return runner, ui, commands


@pytest.mark.parametrize("command", _DISGUISED)
def test_the_bypass_does_not_run_a_disguised_never_list_command(bypassed, command: str) -> None:
    runner, ui, commands = bypassed
    said = runner.run_command(command, "because")
    assert said == KEPT_FOR_PERSON
    assert commands.ran == []  # the proof: nothing was launched
    assert ui.questions == []  # and nobody was asked to approve it either
    assert any(note.startswith("Not run, kept for you:") for note in ui.notes)


@pytest.mark.parametrize("command", _UNREADABLE)
def test_the_bypass_shows_an_unreadable_command_instead_of_running_it(
    bypassed, command: str
) -> None:
    runner, ui, commands = bypassed
    said = runner.run_command(command, "because")
    # Asked, with the reason on the question; the answer was no, so nothing ran.
    assert len(ui.questions) == 1 and WARN_UNREADABLE in ui.questions[0][1]
    assert commands.ran == []
    assert "did not allow this command" in said
    assert not any(note.startswith("Ran without asking") for note in ui.notes)


def test_the_bypass_still_runs_a_plain_command_and_says_so(bypassed) -> None:
    runner, ui, commands = bypassed
    runner.run_command("pytest -q", "to check")
    assert commands.ran == ["pytest -q"] and ui.questions == []
    assert any(note.startswith("Ran without asking") for note in ui.notes)


def test_an_unreadable_command_the_person_allows_runs_once_and_is_not_remembered(
    bypassed,
) -> None:
    runner, ui, commands = bypassed
    ui.answer = "always"
    runner.run_command("echo %USERNAME%", "to greet")
    assert commands.ran == ["echo %USERNAME%"]
    assert runner.allow_list.entries() == []
