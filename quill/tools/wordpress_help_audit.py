"""GATE-WORDPRESS-HELP: F1 help must ship with every shared WordPress and Forms window and control.

QUILL's editor and QuillPress open the same WordPress and Forms windows
(``quill/ui/wordpress_*.py``, ``quill/ui/forms_*.py``), so the windows have
one catalogue, :mod:`quill.core.wordpress.surface_help`, which both products'
resolvers consult, and one gate: this one, the same shape as
GATE-QUILLPRESS-HELP.

Configuration only: the scanner, the snapshot rules and the CLI live in
:mod:`quill.tools.help_audit`. The QuillPress-only workflows
(``quill/ui/wordpress_press_*.py``) stay with GATE-QUILLPRESS-HELP; the globs
below skip them, and ``tests/unit/tools/test_wordpress_help_audit.py`` checks
that every shared module is scanned by exactly one of the two gates.

Most shared windows are generic -- ``ask_choice``, ``show_list``,
``show_report``, ``ask_text`` -- and take their title *and their purpose*
from the caller (well over four hundred titles). Their constructions are in
:data:`TITLE_EXEMPT`, because the title is a parameter the scan cannot
resolve; what makes that honest is that every one of these windows sets the
caller's purpose on itself with ``SetHelpText``, which F1 speaks when no
catalogue knows the title (:func:`quill.ui.app_context_help.topics_for`). The
gate's test asserts that every window class here does so.

Regenerate with::

    python -m quill.tools.wordpress_help_audit --write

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

SNAPSHOT_PATH = REPO_ROOT / "tests" / "unit" / "ui" / "fixtures" / "wordpress_help_inventory.json"

#: The shared WordPress and Forms modules: every ``wordpress_*`` except the
#: QuillPress-only ``wordpress_press_*`` ("wordpress_p" then anything but "r"
#: -- ``wordpress_press_*`` is the only "wordpress_pr" module), and every
#: ``forms_*``. Keep in step with build_help_reference.APPS.
_SCAN_DIRS: tuple[str, ...] = ()
_SCAN_GLOBS: tuple[str, ...] = (
    "quill/ui/wordpress_[!p]*.py",
    "quill/ui/wordpress_p[!r]*.py",
    "quill/ui/forms_*.py",
)

_CALLER_TITLED = (
    "the title is the caller's parameter, and so is the purpose: the window sets it on "
    "itself with SetHelpText, which F1 speaks when no catalogue knows the title"
)

#: Surface constructions whose titles the scan cannot resolve, with the
#: reason they are fine. Keyed ``<module>::<qualname>``.
TITLE_EXEMPT: dict[str, str] = {
    "quill/ui/wordpress_block_dialogs.py::BlockFormDialog.__init__": _CALLER_TITLED,
    "quill/ui/wordpress_dialogs.py::ChooseDialog.__init__": _CALLER_TITLED,
    "quill/ui/wordpress_dialogs.py::ListWindow.__init__": _CALLER_TITLED,
    "quill/ui/wordpress_dialogs.py::ReportDialog.__init__": _CALLER_TITLED,
    "quill/ui/wordpress_dialogs.py::TextQuestionDialog.__init__": _CALLER_TITLED,
    "quill/ui/wordpress_plugin_dialogs.py::PluginFieldsDialog.__init__": _CALLER_TITLED,
    "quill/ui/wordpress_schedule_dialog.py::ScheduleDialog.__init__": _CALLER_TITLED,
    "quill/ui/wordpress_workbench_dialogs.py::ChecksDialog.__init__": _CALLER_TITLED,
    "quill/ui/wordpress_workbench_dialogs.py::PreviewDialog.__init__": (
        "the title is the caller's parameter (it names the change); the window says what "
        "it is for itself, with SetHelpText: what the change will do, before anything is sent"
    ),
    "quill/ui/wordpress_gravity_editor.py::GravityFormEditor.__init__": (
        "titled by the caller with the form's name; the window sets its purpose on itself "
        "(a Gravity Forms form, its settings then its fields), which F1 speaks"
    ),
    "quill/ui/wordpress_gravity_field_dialogs.py::FieldDialog.__init__": (
        "titled Add Field or Edit <field> by the caller; the window sets its purpose on "
        "itself (one field of the form), which F1 speaks"
    ),
    "quill/ui/wordpress_gravity_field_dialogs.py::ConditionDialog.__init__": (
        "titled by the caller with the field's name; the window sets its purpose on itself "
        "(show or hide this field on another's answer), which F1 speaks"
    ),
}


def scan() -> tuple[list[ControlSite], list[TitleViolation]]:
    """Every helpable-control site in the shared modules, and every unknown title."""
    from quill.core.wordpress import surface_help

    return scan_paths(
        resolve_paths(_SCAN_DIRS, _SCAN_GLOBS),
        is_known_title=surface_help.is_known_title,
        title_exempt=TITLE_EXEMPT,
        catalogue="quill/core/wordpress/surface_help.py",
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
        module_name="quill.tools.wordpress_help_audit",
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
