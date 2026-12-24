"""GATE-QUILLPRESS-HELP: F1 help must ship with every QuillPress surface and control.

QuillPress answers F1 as every family app does -- what the window is for, then
what the focused control does. :mod:`quill.core.quillpress_surface_help` is its
catalogue and this is its gate, the same shape as GATE-CAPTURE-HELP.

Configuration only: the scanner, the snapshot rules and the CLI live in
:mod:`quill.tools.help_audit`. What is QuillPress's own is here -- its app
module (``quill/apps/quillpress*.py``) and the workflows only it runs
(``quill/ui/wordpress_press_*.py``: Open from a site, Check Before Publishing,
Open Document as Page), the catalogue that judges the titles, the snapshot
path, and the exemptions. The rest of what it opens is QUILL's shared
WordPress and Forms engine (``quill/ui/wordpress_*``, ``quill/ui/forms_*``),
which QUILL opens too: GATE-WORDPRESS-HELP
(``quill/tools/wordpress_help_audit.py``) gates those once, for both.

Regenerate with::

    python -m quill.tools.quillpress_help_audit --write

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

SNAPSHOT_PATH = REPO_ROOT / "tests" / "unit" / "ui" / "fixtures" / "quillpress_help_inventory.json"

#: The app, and the workflows under ``quill/ui`` that only QuillPress runs.
#: Keep in step with build_help_reference.APPS.
_SCAN_DIRS: tuple[str, ...] = ()
_SCAN_GLOBS: tuple[str, ...] = ("quill/apps/quillpress*.py", "quill/ui/wordpress_press_*.py")

#: Surface constructions whose titles the scan cannot resolve, with the
#: reason they are fine. Keyed ``<module>::<qualname>``.
TITLE_EXEMPT: dict[str, str] = {}


def scan() -> tuple[list[ControlSite], list[TitleViolation]]:
    """Every helpable-control site in QuillPress's modules, and every unknown title."""
    from quill.core import quillpress_surface_help

    return scan_paths(
        resolve_paths(_SCAN_DIRS, _SCAN_GLOBS),
        is_known_title=quillpress_surface_help.is_known_title,
        title_exempt=TITLE_EXEMPT,
        catalogue="quill/core/quillpress_surface_help.py",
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
        module_name="quill.tools.quillpress_help_audit",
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
