"""Project diagnostics from actual completed authorized command output.

Only located GCC/Clang and MSBuild-style diagnostics are interpreted.
Unsupported output is not a passing test/build verdict. Everything else
remains in the existing command output document.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from quill.core.ai.command_runner import CommandResult
from quill.core.ai.project import Project, ProjectError, scrub
from quill.core.problems.model import CheckReport, Problem, normalize_severity

_GCC = re.compile(
    r"^(?P<path>.+?):(?P<line>[1-9][0-9]{0,8}):(?P<col>[1-9][0-9]{0,8}):\s*"
    r"(?P<severity>fatal error|error|warning|note):\s*(?P<message>.+)$"
)
_MS = re.compile(
    r"^(?P<path>.+?)\((?P<line>[1-9][0-9]{0,8}),(?P<col>[1-9][0-9]{0,8})\):\s*"
    r"(?P<severity>fatal error|error|warning|note)\s*(?P<message>.+)$"
)
_MAX_OUTPUT = 2_000_000
_MAX_PROBLEMS = 200


@dataclass(frozen=True, slots=True)
class ProblemRun:
    id: str
    project_key: str
    report: CheckReport


def _relative(project: Project, raw: str) -> str:
    if not raw or any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        return ""
    try:
        candidate = Path(raw)
        if candidate.is_absolute():
            relative = candidate.relative_to(project.root).as_posix()
        else:
            relative = raw.replace("\\", "/")
        path = project.resolve(relative)
        if not path.is_file():
            return ""
        rel = project.relative(path)
        # A path containing known secret material must never be shown.
        return rel if scrub(rel) == rel else ""
    except (ProjectError, OSError, ValueError, RuntimeError):
        return ""


def problem_run(project: Project, run_id: str, result: CommandResult, output: str) -> ProblemRun:
    """Use the already-read output from the existing real command runner."""
    problems = []
    seen: set[tuple[str, int, int, str, str]] = set()
    notes = []
    if result.could_not_start:
        notes.append("The command could not start. No project check completed.")
    elif result.stopped or result.exit_code is None:
        notes.append("The command did not finish. Results may be incomplete.")
    else:
        notes.append(f"The command exited with code {result.exit_code}.")
    bounded = output[-_MAX_OUTPUT:]
    if len(bounded) < len(output):
        notes.append("Only the end of the command output was examined.")
    for line in bounded.splitlines():
        if len(line) > 4096:
            continue
        match = _GCC.match(line.strip()) or _MS.match(line.strip())
        if match is None:
            continue
        path = _relative(project, match.group("path"))
        severity = normalize_severity(match.group("severity"))
        message = scrub(match.group("message"))[:500]
        number, column = int(match.group("line")), int(match.group("col"))
        key = path, number, column, severity, message
        if key in seen:
            continue
        seen.add(key)
        problems.append(Problem(number, column, severity, message, "Command", path))
        if len(problems) == _MAX_PROBLEMS:
            notes.append("Only the first 200 recognized diagnostics are shown.")
            break
    if not problems:
        notes.append("No located diagnostic format recognized; read the full output for results.")
    return ProblemRun(
        run_id,
        project.key,
        CheckReport(
            "Project command",
            tuple(problems),
            ("Command diagnostics",) if problems else (),
            tuple(notes),
        ),
    )


def problem_destination(project: Project, run: ProblemRun, problem: Problem) -> Path | None:
    """Resolve current verified project-relative location before editor jump."""
    if run.project_key != project.key or problem not in run.report.problems or not problem.document:
        return None
    try:
        path = project.resolve(problem.document)
        if path.is_file() and project.relative(path) == problem.document:
            return path
    except (ProjectError, OSError, ValueError, RuntimeError):
        pass
    return None
