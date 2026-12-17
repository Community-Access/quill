"""Names and local source/bundle locations for the Capture Help commands."""

from __future__ import annotations

from pathlib import Path

DOCUMENTS = (
    ("userguide", "User Guide", "Ctrl+F1"),
    ("keyboard-reference", "Keyboard Reference", ""),
    ("release-notes", "Release Notes", ""),
)
TITLES = {stem: title for stem, title, _shortcut in DOCUMENTS}


def document_candidates(
    stem: str,
    *,
    app_roots: tuple[Path, ...],
    repo_root: Path,
) -> list[Path]:
    """Prefer app-local generated HTML, then fall back to source Markdown."""
    if stem not in TITLES:
        raise ValueError("Unknown Capture document.")
    return [
        root / "docs" / f"{stem}.{extension}"
        for root in (*app_roots, repo_root / "standalone" / "capture")
        for extension in ("html", "md")
    ]
