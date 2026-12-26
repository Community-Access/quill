"""Revalidate exact current project location before a real editor jump."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.ai.project import Project, ProjectError


def open_verified_problem(
    project: Project,
    path: Path,
    line: int,
    column: int,
    editor: Any,
    open_file: Callable[[Path], None],
) -> bool:
    try:
        relative = path.relative_to(project.root).as_posix()
        if project.resolve(relative) != path or not path.is_file():
            return False
    except (ProjectError, OSError, ValueError, RuntimeError):
        return False
    # Existing full or Lite open route; never fall back to a similarly named
    # document. Verify the actual editor path after opening.
    open_file(path)
    app = getattr(editor, "app", None)
    frames = [editor, *list(getattr(app, "frames", ()) or ())]
    for frame in frames:
        current_path = getattr(frame, "_problems_path", None)
        text = getattr(frame, "_problems_text", None)
        go = getattr(frame, "_problems_go_to_line", None)
        if not all(callable(value) for value in (current_path, text, go)):
            continue
        active_path = current_path()
        try:
            if active_path is None or Path(active_path).resolve() != path:
                continue
        except (OSError, ValueError, RuntimeError):
            continue
        focus = getattr(app, "focus_frame", None)
        if callable(focus) and frame in getattr(app, "frames", ()):
            focus(frame)
        go(text(), line, column)
        return True
    return False
