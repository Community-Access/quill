"""GATE-SCAN-HELP: F1 help must ship with every QUILL Scan surface and control.

QUILL Scan answers F1 the way every other QuillVille app does -- what the
window is for, then what the focused control does -- but until 2026-12-23 it
activated the shared engine with no catalogue, so every Scan window opened its
help with the generic sentence. :mod:`quill.io.scanning.surface_help` is
Scan's catalogue and this is its gate, the same shape as GATE-WEATHER-HELP so
Scan's coverage cannot rot quietly either.

Configuration only: the scanner, the snapshot rules and the CLI live in
:mod:`quill.tools.help_audit`. What is Scan's own is here -- the Scan UI
modules, the catalogue that judges the titles, the snapshot path, and the
exemptions.

Regenerate with::

    python -m quill.tools.scan_help_audit --write

and review the diff: every ``missing`` you commit is a failing build.
"""

from __future__ import annotations

from pathlib import Path

from quill.tools.help_audit import (
    REPO_ROOT,
    SELF_LABELLED_CLASSES,
    ControlSite,
    TitleViolation,
    build_snapshot,
    resolve_paths,
    run_cli,
    scan_paths,
)
from quill.tools.help_audit import (
    STATUSES as STATUSES,
)
from quill.tools.help_audit import (
    write_snapshot as _write_snapshot,
)

SNAPSHOT_PATH = REPO_ROOT / "tests" / "unit" / "ui" / "fixtures" / "scan_help_inventory.json"

#: The Scan UI surface. Every Scan window lives in ``quill/apps/scan*.py``;
#: ``standalone/quillscan`` is only its packaging shell.
_SCAN_DIRS: tuple[str, ...] = ()
_SCAN_GLOBS: tuple[str, ...] = ("quill/apps/scan*.py",)

#: Surface constructions whose titles the scan cannot resolve, with the
#: reason they are fine. Keyed ``<module>::<qualname>``.
TITLE_EXEMPT: dict[str, str] = {
    "quill/apps/scan_checked_rows.py::CheckedPagesDialog.__init__": (
        "Read selected pages, Export page images and Export page text are caller "
        "titles, all in the Scan help catalogue."
    ),
    "quill/apps/scan_arrivals.py::PageInformationDialog.__init__": (
        "titled 'Page <n> information' or by its caller ('Check this PC'); both resolve "
        "in the catalogue, the first through its 'Page ' prefix"
    ),
    "quill/apps/scan_ask_page.py::PageQuestionDialog.__init__": (
        "titled '<command>, page <n>' for Ask About This Page and Explain Handwriting, "
        "Chart or Diagram; both commands' titles are catalogue prefixes"
    ),
    "quill/apps/scan_ocr_compare.py::OcrComparisonDialog.__init__": (
        "titled 'Compare OCR models, page <n>', a catalogue prefix"
    ),
    "quill/apps/scan_online.py::review_dialog": (
        "one review window, titled by each caller: 'Review online OCR request', "
        "'Compare online OCR' and 'Review AI quality check', each in the catalogue"
    ),
}


def scan() -> tuple[list[ControlSite], list[TitleViolation]]:
    """Every helpable-control site in the Scan UI, and every unknown title."""
    from quill.io.scanning import surface_help

    return scan_paths(
        resolve_paths(_SCAN_DIRS, _SCAN_GLOBS),
        is_known_title=surface_help.is_known_title,
        title_exempt=TITLE_EXEMPT,
        catalogue="quill/io/scanning/surface_help.py",
        extra_classes=SELF_LABELLED_CLASSES,
    )


def load_snapshot(path: Path = SNAPSHOT_PATH) -> dict[str, str]:
    from quill.tools.help_audit import load_snapshot as _load

    return _load(path)


def write_snapshot(snapshot: dict[str, str], path: Path = SNAPSHOT_PATH) -> None:
    _write_snapshot(snapshot, path)


def main(argv: list[str] | None = None) -> int:
    return run_cli(
        argv,
        description=__doc__.splitlines()[0],
        module_name="quill.tools.scan_help_audit",
        snapshot_path=SNAPSHOT_PATH,
        scan=scan,
    )


__all__ = [
    "SNAPSHOT_PATH",
    "STATUSES",
    "TITLE_EXEMPT",
    "ControlSite",
    "TitleViolation",
    "build_snapshot",
    "load_snapshot",
    "main",
    "scan",
    "write_snapshot",
]


if __name__ == "__main__":
    raise SystemExit(main())
