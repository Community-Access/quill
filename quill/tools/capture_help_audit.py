"""GATE-CAPTURE-HELP: F1 help must ship with every QUILL Capture surface and control.

QUILL Capture answers F1 as every family app does -- what the window is for,
then what the focused control does. :mod:`quill.core.capture_surface_help` is
its catalogue and this is its gate, the same shape as GATE-QUILLVILLE-HELP.

Configuration only: the scanner, the snapshot rules and the CLI live in
:mod:`quill.tools.help_audit`. What is Capture's own is here -- its app
modules (``quill/apps/capture*.py``) and the dialogs only it opens
(``quill/ui/capture_*.py``: Guided Setup, Preferences, Device Visibility and
the window chooser), the catalogue that judges the titles, the snapshot path,
and the exemptions. The shared windows it borrows (Microphone sound, Check
camera framing, Broadcast live, the AI windows) are gated with their owners.

Regenerate with::

    python -m quill.tools.capture_help_audit --write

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

SNAPSHOT_PATH = REPO_ROOT / "tests" / "unit" / "ui" / "fixtures" / "capture_help_inventory.json"

#: The app's modules, and the dialogs under ``quill/ui`` that only Capture opens.
#: Keep in step with build_help_reference.APPS.
_SCAN_DIRS: tuple[str, ...] = ()
_SCAN_GLOBS: tuple[str, ...] = ("quill/apps/capture*.py", "quill/ui/capture_*.py")

#: Surface constructions whose titles the scan cannot resolve, with the
#: reason they are fine. Keyed ``<module>::<qualname>``.
TITLE_EXEMPT: dict[str, str] = {
    "quill/apps/capture_effects.py::EffectsDialog.__init__": (
        'titled by effects_title(label), "Effects for <source>", a PREFIX_PURPOSES '
        "entry; tests/unit/tools/test_capture_help_audit.py checks it resolves"
    ),
    "quill/apps/capture_review.py::RecordingReviewDialog.__init__": (
        'titled f"{TITLE}: <file name>", "Check Last Recording: ...", a '
        "PREFIX_PURPOSES entry; tests/unit/tools/test_capture_help_audit.py checks it"
    ),
}


def scan() -> tuple[list[ControlSite], list[TitleViolation]]:
    """Every helpable-control site in Capture's modules, and every unknown title."""
    from quill.core import capture_surface_help

    return scan_paths(
        resolve_paths(_SCAN_DIRS, _SCAN_GLOBS),
        is_known_title=capture_surface_help.is_known_title,
        title_exempt=TITLE_EXEMPT,
        catalogue="quill/core/capture_surface_help.py",
        # Check boxes and the page sets count too: they label themselves, but a
        # person still presses F1 on them.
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
        module_name="quill.tools.capture_help_audit",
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
