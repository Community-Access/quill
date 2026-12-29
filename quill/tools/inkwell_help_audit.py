"""GATE-INKWELL-HELP: F1 help must ship with every Inkwell surface and control.

Quill Inkwell answers F1 exactly as Quill Radio and QUILL Cast do -- what the
window is for, then what the focused control does -- but until 2026-08-27 it
had no authored catalogue, so every Inkwell window opened its help with the
generic sentence. :mod:`quill.core.inkwell_surface_help` is Inkwell's
catalogue and this is its gate, the same shape as GATE-RADIO-HELP and
GATE-CAST-HELP so no app's coverage can rot quietly.

Configuration only: the scanner, the snapshot rules and the CLI live in
:mod:`quill.tools.help_audit`. What is Inkwell's own is here -- the single
app module (Inkwell has no ``quill/ui`` subpackage; its shared dialogs are
QUILL's and are audited with QUILL), the catalogue that judges the titles,
the snapshot path, and the exemptions.

Regenerate with::

    python -m quill.tools.inkwell_help_audit --write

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

SNAPSHOT_PATH = REPO_ROOT / "tests" / "unit" / "ui" / "fixtures" / "inkwell_help_inventory.json"

#: Inkwell's own windows live in ``quill/apps/inkwell*.py`` (the manager, its
#: preferences and their pages, the list, first task and AI modules); the dialogs
#: it opens (Manage Abbreviations, Quick Insert, Fill In) are shared with QUILL
#: and live under ``quill/ui``.
_SCAN_DIRS: tuple[str, ...] = ()
#: Suggest Abbreviations' review window is Inkwell's own (codex.md Phase 3).
#: The Template Builder lives in ``quill/ui`` so QUILL can open it too, but it
#: is reached from Inkwell's abbreviation manager first, so it is audited here
#: (2026-12-28).
_SCAN_GLOBS: tuple[str, ...] = (
    "quill/apps/inkwell*.py",
    "quill/ui/template_builder_*.py",
    # The Libraries windows (IW-LIB) are Inkwell's, kept in quill/ui so QUILL can open them.
    "quill/ui/abbreviation_librar*_dialog.py",
)

#: Surface constructions whose titles the scan cannot resolve, with the
#: reason they are fine. Keyed ``<module>::<qualname>``.
TITLE_EXEMPT: dict[str, str] = {
    "quill/ui/template_builder_steps.py::StepDialog.__init__": (
        "One generic step window for every kind of piece, titled by the step's "
        "form: each title in quill.core.expansion.builder_kinds.TITLES ('Question "
        "to Ask', 'Date or Time', 'Optional Section' and the rest). Every one is "
        "answered by the catalogue, which tests/unit/core/expansion/test_builder.py "
        "asserts title by title."
    ),
    "quill/apps/inkwell_tools_windows.py::ChoiceDialog.__init__": (
        "One list-and-OK window for the tools' single choices, titled by its "
        "caller: 'Change Case', 'Copy a Table', 'AI on the Selection' and "
        "'Letters After the Inkwell Key', each in the catalogue's PURPOSES; "
        "tests/unit/apps/test_inkwell_tools.py asserts each is known."
    ),
}


def scan() -> tuple[list[ControlSite], list[TitleViolation]]:
    """Every helpable-control site in Inkwell's app module, and every unknown title."""
    from quill.core import inkwell_surface_help

    return scan_paths(
        resolve_paths(_SCAN_DIRS, _SCAN_GLOBS),
        is_known_title=inkwell_surface_help.is_known_title,
        title_exempt=TITLE_EXEMPT,
        catalogue="quill/core/inkwell_surface_help.py",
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
        module_name="quill.tools.inkwell_help_audit",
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
