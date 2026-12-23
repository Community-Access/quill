"""GATE-OWNVER: an app reports the version of its own copy, never the runtime's constant.

Every QuillVille installer ships the shared runtime, which carries one frozen
copy of every app's version constant. Since 2026-12-23 a build may carry a
sibling whose constant is ahead of anything published (GATE-SIBVER no longer
refuses it), so a constant read straight into About, Check for Updates, a
support message, a crash report or a User-Agent can say a version that is not
installed -- the QUILL Lite 1.1.0 incident of 2026-09-29, everywhere at once.

So every read of an app's version constant (``release_catalog.PRODUCTS``'
``version_constant`` in its ``version_module``, and any module-level alias of
it) must be an argument to :func:`quill.core.app_version.installed_version` or
:func:`~quill.core.app_version.describe_version`. The few reads that mean the
*code* rather than the copy -- which build wrote a data file, a version-named
document the code ships -- are counted in :data:`ALLOWED` with their reason.

The allowlist may only shrink: a new direct read fails, and so does an entry
whose count is now higher than the reads it covers (lower it).
"""

from __future__ import annotations

import ast
import subprocess
from functools import lru_cache
from pathlib import Path

from quill.core.release_catalog import PRODUCTS

_REPO = Path(__file__).resolve().parents[3]

#: The resolvers a constant may be handed to.
RESOLVERS = frozenset({"installed_version", "describe_version"})

#: file -> (direct reads allowed, why the code's own constant is the right answer).
ALLOWED: dict[str, tuple[int, str]] = {
    "quill/apps/beacon/app.py": (
        1,
        "defer_services(version=) records which build of the code ran, for the data "
        "format ledger (record_running_build): that is the code, not the copy",
    ),
    "quill/apps/lite_startup.py": (1, "record_running_build: the code that wrote the data"),
    "quill/apps/social/ui/app.py": (1, "record_running_build: the code that wrote the data"),
}


def _tracked() -> dict[str, set[str]]:
    """Version module -> the constant names it defines (QUILL's own is not an app's)."""
    tracked: dict[str, set[str]] = {}
    for product in PRODUCTS:
        if product.key == "quill":
            continue  # QUILL ships no shared runtime: its constant is its own copy's
        tracked.setdefault(product.version_module, set()).add(product.version_constant)
    return tracked


def _module_name(rel: str) -> str:
    name = rel[:-3].replace("/", ".")
    return name.removesuffix(".__init__")


def _candidate_files() -> list[Path]:
    """Every file under quill/ spelling ``VERSION`` or ``__version__`` anywhere.

    Every tracked name and every alias of one is spelled with one of the two, so
    a file with neither cannot read a constant. ``git grep`` answers in a second
    where opening all 5,000 files can take minutes on a scanned disk; without
    git, every file is read.
    """
    try:
        result = subprocess.run(
            ["git", "grep", "-l", "-I", "-e", "VERSION", "-e", "__version__", "--", "quill/*.py"],
            cwd=_REPO,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        result = None
    if result is not None and result.returncode in (0, 1) and result.stdout:
        return sorted(_REPO / line for line in result.stdout.splitlines() if line.endswith(".py"))
    return [
        path
        for path in sorted((_REPO / "quill").rglob("*.py"))
        if b"VERSION" in (data := path.read_bytes()) or b"__version__" in data
    ]


@lru_cache(maxsize=1)
def _parse_all() -> dict[str, tuple[str, ast.Module]]:
    """Every module under quill/ that could name a version constant at all."""
    parsed: dict[str, tuple[str, ast.Module]] = {}
    for path in _candidate_files():
        if not path.is_file():
            continue
        rel = path.relative_to(_REPO).as_posix()
        parsed[_module_name(rel)] = (rel, ast.parse(path.read_bytes()))
    return parsed


def _version_names(parsed: dict[str, tuple[str, ast.Module]]) -> dict[str, dict[str, str]]:
    """Module -> {local name: constant}, following imports and module-level aliases."""
    names: dict[str, dict[str, str]] = {
        module: {constant: constant for constant in constants}
        for module, constants in _tracked().items()
    }
    changed = True
    while changed:
        changed = False
        for module, (_rel, tree) in parsed.items():
            local = names.setdefault(module, {})
            before = len(local)
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module in names:
                    source = names[node.module]
                    for alias in node.names:
                        if alias.name in source:
                            local.setdefault(alias.asname or alias.name, source[alias.name])
            for node in tree.body:
                if (
                    isinstance(node, ast.Assign)
                    and isinstance(node.value, ast.Name)
                    and node.value.id in local
                ):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            local.setdefault(target.id, local[node.value.id])
            changed = changed or len(local) != before
    return names


def _is_alias_definition(node: ast.Name, parents: dict[ast.AST, ast.AST], tree: ast.Module) -> bool:
    parent = parents.get(node)
    return isinstance(parent, ast.Assign) and parent in tree.body and parent.value is node


def direct_reads(
    parsed: dict[str, tuple[str, ast.Module]] | None = None,
) -> dict[str, list[int]]:
    """file -> the lines that read an app's version constant other than through a resolver."""
    parsed = _parse_all() if parsed is None else parsed
    names = _version_names(parsed)
    found: dict[str, list[int]] = {}
    for module, (rel, tree) in parsed.items():
        local = names.get(module) or {}
        if not local:
            continue
        parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)):
                continue
            if node.id not in local or _is_alias_definition(node, parents, tree):
                continue
            parent = parents.get(node)
            if isinstance(parent, ast.Call) and node in parent.args:
                func = parent.func
                called = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
                if called in RESOLVERS:
                    continue
            found.setdefault(rel, []).append(node.lineno)
    return found


def test_no_site_reports_the_runtime_constant() -> None:
    reads = direct_reads()
    problems = []
    for rel, lines in sorted(reads.items()):
        allowed = ALLOWED.get(rel, (0, ""))[0]
        if len(lines) > allowed:
            problems.append(
                f"{rel} reads an app's version constant directly at line(s) "
                f"{sorted(lines)}: pass it through quill.core.app_version.installed_version "
                f"(or describe_version for About), so the app reports its own installed "
                f"copy rather than whatever runtime is on the machine"
            )
    assert not problems, "\n".join(problems)


def test_the_allowlist_only_shrinks() -> None:
    reads = direct_reads()
    stale = {
        rel: (count, len(reads.get(rel, [])))
        for rel, (count, _why) in ALLOWED.items()
        if len(reads.get(rel, [])) < count
    }
    assert not stale, f"lower these ALLOWED counts to what is left (allowed, found): {stale}"
    assert all(why for _count, why in ALLOWED.values())


def test_the_gate_sees_a_direct_read_and_an_alias() -> None:
    """The scanner itself: a bare constant and an alias of it are both caught."""
    source = (
        "from quill.apps.weather import _VERSION, _BUILD\n"
        "from quill.core.app_version import installed_version\n"
        "V = _VERSION\n"
        "ok = installed_version(_VERSION, build=_BUILD)\n"
        "bad = f'{V}'\n"
        "def about():\n"
        "    return _VERSION\n"
    )
    tree = ast.parse(source)
    parsed = {"quill.apps.probe": ("quill/apps/probe.py", tree)}
    everything = {**_parse_all(), **parsed}
    names = _version_names(everything)
    assert names["quill.apps.probe"] == {"_VERSION": "_VERSION", "V": "_VERSION"}
    assert sorted(direct_reads(everything)["quill/apps/probe.py"]) == [5, 7]
