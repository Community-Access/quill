"""GATE-BACKUP: every file or folder an app keeps in a data folder is classified.

Moving to a new computer has to bring along everything a person set up, in
every app. The family backup (:mod:`quill.core.quillville.backup`) carries what
:mod:`quill.core.quillville.backup_inventory` says to carry, and that inventory
is only as good as the day somebody last read the code. A new settings file
nobody added to it is a setting that silently stays behind on the old computer,
and nobody notices until they have thrown the old computer away.

So this walks the source, the same way every time, and finds the names an app
keeps in one of the family's data folders:

1. the first segment after a data-folder root in a path expression --
   ``app_data_dir() / "macros.json"``, ``machine_local_dir() / "radio"``,
   ``data_dir() / "recovery"``, ``Path(data_dir) / _SCHEMES_DIRNAME``, and a
   name bound to one of those (``root = app_data_dir()`` then ``root / x``);
2. ``.with_name("...")`` in a module that reaches a data folder (QUILL Scan
   names its files beside ``settings_path``);
3. any string that looks like a data file name (``*.json``, ``*.txt``,
   ``*.db``...) in a module that reaches a data folder -- the shape a
   ``FILENAME = "x.json"`` constant or a ``SetupItem("x.json", ...)`` row takes;
4. a data file name passed as a ``*_file`` keyword anywhere
   (``progress_file="cast_tutorials.json"``), which is how a shared window is
   told what to keep for each app.

Every name found must be an entry of the inventory (backed up, or left out with
a reason) or of :data:`~quill.core.quillville.backup_inventory.NOT_DATA` (a
name the scan sees that is not a data-folder entry at all). A new one fails the
build until somebody decides. Names built at run time (``f"preset-{name}.json"``)
are not seen; the inventory covers them with a pattern, and the help says so.

Run ``python -m quill.tools.backup_inventory_audit`` to list what is
unclassified.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

__all__ = ["REPO_ROOT", "discovered_names", "main", "unclassified"]

REPO_ROOT = Path(__file__).resolve().parents[2]

#: Calls whose result is the root of one of the family's data folders.
ROOT_CALLS = frozenset({
    "app_data_dir",
    "running_app_data_dir",
    "machine_local_dir",
    "config_dir",
    "local_config_dir",
    "data_dir",
    "local_dir",
    "lite_data_dir",
    "quill_shared_dir",
    "extensions_root",
    "user_schemes_dir",
    "family_dictation_dir",
})
#: Plain names (parameters, attributes) that hold such a root by convention.
ROOT_NAMES = frozenset({"data_dir", "_data_dir", "data_root", "app_data", "quill_data_dir"})
#: A module that mentions one of these reaches a data folder.
_HINTS = (*ROOT_CALLS, "settings_path", "data_file(")
_DATA_FILE = re.compile(
    r"^[A-Za-z0-9_][A-Za-z0-9 _.-]*\."
    r"(json|txt|dic|db|sqlite3?|xml|opml|csv|ini|tsv|yaml|yml|toml|enc|dat|pid|log)$"
)
#: A keyword argument that names a data file (``progress_file="cast_tutorials.json"``).
_FILE_KEYWORD = re.compile(r"(^|_)(file|filename|file_name)$")
#: Folders whose code is not an app's (tests, build tooling, the gates themselves).
_SKIP_PARTS = frozenset({"tests", "tools", "devtools", "__pycache__", "quillins_bundled"})


def _call_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Call):
        func = node.func
        if isinstance(func, ast.Name):
            return func.id
        if isinstance(func, ast.Attribute):
            return func.attr
    return None


def _name_of(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _is_root(node: ast.AST, bound: set[str]) -> bool:
    if _call_name(node) in ROOT_CALLS:
        return True
    name = _name_of(node)
    if name is not None and (name in ROOT_NAMES or name in bound):
        return True
    # Path(data_dir)
    if _call_name(node) == "Path" and isinstance(node, ast.Call) and node.args:
        return _is_root(node.args[0], bound)
    return False


def _leftmost(node: ast.AST) -> ast.AST:
    while isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        node = node.left
    return node


def _string(node: ast.AST, constants: dict[str, str]) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    name = _name_of(node)
    if name is not None and name in constants:
        return constants[name]
    return None


def _module_names(tree: ast.AST, *, reaches: bool = True) -> set[str]:
    constants: dict[str, str] = {}
    bound: set[str] = set()
    for node in ast.walk(tree):
        targets: list[ast.expr] = []
        value: ast.expr | None = None
        if isinstance(node, ast.Assign):
            targets, value = list(node.targets), node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value = [node.target], node.value
        if value is None:
            continue
        for target in targets:
            name = _name_of(target)
            if name is None:
                continue
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                constants[name] = value.value
            elif _call_name(_leftmost(value)) in ROOT_CALLS:
                bound.add(name)
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            if _is_root(node.left, bound):
                text = _string(node.right, constants)
                if text:
                    found.add(text.replace("\\", "/").split("/")[0])
        elif (
            reaches and _call_name(node) == "with_name" and isinstance(node, ast.Call) and node.args
        ):
            text = _string(node.args[0], constants)
            if text:
                found.add(text)
        elif _call_name(node) == "data_file" and isinstance(node, ast.Call) and node.args:
            text = _string(node.args[0], constants)
            if text:
                found.add(text)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if reaches and _DATA_FILE.match(node.value):
                found.add(node.value)
        if isinstance(node, ast.keyword) and node.arg and _FILE_KEYWORD.search(node.arg):
            text = _string(node.value, constants)
            if text and _DATA_FILE.match(text):
                found.add(text)
    return {name for name in found if name and name not in {".", ".."}}


def discovered_names(root: Path = REPO_ROOT) -> dict[str, str]:
    """Every name the scan finds, with the first module it was found in."""
    names: dict[str, str] = {}
    for path in sorted((root / "quill").rglob("*.py")):
        if _SKIP_PARTS.intersection(path.relative_to(root).parts):
            continue
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        try:
            tree = ast.parse(source)
        except SyntaxError:
            continue
        where = path.relative_to(root).as_posix()
        reaches = any(hint in source for hint in _HINTS)
        for name in _module_names(tree, reaches=reaches):
            names.setdefault(name, where)
    return names


def unclassified(root: Path = REPO_ROOT) -> dict[str, str]:
    """Names found in the source that the inventory does not classify."""
    from quill.core.quillville.backup_inventory import is_classified

    return {
        name: where for name, where in discovered_names(root).items() if not is_classified(name)
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--all", action="store_true", help="list every name found")
    args = parser.parse_args(argv)
    names = discovered_names() if args.all else unclassified()
    for name, where in sorted(names.items()):
        print(f"{name}\t{where}")
    if args.all:
        return 0
    if names:
        print(
            f"{len(names)} data-folder names are not in the backup inventory "
            "(quill/core/quillville/backup_inventory.py).",
            file=sys.stderr,
        )
        return 1
    print("Every data-folder name is classified in the backup inventory.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
