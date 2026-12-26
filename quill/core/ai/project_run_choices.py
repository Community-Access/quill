"""Conservative project test/build command suggestions from bounded manifests."""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass
from typing import Literal

from quill.core.ai.command_runner import assess_command
from quill.core.ai.project import Project, ProjectError, scrub

_MAX_MANIFEST = 64 * 1024


@dataclass(frozen=True, slots=True)
class ProjectRunChoice:
    kind: Literal["test", "build"]
    command: str
    source: str


def _text(project: Project, relative: str) -> str:
    try:
        path = project.resolve(relative)
        if not path.is_file() or path.stat().st_size > _MAX_MANIFEST:
            return ""
        with path.open("rb") as stream:
            raw = stream.read(_MAX_MANIFEST + 1)
        if len(raw) > _MAX_MANIFEST or project.resolve(relative) != path:
            return ""
        return raw.decode("utf-8-sig")
    except (ProjectError, OSError, UnicodeError, ValueError):
        return ""


def detect_project_commands(project: Project) -> tuple[ProjectRunChoice, ...]:
    result: list[ProjectRunChoice] = []

    def add(kind: Literal["test", "build"], command: str, source: str) -> None:
        if assess_command(command, project.root).runnable:
            choice = ProjectRunChoice(kind, command, source)
            if choice not in result:
                result.append(choice)

    pytest_ini = _text(project, "pytest.ini")
    if "[pytest]" in pytest_ini:
        add("test", "python -m pytest", "pytest.ini")
    raw = _text(project, "pyproject.toml")
    if raw:
        try:
            data = tomllib.loads(raw)
            tool = data.get("tool", {})
            if isinstance(tool, dict) and isinstance(tool.get("pytest"), dict):
                add("test", "python -m pytest", "pyproject.toml")
        except tomllib.TOMLDecodeError:
            pass
    raw = _text(project, "package.json")
    if raw:
        try:
            data = json.loads(raw)
            scripts = data.get("scripts") if isinstance(data, dict) else None
            if isinstance(scripts, dict):
                for kind in ("test", "build"):
                    script = scripts.get(kind)
                    # Never copy script text into a command. A dangerous or
                    # unreviewable script is not a recommendation. The real
                    # broker still reviews any explicit command invocation.
                    if isinstance(script, str) and script.strip() and scrub(script) == script:
                        assessment = assess_command(script, project.root)
                        if assessment.runnable:
                            if kind == "test":
                                add("test", "npm test", "package.json")
                            else:
                                add("build", "npm run build", "package.json")
        except (ValueError, RecursionError):
            pass
    if _text(project, "Cargo.toml"):
        add("test", "cargo test", "Cargo.toml")
        add("build", "cargo build", "Cargo.toml")
    if _text(project, "go.mod"):
        add("test", "go test ./...", "go.mod")
        add("build", "go build ./...", "go.mod")
    dotnet = [
        rel
        for rel, _path in project.files(5001)
        if "/" not in rel and rel.endswith(".csproj") and _text(project, rel)
    ]
    if len(dotnet) == 1:
        # No manifest filename enters the shell command.
        add("test", "dotnet test", ".csproj")
        add("build", "dotnet build", ".csproj")
    return tuple(result)
