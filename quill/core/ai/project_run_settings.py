"""Private project test/build preferences, never permission grants."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from quill.core.ai.command_runner import CommandAssessment, assess_command
from quill.core.ai.project import Project, ProjectError, scrub
from quill.core.ai.project_store import project_data_dir
from quill.core.file_lock import serialized_write
from quill.core.storage import read_json_strict, write_json_atomic

_STORE = "project-run-commands.json"
_SCHEMA = 1
_MAX_COMMAND = 2048
_MAX_STORE = 64 * 1024


@dataclass(frozen=True, slots=True)
class ProjectRunSettings:
    test: str = ""
    build: str = ""


@dataclass(frozen=True, slots=True)
class ProjectRunRequest:
    project_key: str
    kind: Literal["test", "build"]
    assessment: CommandAssessment


def _checked(project: Project, command: object) -> str:
    if not isinstance(command, str) or len(command) > _MAX_COMMAND:
        raise ProjectError("Enter a test or build command no longer than 2048 characters.")
    if not command.strip():
        return ""
    if any(ord(char) < 32 or ord(char) == 127 for char in command):
        raise ProjectError("Enter one command line, without control characters.")
    if scrub(command) != command:
        raise ProjectError("Do not save a command containing a possible secret.")
    assessment = assess_command(command, project.root)
    if not assessment.runnable:
        raise ProjectError(f"QUILL keeps this command for you: {assessment.kept_for_person}.")
    if assessment.command != command.strip():
        raise ProjectError("Enter the exact one-line form shown by existing command review.")
    return assessment.command


class ProjectRunSettingsStore:
    def __init__(self, data_dir: Path, project: Project) -> None:
        self._data = data_dir.resolve()
        self._project = project

    def _path(self) -> Path:
        candidate = project_data_dir(self._data, self._project) / _STORE
        # On Windows a non-strict resolve can race another writer creating
        # previously absent parents. Resolve the same candidate afresh once;
        # never use an unchecked path, even for the retry.
        for _ in range(2):
            path = candidate.resolve()
            if path.is_relative_to(self._data) and not path.is_relative_to(self._project.root):
                return path
        raise ProjectError("Run preferences must stay in private data, outside the project.")

    def _read(self) -> dict[str, object]:
        path = self._path()
        try:
            if path.stat().st_size > _MAX_STORE:
                raise ProjectError(
                    "The saved project run preferences are too large to read safely."
                )
        except FileNotFoundError:
            pass
        raw = read_json_strict(path, {"version": _SCHEMA}, expected_type=dict)
        if type(raw.get("version")) is not int or raw.get("version") != _SCHEMA:
            raise ProjectError("These project run preferences need a different version of QUILL.")
        return dict(raw)

    def load(self) -> ProjectRunSettings:
        raw = self._read()
        return ProjectRunSettings(
            _checked(self._project, raw.get("test", "")),
            _checked(self._project, raw.get("build", "")),
        )

    def save(
        self, settings: ProjectRunSettings, *, expected: ProjectRunSettings | None = None
    ) -> None:
        test, build = (
            _checked(self._project, settings.test),
            _checked(self._project, settings.build),
        )
        path = self._path()
        # Keep the strict read, optimistic comparison and atomic replacement
        # under the same cross-process lock. Another QUILL window must not
        # silently overwrite the settings it just saw changed.
        with serialized_write(path):
            if self._path() != path:
                raise ProjectError("The private preferences location changed; reopen the settings.")
            raw = self._read()
            saved = ProjectRunSettings(
                _checked(self._project, raw.get("test", "")),
                _checked(self._project, raw.get("build", "")),
            )
            if expected is not None and saved != expected:
                raise ProjectError("The project run preferences changed; reopen the settings.")
            write_json_atomic(path, {**raw, "test": test, "build": build}, base=self._data)

    def request(self, project: Project, kind: Literal["test", "build"]) -> ProjectRunRequest:
        if project.key != self._project.key:
            raise ProjectError("The project changed. Choose its own test or build command.")
        if kind not in ("test", "build"):
            raise ProjectError("Choose tests or build.")
        settings = self.load()
        command = settings.test if kind == "test" else settings.build
        if not command:
            raise ProjectError("Set the project command first.")
        assessment = assess_command(command, project.root)
        if not assessment.runnable:
            raise ProjectError(f"QUILL keeps this command for you: {assessment.kept_for_person}.")
        return ProjectRunRequest(project.key, kind, assessment)
