"""Bounded explicit project context picker and exact redacted file preview."""

from __future__ import annotations

from dataclasses import dataclass

from quill.core.ai.project import Project, ProjectError, scrub

MAX_ATTACHMENT_BYTES = 32 * 1024
MAX_ATTACHMENT_CHARS = 12_000
_MAX_INDEX = 5000
_MAX_MATCHES = 200


@dataclass(frozen=True, slots=True)
class ProjectFileChoice:
    path: str
    size: int


@dataclass(frozen=True, slots=True)
class ProjectFileIndex:
    rows: tuple[ProjectFileChoice, ...]
    truncated: bool

    def filter(self, query: str) -> tuple[ProjectFileChoice, ...]:
        needle = query.replace("\\", "/").casefold()
        return tuple(row for row in self.rows if needle in row.path.casefold())[:_MAX_MATCHES]


def build_project_file_index(project: Project) -> ProjectFileIndex:
    rows = []
    seen = set()
    files = project.files(_MAX_INDEX + 1)
    for relative, _path in files[:_MAX_INDEX]:
        try:
            target = project.resolve(relative)
            canonical = project.relative(target)
            if canonical in seen or not target.is_file() or scrub(canonical) != canonical:
                continue
            size = target.stat().st_size
            if any(ord(ch) < 32 or ord(ch) == 127 for ch in canonical):
                continue
            rows.append(ProjectFileChoice(canonical, size))
            seen.add(canonical)
        except (ProjectError, OSError, ValueError):
            continue
    return ProjectFileIndex(
        tuple(sorted(rows, key=lambda row: row.path.casefold())), len(files) > _MAX_INDEX
    )


def project_file_choices(project: Project, query: str = "") -> tuple[ProjectFileChoice, ...]:
    return build_project_file_index(project).filter(query)


@dataclass(frozen=True, slots=True)
class ProjectAttachment:
    path: str
    text: str
    redacted: bool


def preview_project_attachment(project: Project, relative: str) -> ProjectAttachment:
    path = project.resolve(relative)
    if not path.is_file():
        raise ProjectError("Choose a project file.")
    canonical = project.relative(path)
    try:
        if project.resolve(canonical) != path or path.stat().st_size > MAX_ATTACHMENT_BYTES:
            raise ProjectError("That file is too large or changed; choose a smaller file.")
        with path.open("rb") as stream:
            data = stream.read(MAX_ATTACHMENT_BYTES + 1)
        if len(data) > MAX_ATTACHMENT_BYTES or project.resolve(relative) != path:
            raise ProjectError("That file is too large or changed; choose a smaller file.")
        text = data.decode("utf-8-sig")
        if (
            not text.strip()
            or len(text) > MAX_ATTACHMENT_CHARS
            or any(ord(ch) < 32 and ch not in "\r\n\t" for ch in text)
        ):
            raise ProjectError("Choose a readable, bounded text file.")
    except (OSError, UnicodeError) as exc:
        raise ProjectError("Choose a readable UTF-8 text file.") from exc
    clean = scrub(text)
    return ProjectAttachment(canonical, clean, clean != text)
