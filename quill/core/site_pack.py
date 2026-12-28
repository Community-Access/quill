"""Import a portable bundle's pure-Python modules from one zip, with ``__file__`` left loose.

The portable editions are an embeddable CPython with a pip-installed
``Lib/site-packages``, and that folder was most of the ~12,000 files a portable
copy unpacked: the quill package alone was 5,836 loose ``.py`` files, pip 928,
numpy 921. Windows pays for every one of them -- in unzip time, antivirus
scanning, OneDrive and USB copies -- and none of them is data.

``scripts/pack_portable_site.py`` moves every packable ``.py`` into
``Lib/site-packages/_quillpack.zip`` (compiled code and its source) and leaves
everything else -- extension modules, DLLs, sounds, JSON catalogues, templates
-- exactly where it was. This module, copied beside the zip as
``_quillpack.py`` and installed by ``_quillpack.pth`` at interpreter start,
loads those modules back the way PyInstaller's FrozenImporter loads the
installed runtime's: **each module's ``__file__`` is still the loose path it
used to have**, and a package's ``__path__`` is still its loose folder. That is
the whole trick, and it is why the 157 ``Path(__file__).parent / "data"`` reads
under ``quill/`` (and docx's templates, certifi's bundle, wx's DLL folder) need
no change: the file they compute is still there, only the code moved.

Rules the loader keeps:

* **The pack wins over a stray loose copy.** Unzipping a new portable over an
  old folder leaves the old ``quill/**/*.py`` beside the zip; the path hook is
  ahead of the standard ``FileFinder``, so the old code is never imported. A
  background pass then deletes exactly those stale files (the paths the pack
  owns, nothing else) and records the build it cleaned for.
* **A pip upgrade wins over the pack.** The portable can still ``pip install``
  (AI SDK packs). When a packed distribution's ``*.dist-info`` no longer shows
  the version that was packed, its top-level names are released to the
  ordinary loose import, so an upgrade is never shadowed by the old copy --
  the failure that made vosk unusable when it was frozen into the runtime.
* **Anything not in the pack falls through** to a normal ``FileFinder`` for the
  same folder: extension modules, modules generated at run time (comtypes,
  pywin32's gen_py), files kept loose on purpose because something runs them
  by path.
* ``importlib.resources`` works: a package's resource reader is its loose
  folder, or -- for the few packages whose data was packed too (tzdata's 600
  zone files, read only through ``importlib.resources``) -- the zip itself.
* The zip carries compiled code only, as the installed runtime's PYZ does: a
  traceback names the file and line but shows no source text, and
  ``inspect.getsource`` raises ``OSError`` (which every caller in quill/ that
  can run in a shipped build must survive -- GATE-NOSRC). Carrying the source
  as well cost 26 MB on every download.

Standard library only, and no import of anything else from quill: it runs
before quill exists on ``sys.path`` in any useful sense.
"""

from __future__ import annotations

import _imp
import importlib.abc
import json
import marshal
import os
import sys
import threading
import time
import zipfile
from importlib import machinery
from importlib.machinery import ModuleSpec
from pathlib import Path
from typing import Any

PACK_NAME = "_quillpack.zip"
INDEX_MEMBER = "index.json"
PRUNED_MARKER = "_quillpack.pruned"
_PRUNE_LOCK = "_quillpack.pruning"
_FORMAT = 1


def _norm(path: str) -> str:
    return os.path.normcase(os.path.normpath(path))


class _Pack:
    """The opened zip and its index: one per process."""

    def __init__(self, root: str, zip_path: str, index: dict[str, Any]) -> None:
        self.root = root
        self.zip_path = zip_path
        self.build = str(index.get("build", ""))
        #: fullname -> (posix path relative to root, is_package)
        self.modules: dict[str, tuple[str, bool]] = {
            name: (str(entry[0]), bool(entry[1])) for name, entry in index["modules"].items()
        }
        #: top-level name -> [distribution name, version]
        self.dists: dict[str, list[str]] = dict(index.get("dists", {}))
        #: packages whose data files live in the zip too (under data/<rel>)
        self.resource_packed: set[str] = set(index.get("resource_packed", []))
        self.resources: list[str] = list(index.get("resources", []))
        #: files a fresh build removes as dead weight (stubs, headers, tests)
        self.dropped: list[str] = list(index.get("dropped", []))
        self._lock = threading.Lock()
        self._zip: zipfile.ZipFile | None = None
        self._res_zip: zipfile.ZipFile | None = None
        #: normcased folder -> {child name: is_package}, for find_spec and iter_modules
        self.children: dict[str, dict[str, bool]] = {}
        self._rebuild_children()

    def _rebuild_children(self) -> None:
        children: dict[str, dict[str, bool]] = {}
        for name, (rel, is_pkg) in self.modules.items():
            parent = os.path.dirname(os.path.dirname(rel)) if is_pkg else os.path.dirname(rel)
            folder = _norm(os.path.join(self.root, parent))
            children.setdefault(folder, {})[name.rpartition(".")[2]] = is_pkg
        self.children = children

    def release(self, tops: set[str]) -> None:
        """Stop serving these top-level names (a pip upgrade replaced them)."""
        if not tops:
            return
        self.modules = {
            name: entry
            for name, entry in self.modules.items()
            if name.partition(".")[0] not in tops
        }
        self.resource_packed -= tops
        self._rebuild_children()

    def read(self, member: str) -> bytes | None:
        with self._lock:
            if self._zip is None:
                self._zip = zipfile.ZipFile(self.zip_path)
            try:
                return self._zip.read(member)
            except KeyError:
                return None

    def resource_zip(self) -> zipfile.ZipFile:
        with self._lock:
            if self._res_zip is None:
                self._res_zip = zipfile.ZipFile(self.zip_path)
            return self._res_zip

    def origin(self, fullname: str) -> str:
        return os.path.join(self.root, *self.modules[fullname][0].split("/"))


class _DirReader:
    """``importlib.resources`` reader over a package's loose folder."""

    def __init__(self, folder: str) -> None:
        self._folder = folder

    def files(self) -> Path:
        return Path(self._folder)


class _ZipReader:
    """``importlib.resources`` reader over a package whose data was packed."""

    def __init__(self, pack: _Pack, rel_dir: str) -> None:
        self._pack = pack
        self._at = f"data/{rel_dir}/" if rel_dir else "data/"

    def files(self) -> Any:
        return zipfile.Path(self._pack.resource_zip(), self._at)


class PackLoader(importlib.abc.Loader):
    """Loads one packed module: code from the zip, ``__file__`` the loose path."""

    def __init__(self, pack: _Pack, fullname: str) -> None:
        self._pack = pack
        self.name = fullname
        self.path = pack.origin(fullname)

    # -- importlib.abc.Loader ------------------------------------------------
    def create_module(self, spec: ModuleSpec) -> None:
        return None

    def exec_module(self, module: Any) -> None:
        code = self.get_code(module.__name__)
        exec(code, module.__dict__)  # noqa: S102 - this IS the import system

    # -- InspectLoader / ExecutionLoader (runpy, linecache, inspect) -------
    def get_code(self, fullname: str) -> Any:
        data = self._pack.read(f"code/{fullname}")
        if data is None:
            raise ImportError(
                f"{fullname} is listed in {PACK_NAME} but missing from it", name=fullname
            )
        code = marshal.loads(data)
        _imp._fix_co_filename(code, self.path)  # type: ignore[attr-defined]
        return code

    def get_source(self, fullname: str) -> str | None:
        """None: the pack ships no source (see the module docstring)."""
        return None

    def is_package(self, fullname: str) -> bool:
        return self._pack.modules.get(fullname, ("", False))[1]

    def get_filename(self, fullname: str) -> str:
        return self.path

    def get_resource_reader(self, fullname: str) -> Any:
        if not self.is_package(fullname):
            return None
        rel = os.path.dirname(self._pack.modules[fullname][0])
        if fullname.partition(".")[0] in self._pack.resource_packed:
            return _ZipReader(self._pack, rel)
        return _DirReader(os.path.dirname(self.path))


class PackPathFinder:
    """Path-entry finder for one folder the pack serves, falling back to FileFinder."""

    def __init__(self, pack: _Pack, path: str) -> None:
        self._pack = pack
        self.path = path
        self._key = _norm(path)
        self._fallback = machinery.FileFinder(path, *_LOADER_DETAILS)

    def find_spec(self, fullname: str, target: Any = None) -> ModuleSpec | None:
        child = fullname.rpartition(".")[2]
        packed = self._pack.children.get(self._key, {})
        if child in packed and fullname in self._pack.modules:
            loader = PackLoader(self._pack, fullname)
            is_pkg = packed[child]
            spec = ModuleSpec(fullname, loader, origin=loader.path, is_package=is_pkg)
            spec.has_location = True
            if is_pkg:
                spec.submodule_search_locations = [os.path.dirname(loader.path)]
            return spec
        return self._fallback.find_spec(fullname, target)

    def invalidate_caches(self) -> None:
        self._fallback.invalidate_caches()

    def iter_modules(self, prefix: str = "") -> Any:
        """pkgutil support: packed children first, then whatever is loose."""
        import pkgutil

        seen: set[str] = set()
        for name, is_pkg in sorted(self._pack.children.get(self._key, {}).items()):
            seen.add(name)
            yield prefix + name, is_pkg
        for name, is_pkg in pkgutil._iter_file_finder_modules(self._fallback, prefix):  # type: ignore[attr-defined]
            if name[len(prefix) :] not in seen:
                yield name, is_pkg


_PACK: _Pack | None = None

#: What a plain FileFinder for site-packages recognises, in CPython's order.
_LOADER_DETAILS = (
    (machinery.ExtensionFileLoader, machinery.EXTENSION_SUFFIXES),
    (machinery.SourceFileLoader, machinery.SOURCE_SUFFIXES),
    (machinery.SourcelessFileLoader, machinery.BYTECODE_SUFFIXES),
)


def _installed_dists(root: str) -> set[tuple[str, str]]:
    """``(normalized name, version)`` of every ``*.dist-info`` in *root*."""
    found: set[tuple[str, str]] = set()
    try:
        names = os.listdir(root)
    except OSError:
        return found
    for entry in names:
        if not entry.lower().endswith(".dist-info"):
            continue
        stem = entry[: -len(".dist-info")]
        name, _, version = stem.partition("-")
        found.add((normalize_dist(name), version))
    return found


def normalize_dist(name: str) -> str:
    """PEP 503-style name, the form the index records."""
    out = []
    previous_sep = False
    for ch in name.lower():
        if ch in "-_.":
            if not previous_sep:
                out.append("-")
            previous_sep = True
        else:
            out.append(ch)
            previous_sep = False
    return "".join(out)


def upgraded_tops(pack: _Pack) -> set[str]:
    """Top-level names whose packed distribution is no longer the installed one."""
    installed = _installed_dists(pack.root)
    released: set[str] = set()
    for top, (dist, version) in pack.dists.items():
        if (normalize_dist(dist), version) not in installed:
            released.add(top)
    return released


def stale_loose_files(pack: _Pack) -> list[str]:
    """Loose files the pack replaces that are still on disk (an unzip over an old copy)."""
    stale: list[str] = []
    rels = [rel for rel, _pkg in pack.modules.values()]
    rels += [rel for rel in pack.resources if rel.partition("/")[0] in pack.resource_packed]
    # Dead weight a fresh build drops, of distributions the pack still serves
    # (a pip-upgraded one is left to pip).
    served = {name.partition(".")[0] for name in pack.modules}
    rels += [rel for rel in pack.dropped if rel.partition("/")[0] in served]
    for rel in rels:
        loose = os.path.join(pack.root, *rel.split("/"))
        if os.path.isfile(loose):
            stale.append(loose)
    return stale


def prune_stale(pack: _Pack) -> int:
    """Delete the stale loose copies, once per build. Silent; returns how many went."""
    marker = os.path.join(pack.root, PRUNED_MARKER)
    if _already_pruned(pack):
        return 0
    lock = os.path.join(pack.root, _PRUNE_LOCK)
    try:
        if os.path.exists(lock) and time.time() - os.path.getmtime(lock) > 600:
            os.unlink(lock)  # a pass that died; take it over
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except OSError:
        return 0  # another process is pruning, or the folder is read-only
    removed = 0
    failed = 0
    try:
        os.close(fd)
        for loose in stale_loose_files(pack):
            try:
                os.unlink(loose)
                removed += 1
            except OSError:
                failed += 1
            cache = os.path.join(os.path.dirname(loose), "__pycache__")
            if os.path.isdir(cache):
                stem = os.path.splitext(os.path.basename(loose))[0] + "."
                for name in os.listdir(cache):
                    if name.startswith(stem):
                        try:
                            os.unlink(os.path.join(cache, name))
                        except OSError:
                            pass
        if not failed:
            with open(marker, "w", encoding="utf-8") as handle:
                handle.write(pack.build)
    except OSError:
        pass
    finally:
        try:
            os.unlink(lock)
        except OSError:
            pass
    return removed


def _hook(path: str) -> PackPathFinder:
    pack = _PACK
    if pack is None or _norm(path) not in pack.children:
        raise ImportError("not a packed folder")
    try:
        return PackPathFinder(pack, path)
    except Exception as exc:  # noqa: BLE001 - a hook that raises anything else breaks every import
        raise ImportError(f"pack finder unavailable: {exc}") from exc


def install(root: str | None = None, *, prune: bool = True) -> bool:
    """Serve the pack in *root* (default: this file's folder). False when there is none.

    Idempotent. Called by ``_quillpack.pth`` while ``site`` starts up.
    """
    global _PACK
    if _PACK is not None:
        return True
    root = os.path.abspath(root or os.path.dirname(os.path.abspath(__file__)))
    zip_path = os.path.join(root, PACK_NAME)
    try:
        with zipfile.ZipFile(zip_path) as zf:
            index = json.loads(zf.read(INDEX_MEMBER))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile):
        return False
    if index.get("format") != _FORMAT or index.get("python") != "{}.{}".format(
        *sys.version_info[:2]
    ):
        return False
    pack = _Pack(root, zip_path, index)
    pack.release(upgraded_tops(pack))
    _PACK = pack
    sys.path_hooks.insert(0, _hook)
    # site-packages is already cached with a FileFinder (it found this file);
    # drop the cached finders of every folder the pack serves.
    for folder in list(sys.path_importer_cache):
        if isinstance(folder, str) and _norm(folder) in pack.children:
            del sys.path_importer_cache[folder]
    # The build's own probes run the bundle before it is zipped; a marker they
    # wrote would ship and tell an unzip-over-an-old-copy there was nothing to do.
    if os.environ.get("QUILL_SITE_PACK_NO_PRUNE"):
        prune = False
    if prune and not _already_pruned(pack):
        # Off the start-up path: scanning ~8,000 paths costs a USB stick real
        # time, and an old copy's leftovers are harmless meanwhile (the hook
        # above already serves the pack ahead of them).
        threading.Thread(
            target=prune_stale, args=(pack,), name="quillpack-prune", daemon=True
        ).start()
    return True


def _already_pruned(pack: _Pack) -> bool:
    try:
        with open(os.path.join(pack.root, PRUNED_MARKER), encoding="utf-8") as handle:
            return handle.read().strip() == pack.build
    except OSError:
        return False
