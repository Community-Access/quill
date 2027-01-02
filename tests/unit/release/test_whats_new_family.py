"""Every family app's Help menu has What's New and Changelog, through one module.

The owner's rule (2026-12-27): Help > What's New opens the running version's
own page, named by :mod:`quill.core.whats_new_names`, and offers the changelog
when that page is missing; Help > Changelog opens the full changelog, online
when the copy has none. Both live in :mod:`quill.ui.whats_new` and nowhere
else, because ten copies of a lookup are ten chances for one to look in the
wrong place (Quill Radio 4.0.0 said "What's New was not found in this build").

This gate walks every Help menu builder in ``quill/``:

* every module that builds a ``&Help`` menu belongs to an app in :data:`FAMILY`
  (or is named in :data:`NOT_AN_APP_HELP_MENU` with its reason), so a new app's
  Help menu fails here until it is listed -- an app cannot be missed;
* every app in the release catalogue is in :data:`FAMILY`;
* each app's Help menu routes What's New and Changelog through the shared
  functions, with the app's own key;
* no module opens a changelog by hand or builds a What's New name of its own;
* and the shared module takes its names from :mod:`quill.core.whats_new_names`.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from quill.core.release_catalog import PRODUCTS
from quill.core.whats_new_names import release_name, shipped_name
from quill.ui import whats_new

REPO = Path(__file__).resolve().parents[3]

#: app key -> (Help menu builder modules, router modules, link token).
#: The router is where the shared calls are made; the builder is where the
#: ``&Help`` menu is put together. When they differ, the builder must name the
#: link token (the router's entry point), so the rows really are on the menu.
FAMILY: dict[str, tuple[tuple[str, ...], tuple[str, ...], str | None]] = {
    "quill": (
        ("quill/ui/main_frame_menu.py",),
        ("quill/ui/main_frame_updates.py",),
        "_install_whats_new_item",
    ),
    "quilllite": (
        ("quill/core/lite/commands_help.py", "quill/apps/lite_shell_menu.py"),
        ("quill/apps/lite_updates.py",),
        "cmd_changelog",
    ),
    "radio": (
        ("quill/apps/radio_menu_bar.py",),
        ("quill/apps/radio_help_docs.py",),
        "install_help_items",
    ),
    "cast": (("quill/apps/podcasts_menu.py",), ("quill/apps/podcasts_menu.py",), None),
    "player": (("quill/apps/player_menus.py",), ("quill/apps/player_menus.py",), None),
    "quillscan": (
        ("quill/apps/scan_menu_table.py",),
        ("quill/apps/scan_help_commands.py",),
        "open_changelog_page",
    ),
    "weather": (("quill/apps/weather.py",), ("quill/apps/weather.py",), None),
    "quillville": (
        ("quill/apps/quillville_menus.py",),
        ("quill/apps/quillville_menus.py",),
        None,
    ),
    "converter": (("quill/apps/converter_menu.py",), ("quill/apps/converter_menu.py",), None),
    "inkwell": (("quill/apps/inkwell.py",), ("quill/apps/inkwell.py",), None),
    "studio": (("quill/apps/studio.py",), ("quill/apps/studio.py",), None),
    "transcribe": (
        ("quill/apps/transcribe_menus.py",),
        ("quill/apps/transcribe_menus.py",),
        None,
    ),
    "beacon": (("quill/apps/beacon/app.py",), ("quill/apps/beacon/help_docs.py",), "append_items"),
    "capture": (("quill/apps/capture.py",), ("quill/apps/capture.py",), None),
    "social": (
        ("quill/apps/social/ui/frame_menu.py",),
        ("quill/apps/social/ui/frame_menu.py",),
        None,
    ),
    "quillpress": (("quill/apps/quillpress.py",), ("quill/apps/quillpress.py",), None),
    "quillgithub": (("quill/apps/quillgithub.py",), ("quill/apps/quillgithub.py",), None),
}

#: Modules that spell ``"&Help"`` but are not an app's Help menu.
NOT_AN_APP_HELP_MENU: dict[str, str] = {
    "quill/core/github/workbench_window_menu.py": (
        "the GitHub Workbench window's own menu, opened from QUILL or Quill GitHub, "
        "whose Help menus have the rows"
    ),
    "quill/core/wordpress/workbench_window_menu.py": (
        "the WordPress Workbench window's own menu, opened from QUILL or QuillPress, "
        "whose Help menus have the rows"
    ),
    "quill/core/podcasts/menu_layout.py": "a table of where QUILL Cast's menu rows go",
    "quill/core/lite/portable_needs.py": "a table of what each QUILL Lite menu needs installed",
    "quill/core/menu_customization.py": "the names of QUILL's menus for Customize Menus",
    "quill/devtools/console_window.py": "a Help button in the developer console, not a menu",
}

_SHARED = "quill.ui.whats_new"
_ROWS = {"append_whats_new_rows": 2, "insert_whats_new_rows": 3}
_WHATS_NEW_CALLS = {"open_whats_new": 0, "append_whats_new_item": 2, **_ROWS}
_CHANGELOG_CALLS = {"open_changelog": 0, "append_changelog_item": 2, **_ROWS}

#: Modules allowed to name a changelog file or a What's New page themselves.
_NAMING_HOMES = {"quill/ui/whats_new.py", "quill/core/whats_new_names.py"}


def _rel(path: Path) -> str:
    return path.relative_to(REPO).as_posix()


def _python_files() -> list[Path]:
    return [p for p in (REPO / "quill").rglob("*.py") if "__pycache__" not in p.parts]


def _help_menu_modules() -> set[str]:
    found = set()
    for path in _python_files():
        if '"&Help"' in path.read_text(encoding="utf-8", errors="replace"):
            found.add(_rel(path))
    return found


def _shared_calls(path: Path) -> dict[str, set[str]]:
    """Shared function -> the app keys *path* passes it."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    constants: dict[str, str] = {}
    names: dict[str, str] = {}  # local alias -> shared function
    modules: set[str] = set()  # local aliases of quill.ui.whats_new
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == _SHARED:
            for alias in node.names:
                names[alias.asname or alias.name] = alias.name
        elif isinstance(node, ast.ImportFrom) and node.module == "quill.ui":
            for alias in node.names:
                if alias.name == "whats_new":
                    modules.add(alias.asname or alias.name)
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        ):
            constants[node.targets[0].id] = node.value.value
    calls: dict[str, set[str]] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        shared = None
        if isinstance(func, ast.Name) and func.id in names:
            shared = names[func.id]
        elif (
            isinstance(func, ast.Attribute)
            and isinstance(func.value, ast.Name)
            and func.value.id in modules
        ):
            shared = func.attr
        index = {**_WHATS_NEW_CALLS, **_CHANGELOG_CALLS}.get(shared or "")
        if shared is None or index is None or len(node.args) <= index:
            continue
        arg = node.args[index]
        key = None
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            key = arg.value
        elif isinstance(arg, ast.Name):
            key = constants.get(arg.id)
        if key is not None:
            calls.setdefault(shared, set()).add(key)
    return calls


def test_every_help_menu_in_the_tree_belongs_to_an_app() -> None:
    listed = {module for builders, _routers, _link in FAMILY.values() for module in builders}
    unlisted = _help_menu_modules() - listed - set(NOT_AN_APP_HELP_MENU)
    assert unlisted == set(), (
        f"a Help menu no app in FAMILY owns: {sorted(unlisted)}. Give it What's New and "
        "Changelog through quill.ui.whats_new and list it here."
    )


def test_the_lists_name_real_files() -> None:
    for app, (builders, routers, _link) in FAMILY.items():
        for module in builders + routers:
            assert (REPO / module).is_file(), f"{app}: {module} is not in the tree"
    for module in NOT_AN_APP_HELP_MENU:
        assert (REPO / module).is_file(), module


def test_every_app_in_the_catalogue_is_in_the_family() -> None:
    assert {product.key for product in PRODUCTS} <= set(FAMILY)


@pytest.mark.parametrize("app", sorted(FAMILY))
def test_the_help_menu_routes_both_rows_through_the_shared_module(app: str) -> None:
    builders, routers, link = FAMILY[app]
    calls: dict[str, set[str]] = {}
    for module in routers:
        for name, keys in _shared_calls(REPO / module).items():
            calls.setdefault(name, set()).update(keys)
    opens = set().union(*(calls.get(name, set()) for name in _WHATS_NEW_CALLS))
    changes = set().union(*(calls.get(name, set()) for name in _CHANGELOG_CALLS))
    assert app in opens, f"{app}: What's New does not go through quill.ui.whats_new"
    assert app in changes, f"{app}: Changelog does not go through quill.ui.whats_new"
    assert opens | changes == {app}, f"{app}: its rows open another app's pages: {opens | changes}"
    if link is not None:
        for module in builders:
            text = (REPO / module).read_text(encoding="utf-8")
            assert link in text, f"{app}: {module} does not put the rows on its Help menu"


def _string_nodes(tree: ast.AST) -> list[tuple[ast.AST, str]]:
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                docstrings.add(id(body[0].value))
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if id(node) not in docstrings:
                found.append((node, node.value))
    return found


def test_no_module_keeps_its_own_copy_of_the_lookup() -> None:
    page = re.compile(r"whats-new-")
    offenders = []
    for path in _python_files():
        rel = _rel(path)
        if rel in _NAMING_HOMES or not rel.startswith(("quill/apps/", "quill/ui/")):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for _node, value in _string_nodes(tree):
            if page.search(value):
                offenders.append(f"{rel}: builds a What's New name ({value!r})")
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                for arg in node.args:
                    if (
                        isinstance(arg, ast.Constant)
                        and isinstance(arg.value, str)
                        and arg.value.startswith("CHANGELOG")
                    ):
                        offenders.append(f"{rel}:{node.lineno}: opens {arg.value!r} by hand")
    assert offenders == [], "\n".join(offenders)


def test_the_shared_module_takes_its_names_from_the_one_rule() -> None:
    tree = ast.parse((REPO / "quill" / "ui" / "whats_new.py").read_text(encoding="utf-8"))
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module == "quill.core.whats_new_names"
        for alias in node.names
    }
    assert {"shipped_name", "release_page"} <= imported


@pytest.mark.parametrize("app", sorted(FAMILY))
def test_the_running_version_finds_its_page_by_the_rule(app: str) -> None:
    version = whats_new.running_version(app)
    page = whats_new.find_whats_new(app, version, folders=[])
    assert page is not None, f"{app} {version}: no What's New page by the naming rule"
    expected = {shipped_name(version, page.suffix), release_name(app, version, page.suffix)}
    assert page.name in expected, page
