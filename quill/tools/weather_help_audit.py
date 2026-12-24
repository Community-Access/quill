"""GATE-WEATHER-HELP: F1 help must ship with every Weather surface and control.

Quill Weather answers F1 exactly as Quill Radio and QUILL Cast do -- what the
window is for, then what the focused control does -- but until 2026-08-27
only the siblings had authored catalogues, so every Weather window opened its
help with the generic sentence. :mod:`quill.core.weather.surface_help` is
Weather's catalogue and this is its gate, the same shape as GATE-RADIO-HELP
and GATE-CAST-HELP so no app's coverage can rot quietly.

Configuration only: the scanner, the snapshot rules and the CLI live in
:mod:`quill.tools.help_audit`. What is Weather's own is here -- the weather
UI modules, the catalogue that judges the titles, the snapshot path, and the
exemptions.

Regenerate with::

    python -m quill.tools.weather_help_audit --write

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

SNAPSHOT_PATH = REPO_ROOT / "tests" / "unit" / "ui" / "fixtures" / "weather_help_inventory.json"

#: The weather UI surface -- the whole of Quill Weather, and the same windows
#: QUILL itself and Quill Radio open for weather.
_SCAN_DIRS: tuple[str, ...] = ("quill/ui/weather",)
_SCAN_GLOBS: tuple[str, ...] = ("quill/apps/weather*.py",)

#: Surface constructions whose titles the scan cannot resolve, with the
#: reason they are fine. Keyed ``<module>::<qualname>``.
TITLE_EXEMPT: dict[str, str] = {}


def scan() -> tuple[list[ControlSite], list[TitleViolation]]:
    """Every helpable-control site in the weather UI, and every unknown title."""
    from quill.core.weather import surface_help

    return scan_paths(
        resolve_paths(_SCAN_DIRS, _SCAN_GLOBS),
        is_known_title=surface_help.is_known_title,
        title_exempt=TITLE_EXEMPT,
        catalogue="quill/core/weather/surface_help.py",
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
        module_name="quill.tools.weather_help_audit",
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
