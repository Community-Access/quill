"""Cut a portable bundle's ``Lib/site-packages`` from ~12,000 files to ~2,000.

Runs on a finished embeddable-Python portable (``build_portable.py``), before
its import checks, so the checks prove the packed layout. Two passes:

1. **Drop** what no installed program reads: type stubs (``.pyi``), C/C++/
   Fortran headers and sources (``.h``, ``.hpp``, ``.c``, ``.cpp``, ``.f90``,
   ``.pxd``, ``.pyx``), static/import libraries (``.lib``, ``.a``) and the
   third-party ``tests`` folders (numpy's alone is 493 files). quill's own tree
   is never touched by this pass.
2. **Pack** every importable ``.py`` into ``_quillpack.zip`` -- marshalled code
   and its source -- and delete the loose copy. Data files stay exactly where
   they are; :mod:`quill.core.site_pack` (copied beside the zip as
   ``_quillpack.py`` and started by ``_quillpack.pth``) imports the modules
   back with ``__file__`` still naming the loose path, so code that finds its
   data next to itself keeps working without a change.

What stays loose, and why:

* extension modules and DLLs (``.pyd``/``.dll``) -- Windows loads them from disk;
* pywin32 and comtypes -- ``.pth`` bootstrap code, and generated COM wrappers
  written into the package at run time;
* anything a ``.pth`` file imports, which runs before the pack exists;
* ``.py`` files outside an importable package (the bundled Quillins, which the
  Quillin host loads by path) and :data:`KEEP_LOOSE` (scripts run by path);
* namespace packages (no ``__init__.py``), and any file that does not compile.

Usage::

    python scripts/pack_portable_site.py <bundle-dir> [--build <id>]

Prints before/after counts. Exits non-zero if the bundle has no site-packages.
"""

from __future__ import annotations

import argparse
import csv
import json
import marshal
import os
import shutil
import sys
import zipfile
from datetime import UTC, datetime
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_LOADER_SOURCE = _REPO_ROOT / "quill" / "core" / "site_pack.py"

PACK_NAME = "_quillpack.zip"
LOADER_NAME = "_quillpack.py"
PTH_NAME = "_quillpack.pth"
FORMAT = 1

#: Suffixes no running program reads (third-party trees only).
DROP_SUFFIXES = frozenset({
    ".pyi",
    ".h",
    ".hpp",
    ".hxx",
    ".c",
    ".cc",
    ".cpp",
    ".f",
    ".f90",
    ".pxd",
    ".pyx",
    ".lib",
    ".a",
})

#: Third-party folder names dropped wholesale. __pycache__: pip's own copy is
#: installed compiled (439 .pyc), and a packed module never reads one.
DROP_DIRS = frozenset({"tests", "__pycache__"})

#: Top-level names never packed. pywin32 bootstraps itself from pywin32.pth and
#: writes gen_py beside win32com; comtypes writes comtypes/gen at run time.
NEVER_PACK = frozenset({
    "_quillpack",
    "win32",
    "win32com",
    "win32comext",
    "pythonwin",
    "adodbapi",
    "isapi",
    "pywin32_system32",
    "pywin32_bootstrap",
    "pythoncom",
    "pywintypes",
    "comtypes",
    "_distutils_hack",
    "setuptools",
    "pkg_resources",
})

#: Packed tops whose DATA goes into the zip too: read only through
#: importlib.resources (zoneinfo opens tzdata's zone files that way).
RESOURCE_PACKED = frozenset({"tzdata"})

#: Loose on purpose: run by path in a subprocess.
KEEP_LOOSE = frozenset({"quill/core/speech/dectalk_say.py"})


def _pth_imports(site: Path) -> set[str]:
    """Modules a ``.pth`` file imports: they run before the pack is installed."""
    names: set[str] = set()
    for pth in site.glob("*.pth"):
        if pth.name == PTH_NAME:
            continue
        for line in pth.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line.startswith(("import ", "import\t")):
                for part in line[len("import") :].split(";")[0].split(","):
                    names.add(part.strip().split(".")[0].split(" ")[0])
    return names


def _count(site: Path) -> int:
    return sum(len(files) for _d, _s, files in os.walk(site))


def drop_dead_weight(site: Path) -> list[str]:
    """Pass 1. Returns the posix paths (under *site*) of every file removed.

    The pack's index records them, so a new copy unzipped over an old one can
    delete the old copy's versions of the same files (quill.core.site_pack).
    """
    removed: list[str] = []
    for top in sorted(site.iterdir()):
        if top.name == "quill" or not top.is_dir() or top.name.endswith(".dist-info"):
            continue
        for current, dirs, files in os.walk(top, topdown=True):
            for name in list(dirs):
                if name in DROP_DIRS:
                    target = Path(current) / name
                    removed += [
                        p.relative_to(site).as_posix() for p in target.rglob("*") if p.is_file()
                    ]
                    shutil.rmtree(target)
                    dirs.remove(name)
            for name in files:
                if os.path.splitext(name)[1].lower() in DROP_SUFFIXES:
                    path = Path(current) / name
                    removed.append(path.relative_to(site).as_posix())
                    path.unlink()
    return removed


def _dist_tops(site: Path) -> dict[str, list[str]]:
    """top-level name -> [dist name, version], from every RECORD."""
    tops: dict[str, list[str]] = {}
    for info in site.glob("*.dist-info"):
        stem = info.name[: -len(".dist-info")]
        name, _, version = stem.partition("-")
        record = info / "RECORD"
        if not record.is_file():
            continue
        with record.open(encoding="utf-8", errors="replace", newline="") as handle:
            for row in csv.reader(handle):
                if not row:
                    continue
                first = row[0].replace("\\", "/").split("/")[0]
                if first.endswith(".py"):
                    first = first[:-3]
                if first and not first.endswith((".dist-info", ".data")) and first != "..":
                    tops.setdefault(first, [name, version])
    return tops


def _module_name(rel: str) -> tuple[str, bool] | None:
    """``quill/core/x.py`` -> (``quill.core.x``, False); None if not importable."""
    parts = rel[:-3].split("/")
    is_pkg = parts[-1] == "__init__"
    if is_pkg:
        parts = parts[:-1]
    if not parts or not all(p.isidentifier() for p in parts):
        return None
    return ".".join(parts), is_pkg


def pack(site: Path, build: str, dropped: list[str] | None = None) -> dict[str, int]:
    """Pass 2. Returns counts."""
    excluded = NEVER_PACK | _pth_imports(site)
    dists = _dist_tops(site)
    modules: dict[str, list[object]] = {}
    resources: list[str] = []
    to_delete: list[Path] = []
    skipped_syntax = 0
    zip_path = site / PACK_NAME
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for top in sorted(site.iterdir()):
            stem = top.name[:-3] if top.name.endswith(".py") else top.name
            if stem in excluded or top.name.endswith(".dist-info") or not stem.isidentifier():
                continue
            if top.is_file() and top.suffix == ".py":
                candidates = [top]
            elif top.is_dir() and (top / "__init__.py").is_file():
                candidates = sorted(top.rglob("*.py"))
            else:
                continue
            for path in candidates:
                rel = path.relative_to(site).as_posix()
                if rel in KEEP_LOOSE or "__pycache__" in rel:
                    continue
                named = _module_name(rel)
                if named is None:
                    continue
                name, is_pkg = named
                # Every ancestor must be a package for the import to reach it.
                parent = path.parent
                reachable = True
                while parent != site:
                    if not (parent / "__init__.py").is_file():
                        reachable = False
                        break
                    parent = parent.parent
                if not reachable:
                    continue
                source = path.read_bytes()
                try:
                    code = compile(source, rel, "exec", dont_inherit=True, optimize=0)
                except (SyntaxError, ValueError):
                    skipped_syntax += 1
                    continue
                zf.writestr(f"code/{name}", marshal.dumps(code))
                zf.writestr(f"src/{name}", source)
                modules[name] = [rel, is_pkg]
                to_delete.append(path)
            if stem in RESOURCE_PACKED and top.is_dir():
                for path in sorted(top.rglob("*")):
                    if path.is_file() and path.suffix != ".py" and "__pycache__" not in path.parts:
                        rel = path.relative_to(site).as_posix()
                        zf.write(path, f"data/{rel}")
                        resources.append(rel)
                        to_delete.append(path)
        packed_tops = {name.partition(".")[0] for name in modules}
        index = {
            "format": FORMAT,
            "python": "{}.{}".format(*sys.version_info[:2]),
            "build": build,
            "modules": modules,
            "dists": {top: dists[top] for top in sorted(packed_tops) if top in dists},
            "resource_packed": sorted(RESOURCE_PACKED & packed_tops),
            "resources": resources,
            # What pass 1 removed from a fresh install: an older copy unzipped
            # underneath still has them, and nothing else would ever delete them.
            "dropped": sorted(dropped or []),
            "tops": sorted((top if (site / top).is_dir() else f"{top}.py") for top in packed_tops),
        }
        zf.writestr("index.json", json.dumps(index, separators=(",", ":")))
    for path in to_delete:
        path.unlink()
    # Folders left with nothing in them. Top-level package folders stay, even
    # empty: the pack serves them as __path__, and the inventory gate reads them.
    for current, _dirs, _files in sorted(os.walk(site, topdown=False), reverse=False):
        folder = Path(current)
        if folder == site or folder.parent == site:
            continue
        try:
            folder.rmdir()
        except OSError:
            pass
    shutil.copyfile(_LOADER_SOURCE, site / LOADER_NAME)
    (site / PTH_NAME).write_text("import _quillpack; _quillpack.install()\n", encoding="ascii")
    return {"modules": len(modules), "resources": len(resources), "not_compiled": skipped_syntax}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--build", default="")
    args = parser.parse_args(argv)
    site = args.bundle.resolve() / "Lib" / "site-packages"
    if not site.is_dir():
        print(f"No Lib/site-packages in {args.bundle}", file=sys.stderr)
        return 2
    if (site / PACK_NAME).exists():
        print(f"{site / PACK_NAME} already exists; build the bundle afresh.", file=sys.stderr)
        return 2
    # Unique per build, not per version: a rebuilt 3.2.5 unzipped over an
    # earlier 3.2.5 must still clean up after it.
    stamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    build = f"{args.build}@{stamp}" if args.build else stamp
    before = _count(site)
    dropped = drop_dead_weight(site)
    counts = pack(site, build, dropped)
    after = _count(site)
    print(
        f"  site-packages: {before} -> {after} files "
        f"(dropped {len(dropped)}; packed {counts['modules']} modules and "
        f"{counts['resources']} data files; {counts['not_compiled']} left loose, not compilable)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
