"""The plugin support download: pedalboard and PyAV for a copy that lacks them.

The shared QuillVille runtime carries both (winamp.md decision 2), so the
installed Player never needs this. The portable Player zip does not (Jeff,
2026-12-24: "don't bundle the plugin packages; let users download them"), so
turning plugins on there offers one consented download instead:

* **What:** one zip of the packages' own folders (``pedalboard``,
  ``pedalboard_native``, ``av``, ``av.libs`` and their dist-info), for one
  Python version and platform, as pip installs them.
* **From where:** a QUILL GitHub release asset named in the bundled manifest
  (``quill/data/player_plugins/support.json``), pinned by size and SHA-256 and
  checked before unpacking (``release_assets.download_verified``).
* **Into:** the per-user :func:`support_root` -- never beside the program.
* **Who reads it:** only the helper process adds the folder to its path
  (:func:`add_to_path`), so pedalboard is still imported by the helper alone
  (the GPL boundary, ``test_gpl_boundary.py``). Player only *looks* for the
  packages there (:func:`missing`), with no import.

Until the package is published its manifest entry has no URL, and Player says
plainly that plugins need the plugin support download, which is not ready yet.

Manifest (``quill.player.plugin-support/1``)::

    {"schema": "quill.player.plugin-support/1",
     "packages": [{"python": "3.13", "platform": "win_amd64",
                   "version": "1", "url": "https://github.com/...zip",
                   "sha256": "<64 hex>", "size": 76400000,
                   "provides": ["pedalboard", "av"]}]}
"""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import shutil
import sys
import sysconfig
import tempfile
import zipfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from quill.core.media.plugin_host.errors import PluginInstallError

__all__ = [
    "MANIFEST_SCHEMA",
    "NEEDED",
    "SupportPackage",
    "add_to_path",
    "bundled_manifest_path",
    "install_support",
    "missing",
    "parse_manifest",
    "support_for_this_python",
    "support_root",
]

MANIFEST_SCHEMA = "quill.player.plugin-support/1"
#: What the helper imports that the portable Player may lack.
NEEDED: tuple[str, ...] = ("pedalboard", "av", "sounddevice", "numpy")
DOWNLOAD_HOSTS = frozenset({"github.com"})
MAX_UNPACKED_BYTES = 400 * 1024 * 1024


@dataclass(frozen=True)
class SupportPackage:
    python: str  # "3.13"
    platform: str  # "win_amd64"
    version: str
    url: str  # "" until published
    sha256: str
    size: int
    provides: tuple[str, ...]

    @property
    def published(self) -> bool:
        return bool(self.url and len(self.sha256) == 64 and self.size > 0)

    @property
    def host(self) -> str:
        from urllib.parse import urlsplit

        return urlsplit(self.url).hostname or ""

    @property
    def size_words(self) -> str:
        return f"{max(1, round(self.size / 1_000_000))} MB"


def _tag() -> tuple[str, str]:
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    platform = sysconfig.get_platform().replace("-", "_").replace(".", "_")
    return version, {"win_amd64": "win_amd64"}.get(platform, platform)


def support_root(base: Path | None = None) -> Path:
    """Per-user, per-Python: where the support download is unpacked."""
    if base is None:
        from quill.core.paths import machine_local_dir

        base = machine_local_dir()
    version, platform = _tag()
    return base / "player-plugins" / "support" / f"py{version.replace('.', '')}-{platform}"


def missing(root: Path | None = None, needed: Sequence[str] = NEEDED) -> list[str]:
    """What the helper could not import -- from this Python or the support folder.

    Looks only (``find_spec``); nothing is imported into the calling process.
    """
    folder = str(root if root is not None else support_root())
    sys.path_importer_cache.pop(folder, None)  # it may have just been unpacked
    gone = []
    for name in needed:
        if importlib.util.find_spec(name) is not None:
            continue
        if importlib.machinery.PathFinder.find_spec(name, [folder]) is not None:
            continue
        gone.append(name)
    return gone


def add_to_path(root: Path | None = None) -> None:
    """The helper's first step: let it import what the support download put there."""
    folder = root if root is not None else support_root()
    if folder.is_dir() and str(folder) not in sys.path:
        sys.path.append(str(folder))


def parse_manifest(payload: object) -> list[SupportPackage]:
    if not isinstance(payload, dict) or payload.get("schema") != MANIFEST_SCHEMA:
        raise PluginInstallError("The plugin support list is not one Player understands.")
    rows = payload.get("packages")
    packages = []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict):
            continue
        url = str(row.get("url") or "")
        if url and (not url.startswith("https://") or _host(url) not in DOWNLOAD_HOSTS):
            raise PluginInstallError("The plugin support download must come from github.com.")
        sha = str(row.get("sha256") or "").lower()
        if url and (len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha)):
            raise PluginInstallError("The plugin support download has no valid SHA-256.")
        size = row.get("size")
        packages.append(
            SupportPackage(
                python=str(row.get("python") or ""),
                platform=str(row.get("platform") or ""),
                version=str(row.get("version") or ""),
                url=url,
                sha256=sha,
                size=int(size) if isinstance(size, int) else 0,
                provides=tuple(str(p) for p in row.get("provides") or ()),
            )
        )
    return packages


def _host(url: str) -> str:
    from urllib.parse import urlsplit

    return urlsplit(url).hostname or ""


def bundled_manifest_path() -> Path:
    return Path(__file__).resolve().parents[3] / "data" / "player_plugins" / "support.json"


def support_for_this_python(path: Path | None = None) -> SupportPackage | None:
    """This Python's entry in the bundled manifest (published or not), or None."""
    source = path or bundled_manifest_path()
    try:
        packages = parse_manifest(json.loads(source.read_text(encoding="utf-8")))
    except (OSError, ValueError, PluginInstallError):
        return None
    version, platform = _tag()
    return next((p for p in packages if p.python == version and p.platform == platform), None)


def _default_download(url: str, dest: Path, sha256: str) -> Path:
    from quill.core.release_assets import ReleaseAssetError, download_verified

    try:
        return download_verified(url, dest, sha256=sha256, label="Downloading plugin support...")
    except ReleaseAssetError as error:
        raise PluginInstallError(str(error)) from error


def _member(name: str) -> PurePosixPath | None:
    path = PurePosixPath(name.replace("\\", "/"))
    if path.is_absolute() or ".." in path.parts or any(":" in p for p in path.parts):
        return None
    return path


def install_support(
    package: SupportPackage,
    root: Path | None = None,
    *,
    download: Callable[[str, Path, str], Path] | None = None,
) -> Path:
    """Fetch *package*, check it, and unpack it into *root*; returns *root*."""
    if not package.published:
        raise PluginInstallError("The plugin support download is not available yet.")
    import hashlib

    folder = root if root is not None else support_root()
    fetch = download or _default_download
    with tempfile.TemporaryDirectory(prefix="quill-plugin-support-") as scratch:
        archive = fetch(package.url, Path(scratch) / "support.zip", package.sha256)
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        if digest != package.sha256:
            raise PluginInstallError(
                "The download does not match its checksum, so it was not installed."
            )
        staged = Path(scratch) / "unpacked"
        total = 0
        with zipfile.ZipFile(archive) as zf:
            for info in zf.infolist():
                member = _member(info.filename)
                if member is None or info.is_dir():
                    continue
                total += info.file_size
                if total > MAX_UNPACKED_BYTES:
                    raise PluginInstallError("The download unpacks larger than it should.")
                target = staged.joinpath(*member.parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
        if folder.exists():
            shutil.rmtree(folder)
        folder.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(staged), str(folder))
    return folder
