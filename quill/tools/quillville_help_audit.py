"""GATE-QUILLVILLE-HELP: F1 help must ship with every QuillVille surface and control.

QuillVille answers F1 as every family app does -- what the window is for,
then what the focused control does. :mod:`quill.core.quillville.surface_help`
is its catalogue and this is its gate, the same shape as GATE-TRANSCRIBE-HELP.

Configuration only: the scanner, the snapshot rules and the CLI live in
:mod:`quill.tools.help_audit`. What is QuillVille's own is here -- its app
modules (``quill/apps/quillville*.py``; the shared dialogs it opens are QUILL's
and are audited with QUILL), the catalogue that judges the titles, the
snapshot path, and the exemptions.

Regenerate with::

    python -m quill.tools.quillville_help_audit --write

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

SNAPSHOT_PATH = REPO_ROOT / "tests" / "unit" / "ui" / "fixtures" / "quillville_help_inventory.json"

#: The app and its own dialogs live in ``quill/apps/quillville*.py``; the
#: dialogs it shares with QUILL live under ``quill/ui`` and are audited there.
_SCAN_DIRS: tuple[str, ...] = ()
_SCAN_GLOBS: tuple[str, ...] = ("quill/apps/quillville*.py",)

#: Surface constructions whose titles the scan cannot resolve, with the
#: reason they are fine. Keyed ``<module>::<qualname>``.
TITLE_EXEMPT: dict[str, str] = {
    "quill/apps/quillville_tools.py::TextReportDialog.__init__": (
        "the report window takes its title from its caller: Check the Family "
        "(a PURPOSES entry) or What's New in <app> (a PREFIX_PURPOSES entry); "
        "tests/unit/tools/test_quillville_help_audit.py checks both resolve"
    ),
    "quill/apps/quillville_update_window.py::UpdateWindow.__init__": (
        "the update window is titled for the app it updates (window_title): Updating "
        "<app>, then Finished updating <app>, both PREFIX_PURPOSES entries; "
        "tests/unit/apps/test_quillville_update_window.py checks both resolve"
    ),
}


def scan() -> tuple[list[ControlSite], list[TitleViolation]]:
    """Every helpable-control site in QuillVille's modules, and every unknown title."""
    from quill.core.quillville import surface_help

    return scan_paths(
        resolve_paths(_SCAN_DIRS, _SCAN_GLOBS),
        is_known_title=surface_help.is_known_title,
        title_exempt=TITLE_EXEMPT,
        catalogue="quill/core/quillville/surface_help.py",
        # Check boxes and the notebook count too (2026-12-23): they label
        # themselves, but a person still presses F1 on them.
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
        module_name="quill.tools.quillville_help_audit",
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
