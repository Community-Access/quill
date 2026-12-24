"""GATE-CONVERTER-HELP: F1 help must ship with every Converter surface and control.

Quill Converter answers F1 exactly as Quill Radio and QUILL Cast do -- what
the window is for, then what the focused control does -- but until
2026-08-27 only Radio and Cast had authored catalogues, so every Converter
window opened its help with the generic sentence.
:mod:`quill.core.converter_surface_help` is the Converter's catalogue and
this is its gate, the same shape as GATE-RADIO-HELP and GATE-CAST-HELP so no
app's coverage can rot quietly.

Configuration only: the scanner, the snapshot rules and the CLI live in
:mod:`quill.tools.help_audit`. What is the Converter's own is here -- the
single app module (the Converter has no ``quill/ui`` subpackage), the
catalogue that judges the titles, the snapshot path, and the exemptions.

Regenerate with::

    python -m quill.tools.converter_help_audit --write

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

SNAPSHOT_PATH = REPO_ROOT / "tests" / "unit" / "ui" / "fixtures" / "converter_help_inventory.json"

#: The Converter UI: the window, its menu bar and commands (three modules
#: since 1.0.0) and its own two dialogs. The Advanced dialog it opens belongs
#: to the Audio Studio surface and is audited there.
_SCAN_DIRS: tuple[str, ...] = ()
_SCAN_GLOBS: tuple[str, ...] = (
    "quill/apps/converter*.py",
    "quill/ui/converter_dialogs.py",
    "quill/ui/picture_share_review.py",
    "quill/ui/reviewed_picture_alt.py",
    "quill/ui/reviewed_picture_revision.py",
    "quill/ui/converter_auphonic_dialog.py",  # Process with Auphonic (2026-10-15)
    "quill/ui/converter_auphonic_output.py",  # its Output format and bitrate (2026-12-21)
    "quill/ui/converter_auphonic_options_dialog.py",  # its option windows (2026-10-17)
    "quill/ui/converter_auphonic_channel_split.py",  # local channel extraction
    "quill/ui/converter_auphonic_local_preview.py",  # local selected-track audition
    "quill/ui/converter_auphonic_tracks_dialog.py",  # the multitrack editor (2026-12-21)
    "quill/ui/converter_auphonic_presets_dialog.py",  # presets and fields (2026-12-21)
    "quill/ui/converter_auphonic_audition_dialog.py",  # audition (2026-12-21)
    "quill/ui/converter_auphonic_consent_dialog.py",  # consent and name windows (2026-12-21)
    "quill/ui/converter_auphonic_history_dialog.py",  # History and Account (2026-10-17)
)

#: Surface constructions whose titles the scan cannot resolve, with the
#: reason they are fine. Keyed ``<module>::<qualname>``.
TITLE_EXEMPT: dict[str, str] = {
    "quill/ui/converter_auphonic_consent_dialog.py::ConsentDialog.__init__": (
        "One read-only consent window; its three callers pass literals the catalogue "
        "answers: 'Save Preset to Auphonic?', 'Audition with Auphonic?' and "
        "'Use Studio Voice (Beta)?'."
    ),
    "quill/ui/converter_dialogs.py::ConverterTextDialog.__init__": (
        "One read-only report window; show_text's three callers pass literals "
        "the catalogue answers: 'File Properties', 'Conversion Report' and "
        "'Keyboard Shortcuts'."
    ),
}


def scan() -> tuple[list[ControlSite], list[TitleViolation]]:
    """Every helpable-control site in the Converter, and every unknown title."""
    from quill.core import converter_surface_help

    return scan_paths(
        resolve_paths(_SCAN_DIRS, _SCAN_GLOBS),
        is_known_title=converter_surface_help.is_known_title,
        title_exempt=TITLE_EXEMPT,
        catalogue="quill/core/converter_surface_help.py",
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
        module_name="quill.tools.converter_help_audit",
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
