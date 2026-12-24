"""Audit Social dialog purposes and inline control help with the family scanner."""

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

SNAPSHOT_PATH = REPO_ROOT / "tests" / "unit" / "ui" / "fixtures" / "social_help_inventory.json"

#: The whole of QUILL Social -- a self-contained app package.
_SCAN_DIRS: tuple[str, ...] = ("quill/apps/social/ui",)
_SCAN_GLOBS: tuple[str, ...] = ()

# The scanner cannot resolve these expressions. Check every variant in
# test_package_home against the purpose catalogue.
TITLE_EXEMPT: dict[str, str] = {
    "quill/apps/social/ui/app.py::SocialFrame.__init__": "The package title constant.",
    "quill/apps/social/ui/composer.py::ComposerDialog.__init__": "Compose or Reply.",
    "quill/apps/social/ui/feeds.py::SmartFolderDialog.__init__": "New or Edit Smart Folder.",
    "quill/apps/social/ui/reader_dialogs.py::TextReportDialog.__init__": "Report action title.",
    "quill/apps/social/ui/safety_dialogs.py::FilterEditorDialog.__init__": "New or Edit Filter.",
}


def scan() -> tuple[list[ControlSite], list[TitleViolation]]:
    """Every helpable-control site in the Social package, and every unknown title."""
    from quill.apps.social import surface_help

    return scan_paths(
        resolve_paths(_SCAN_DIRS, _SCAN_GLOBS),
        is_known_title=surface_help.is_known_title,
        title_exempt=TITLE_EXEMPT,
        catalogue="quill/apps/social/surface_help.py",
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
        module_name="quill.tools.social_help_audit",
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
