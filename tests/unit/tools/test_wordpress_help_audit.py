"""GATE-WORDPRESS-HELP: F1 help ships with every shared WordPress and Forms window and control.

The mirror of ``test_quillpress_help_audit`` for the windows QUILL and
QuillPress both open, judged against the shared catalogue
(:mod:`quill.core.wordpress.surface_help`): every window title resolves to a
purpose or is a reviewed exemption, every helpable control is accounted for,
every window says what it is for on itself (what F1 speaks for a caller's
title), and both products' resolvers give the same answer.
"""

from __future__ import annotations

import ast
from pathlib import Path

from quill.core import quillpress_surface_help
from quill.core.wordpress import surface_help
from quill.tools import quillpress_help_audit, wordpress_help_audit
from quill.tools.help_audit import resolve_paths

REPO = Path(__file__).resolve().parents[3]


def test_every_shared_window_title_has_an_authored_purpose() -> None:
    _sites, violations = wordpress_help_audit.scan()
    assert violations == [], "\n".join(
        f"{v.key}:{v.line}: {v.title!r} -- {v.reason}" for v in violations
    )


def test_control_inventory_matches_source_with_every_control_helped() -> None:
    sites, _violations = wordpress_help_audit.scan()
    committed = wordpress_help_audit.load_snapshot()
    live = wordpress_help_audit.build_snapshot(sites, committed)
    assert live == committed, (
        "Helpable-control sites changed. Run "
        "'python -m quill.tools.wordpress_help_audit --write', then author "
        "SetHelpText for each new site at its construction."
    )
    missing = sorted(key for key, status in committed.items() if status == "missing")
    assert missing == [], "These controls have no help: " + ", ".join(missing)
    assert set(committed.values()) == {"helped"}


def _rel(paths: list[Path]) -> set[str]:
    return {p.relative_to(REPO).as_posix() for p in paths}


def test_every_shared_module_is_scanned_by_exactly_one_gate() -> None:
    """The globs skip ``wordpress_press_*`` by spelling; this keeps that honest."""
    shared = _rel(resolve_paths(wordpress_help_audit._SCAN_DIRS, wordpress_help_audit._SCAN_GLOBS))
    press = _rel(resolve_paths(quillpress_help_audit._SCAN_DIRS, quillpress_help_audit._SCAN_GLOBS))
    everything = _rel(sorted((REPO / "quill" / "ui").glob("wordpress_*.py"))) | _rel(
        sorted((REPO / "quill" / "ui").glob("forms_*.py"))
    )
    assert shared & press == set(), "scanned (and published) twice"
    assert everything - shared - press == set(), "a WordPress or Forms module no F1 gate scans"


def _exempt_classes() -> set[tuple[str, str]]:
    return {
        (key.split("::")[0], key.split("::")[1].split(".")[0])
        for key in wordpress_help_audit.TITLE_EXEMPT
    }


def test_every_window_says_what_it_is_for_on_itself() -> None:
    """What makes TITLE_EXEMPT honest: F1 speaks the window's own help text.

    A window whose title the catalogue cannot know (the caller passes it)
    answers F1 with the purpose it set on itself; one that set none would
    answer with the generic paragraph, so every window class here must call
    ``self.SetHelpText``, and every bare ``wx.Dialog(...)`` must have its
    help set on the variable it is assigned to.
    """
    unhelped: list[str] = []
    classes: set[tuple[str, str]] = set()
    paths = resolve_paths(wordpress_help_audit._SCAN_DIRS, wordpress_help_audit._SCAN_GLOBS)
    for path in paths:
        rel = path.relative_to(REPO).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and any(
                ast.unparse(base) in ("wx.Dialog", "wx.Frame") for base in node.bases
            ):
                classes.add((rel, node.name))
                if "self.SetHelpText(" not in ast.unparse(node):
                    unhelped.append(f"{rel}::{node.name}")
            if (
                isinstance(node, ast.Assign)
                and isinstance(node.value, ast.Call)
                and ast.unparse(node.value.func) in ("wx.Dialog", "wx.Frame")
            ):
                target = ast.unparse(node.targets[0])
                if f"{target}.SetHelpText(" not in ast.unparse(tree):
                    unhelped.append(f"{rel}:{node.lineno} {target}")
    assert unhelped == [], "These windows never say what they are for: " + ", ".join(unhelped)
    stale = _exempt_classes() - classes
    assert stale == set(), f"TITLE_EXEMPT names windows that no longer exist: {sorted(stale)}"


def test_titles_that_carry_live_data_resolve_by_prefix() -> None:
    for title in (
        "Open from My Blog",
        "Publish on My Blog",
        "Update on My Blog",
        "New Post",
        "Picture: harbour.jpg",
        "Upload: harbour.jpg",
        "Play: Episode 12",
        "REST Console - My Blog",
        "Fill It In Yourself: Contact us",
        "WordPress Workbench",
    ):
        assert surface_help.is_known_title(title), title
    # An exact title still wins over the "New " prefix.
    assert surface_help.purpose_for_title("New Form") != surface_help.purpose_for_title("New Post")
    assert surface_help.purpose_for_title("Nobody Wrote This") == surface_help.GENERIC_PURPOSE
    assert surface_help.shared_purpose("Nobody Wrote This") == ""


def test_the_shared_wording_names_neither_product() -> None:
    """Both products read these words, so they must be true in both."""
    texts = list(surface_help.PURPOSES.values()) + [p for _t, p in surface_help.PREFIX_PURPOSES]
    for text in texts:
        assert "QuillPress" not in text, text
        assert "QUILL " not in text and not text.startswith("QUILL"), text


def test_quill_and_quillpress_say_the_same_thing_about_a_shared_window() -> None:
    from quill.ui.context_help import quill_window_purpose

    assert set(surface_help.PURPOSES).isdisjoint(quillpress_surface_help.PURPOSES), (
        "a shared window's purpose is duplicated in QuillPress's catalogue"
    )
    samples = list(surface_help.PURPOSES) + [
        "Open from My Blog",
        "Picture: harbour.jpg",
        "Fill It In Yourself: Contact us",
    ]
    for title in samples:
        shared = surface_help.shared_purpose(title)
        assert shared, title
        assert quill_window_purpose(title) == shared, title
        assert quillpress_surface_help.purpose_for_title(title) == shared, title
