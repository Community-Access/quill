"""Help > Release Notes in QUILL Studio opens the running version's notes.

It opened ``release-notes-1.0`` in Studio 2.0.0, because the stem was
hard-coded beside the menu row and nothing tied it to ``_VERSION``.
"""

from __future__ import annotations

import ast
from pathlib import Path
from types import SimpleNamespace

from quill.apps import studio

_ROOT = Path(__file__).resolve().parents[3]


def test_the_notes_follow_the_running_version() -> None:
    major_minor = ".".join(studio._VERSION.split(".")[:2])
    assert studio._RELEASE_NOTES == f"release-notes-{major_minor}"
    assert (_ROOT / "standalone" / "studio" / "docs" / f"{studio._RELEASE_NOTES}.md").is_file()


def test_the_release_notes_row_opens_that_document() -> None:
    opened: list[tuple[list[str], str]] = []
    host = SimpleNamespace(
        _doc_candidates=lambda prefix, stem: [f"{prefix}:{stem}"],
        open_app_document=lambda candidates, *, title, cache_name: opened.append((
            candidates,
            title,
        )),
    )
    studio.StudioAppFrame._open_studio_doc(host, studio._RELEASE_NOTES)  # type: ignore[arg-type]
    assert opened == [
        (
            [f"QUILL-AS:{studio._RELEASE_NOTES}"],
            f"QUILL Studio {studio._VERSION} Release Notes",
        )
    ]


def test_no_menu_row_hard_codes_a_release_notes_stem() -> None:
    source = (_ROOT / "quill" / "apps" / "studio.py").read_text(encoding="utf-8")
    stems = [
        node.value
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and node.value.startswith("release-notes-")
    ]
    assert stems == ["release-notes-"], stems
