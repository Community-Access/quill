"""The directory of free plugins, and installing one (``winamp.md`` 5.5).

The directory is a JSON list shipped in the build
(``quill/data/player_plugins/directory.json``), so browsing it needs no
network at all. Each entry says what the plugin does in one plain sentence,
its licence, its author's pages, whether the author needs an account, and --
only for a plugin whose licence lets anyone pass it on (GPL, AGPL, MIT, BSD,
with its source published) -- a pinned download: the author's own URL, the
version, the size and the **SHA-256**. Everything else is "Open Download
Page" plus "Add a Plugin I Downloaded".

**The signature.** The directory carries an Ed25519 signature
(``signature_ed25519``) made with the family's feed key, over the same
canonical JSON the QuillVille catalogue uses
(:mod:`quill.core.quillville.signature`), so one key and one verifier serve
both. A signature that is present must verify, or the directory is refused.
A directory with **no** signature is accepted only as the copy bundled in the
build (whose integrity is the installer's), and :attr:`PluginDirectory.signed`
says so; a directory from anywhere else must be signed. The private key is a
GitHub secret, so signing is the publisher's step
(``scripts/sign_plugin_directory.py``).

**Installing** (:func:`install_entry`): the bytes come from the author's URL
through :func:`quill.core.release_assets.download_verified` -- HTTPS only,
size-limited, the SHA-256 checked before a byte is unpacked -- and only the
named ``.vst3`` bundles are unpacked, into the per-user plugin folder, with
every path checked so nothing lands outside it. Player asks before it
downloads (the host and the size) and again before it adds the plugin to the
chain.

wx-free and strict-typed.
"""

from __future__ import annotations

import json
import re
import shutil
import tempfile
import zipfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urlparse

from quill.core.media.plugin_host.errors import PluginDirectoryError, PluginInstallError

SCHEMA = "quill.player.plugin-directory/1"
SIGNATURE_FIELD = "signature_ed25519"
#: Hosts a direct download may come from: the authors' GitHub releases.
DOWNLOAD_HOSTS = frozenset({"github.com"})
#: No plugin archive is anywhere near this; a bigger one is refused.
MAX_ARCHIVE_BYTES = 200 * 1024 * 1024
MAX_UNPACKED_BYTES = 600 * 1024 * 1024
_SHA256 = re.compile(r"^[0-9a-f]{64}$")

Download = Callable[[str, Path, str], Path]
"""``download(url, dest, sha256) -> dest``: fetch and verify (injectable for tests)."""


@dataclass(frozen=True)
class DirectDownload:
    """A pinned download from the author's own release."""

    url: str
    version: str
    sha256: str
    size: int
    kind: str  # "zip" (unpack the named bundles) or "vst3" (one plugin file)
    bundles: tuple[str, ...]  # paths inside the zip, each a ``.vst3`` bundle

    @property
    def host(self) -> str:
        return urlparse(self.url).hostname or ""

    @property
    def size_words(self) -> str:
        megabytes = self.size / (1024 * 1024)
        return f"{megabytes:.0f} MB" if megabytes >= 1 else f"{self.size // 1024} KB"


@dataclass(frozen=True)
class DirectoryEntry:
    """One plugin the directory lists."""

    id: str
    name: str
    author: str
    description: str
    licence: str
    formats: tuple[str, ...]
    homepage: str
    download_page: str
    redistributable: bool
    account_note: str = ""
    accessibility_note: str = ""
    direct: DirectDownload | None = None

    @property
    def can_install(self) -> bool:
        """True when Player may fetch it itself (a licence that allows it)."""
        return self.direct is not None and self.redistributable

    @property
    def summary(self) -> str:
        """The list row: the name, then what it does, then how it is installed."""
        return self.row(installed=False)

    def row(self, *, installed: bool) -> str:
        """The list row; once installed, it says so instead of how to get it."""
        if installed:
            how = "Installed"
        elif self.can_install:
            how = "Player can download and install it"
        else:
            how = "From its author's page"
        extra = f" {self.account_note}" if self.account_note else ""
        return f"{self.name}: {self.description} {how}.{extra}"

    @property
    def details(self) -> str:
        """Everything the directory knows, in sentences, for the details field."""
        lines = [
            f"{self.name}, by {self.author}.",
            self.description,
            f"Licence: {self.licence}.",
            f"Formats: {', '.join(self.formats)}.",
        ]
        if self.can_install and self.direct is not None:
            lines.append(
                f"Player can download version {self.direct.version} "
                f"({self.direct.size_words}) from {self.direct.host} and check it."
            )
        else:
            lines.append(
                "Its licence does not let QUILL pass it on, so you download it from "
                "the author's page and then add it with Add a Plugin I Downloaded."
            )
        if self.account_note:
            lines.append(self.account_note)
        if self.accessibility_note:
            lines.append(self.accessibility_note)
        lines.append(f"Author's page: {self.homepage}")
        return "\n".join(lines)


@dataclass(frozen=True)
class PluginDirectory:
    entries: tuple[DirectoryEntry, ...]
    signed: bool  # False only for the bundled copy before the publisher signs it

    def get(self, entry_id: str) -> DirectoryEntry | None:
        return next((e for e in self.entries if e.id == entry_id), None)


def _text(row: Mapping[str, Any], key: str, *, required: bool = True) -> str:
    value = row.get(key, "")
    if not isinstance(value, str) or (required and not value.strip()):
        raise PluginDirectoryError(f"A directory entry has no {key}.")
    return value.strip()


def _https(url: str, what: str) -> str:
    if urlparse(url).scheme != "https":
        raise PluginDirectoryError(f"The {what} link is not https: {url}")
    return url


def _direct(row: object, entry_id: str) -> DirectDownload | None:
    if row is None:
        return None
    if not isinstance(row, Mapping):
        raise PluginDirectoryError(f"{entry_id}: the download is not an object.")
    url = _https(_text(row, "url"), "download")
    if (urlparse(url).hostname or "") not in DOWNLOAD_HOSTS:
        raise PluginDirectoryError(
            f"{entry_id}: downloads come only from {sorted(DOWNLOAD_HOSTS)}."
        )
    sha256 = _text(row, "sha256").lower()
    if not _SHA256.match(sha256):
        raise PluginDirectoryError(f"{entry_id}: the SHA-256 is not 64 hex digits.")
    size = row.get("size")
    if not isinstance(size, int) or not 0 < size <= MAX_ARCHIVE_BYTES:
        raise PluginDirectoryError(f"{entry_id}: the size is missing or too large.")
    kind = _text(row, "kind")
    bundles = row.get("bundles", [])
    names = tuple(str(b) for b in bundles) if isinstance(bundles, list) else ()
    if kind not in ("zip", "vst3"):
        raise PluginDirectoryError(f"{entry_id}: unknown download kind {kind!r}.")
    if kind == "zip" and not names:
        raise PluginDirectoryError(f"{entry_id}: a zip download must name its bundles.")
    for name in names:
        if not name.lower().endswith(".vst3") or ".." in PurePosixPath(name).parts:
            raise PluginDirectoryError(f"{entry_id}: {name!r} is not a bundle path.")
    return DirectDownload(
        url=url,
        version=_text(row, "version"),
        sha256=sha256,
        size=size,
        kind=kind,
        bundles=names,
    )


def parse_directory(payload: Mapping[str, Any], *, signed: bool) -> PluginDirectory:
    """Validate *payload*; :class:`PluginDirectoryError` names the first problem."""
    if payload.get("schema") != SCHEMA:
        raise PluginDirectoryError("This is not a QUILL Player plugin directory.")
    rows = payload.get("plugins")
    if not isinstance(rows, list):
        raise PluginDirectoryError("The plugin directory has no plugin list.")
    entries = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, Mapping):
            raise PluginDirectoryError("A directory entry is not an object.")
        entry_id = _text(row, "id")
        if entry_id in seen:
            raise PluginDirectoryError(f"{entry_id} is listed twice.")
        seen.add(entry_id)
        formats = row.get("formats", [])
        redistributable = row.get("redistributable")
        if not isinstance(redistributable, bool):
            raise PluginDirectoryError(f"{entry_id}: say whether it may be redistributed.")
        direct = _direct(row.get("direct"), entry_id)
        if direct is not None and not redistributable:
            raise PluginDirectoryError(
                f"{entry_id}: a plugin that may not be redistributed cannot be downloaded."
            )
        entries.append(
            DirectoryEntry(
                id=entry_id,
                name=_text(row, "name"),
                author=_text(row, "author"),
                description=_text(row, "description"),
                licence=_text(row, "licence"),
                formats=tuple(str(f) for f in formats) if isinstance(formats, list) else (),
                homepage=_https(_text(row, "homepage"), "homepage"),
                download_page=_https(_text(row, "download_page"), "download page"),
                redistributable=redistributable,
                account_note=_text(row, "account_note", required=False),
                accessibility_note=_text(row, "accessibility_note", required=False),
                direct=direct,
            )
        )
    return PluginDirectory(entries=tuple(entries), signed=signed)


PublicKey = Callable[[], str]


#: True once the bundled directory has been signed (Jeff, 2026-12-24: "sign the
#: plugin directory: yes"). From then on even the bundled copy must carry a
#: signature that verifies, so removing it is no way round the check. The
#: signing workflow (``release-feeds.yml``'s sign job, via
#: ``scripts/sign_plugin_directory.py --require``) sets it in the same change
#: that adds the first signature; ``test_library_directory.py`` fails a signed
#: directory with this still False.
BUNDLED_SIGNATURE_REQUIRED = False


def verify_directory_text(
    text: str | bytes, *, bundled: bool, public_key: PublicKey | None = None
) -> PluginDirectory:
    """Parse and check a directory; refuse a bad signature, and an unsigned one
    unless it is the copy bundled in the build."""
    from quill.core.quillville.signature import verify_catalogue

    try:
        raw = json.loads(text)
    except (ValueError, UnicodeDecodeError) as error:
        raise PluginDirectoryError(f"The plugin directory is not valid JSON: {error}") from error
    if not isinstance(raw, dict):
        raise PluginDirectoryError("The plugin directory is not a JSON object.")
    has_signature = bool(str(raw.get(SIGNATURE_FIELD, "") or "").strip())
    if has_signature:
        if not verify_catalogue(raw, public_key=public_key):
            raise PluginDirectoryError(
                "The plugin directory's signature does not match. It may have been changed."
            )
    elif not bundled or BUNDLED_SIGNATURE_REQUIRED:
        raise PluginDirectoryError("The plugin directory is not signed.")
    return parse_directory(raw, signed=has_signature)


def bundled_directory_path() -> Path:
    return Path(__file__).resolve().parents[3] / "data" / "player_plugins" / "directory.json"


def load_bundled_directory(path: Path | None = None) -> PluginDirectory:
    """The directory shipped in the build."""
    source = path or bundled_directory_path()
    try:
        text = source.read_bytes()
    except OSError as error:
        raise PluginDirectoryError("The plugin directory is missing from this build.") from error
    return verify_directory_text(text, bundled=True)


# -- installing --------------------------------------------------------------------


def _default_download(url: str, dest: Path, sha256: str) -> Path:
    from quill.core.release_assets import ReleaseAssetError, download_verified

    try:
        return download_verified(url, dest, sha256=sha256, label="Downloading the plugin...")
    except ReleaseAssetError as error:
        raise PluginInstallError(str(error)) from error


def _safe_member(name: str, prefix: str) -> PurePosixPath | None:
    """The member's path below *prefix*'s parent, or None when it is not under it."""
    path = PurePosixPath(name.replace("\\", "/"))
    bundle = PurePosixPath(prefix)
    if path.is_absolute() or ".." in path.parts or any(":" in p for p in path.parts):
        return None
    if path != bundle and bundle not in path.parents:
        return None
    return path.relative_to(bundle.parent) if bundle.parent != PurePosixPath(".") else path


def _replace_into(staged: Path, final: Path) -> None:
    if final.is_dir():
        shutil.rmtree(final)
    elif final.exists():
        final.unlink()
    final.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(staged), str(final))


def unpack_bundles(archive: Path, bundles: Sequence[str], root: Path) -> list[Path]:
    """Unpack only *bundles* from *archive* into *root*; return the installed bundles.

    Every member is checked: nothing absolute, nothing with ``..``, nothing
    outside a named bundle, and no more than :data:`MAX_UNPACKED_BYTES` in all.
    """
    installed: list[Path] = []
    try:
        with zipfile.ZipFile(archive) as zf:
            members = zf.infolist()
            total = 0
            with tempfile.TemporaryDirectory(prefix="quill-plugin-") as tmp:
                staging = Path(tmp)
                for bundle in bundles:
                    found = False
                    for info in members:
                        rel = _safe_member(info.filename, bundle)
                        if rel is None:
                            continue
                        found = True
                        if info.is_dir():
                            continue
                        total += info.file_size
                        if total > MAX_UNPACKED_BYTES:
                            raise PluginInstallError("The plugin archive unpacks too large.")
                        target = staging / Path(*rel.parts)
                        target.parent.mkdir(parents=True, exist_ok=True)
                        with zf.open(info) as src, target.open("wb") as dst:
                            shutil.copyfileobj(src, dst)
                    if not found:
                        raise PluginInstallError(
                            f"{PurePosixPath(bundle).name} is not in the download."
                        )
                    name = PurePosixPath(bundle).name
                    final = root / name
                    _replace_into(staging / name, final)
                    installed.append(final)
    except zipfile.BadZipFile as error:
        raise PluginInstallError("The download is not a zip file.") from error
    return installed


def install_entry(
    entry: DirectoryEntry,
    root: Path,
    *,
    download: Download | None = None,
) -> list[Path]:
    """Download *entry* from its author, check its SHA-256, and install it.

    Returns the installed plugin paths (bundle folders, or one ``.vst3`` file).
    Raises :class:`PluginInstallError` with a plain reason; nothing is left
    half-installed, because bytes are only unpacked after the hash matched.
    """
    direct = entry.direct
    if direct is None or not entry.can_install:
        raise PluginInstallError(f"{entry.name} is installed from its author's page.")
    fetch = download or _default_download
    with tempfile.TemporaryDirectory(prefix="quill-plugin-dl-") as tmp:
        name = PurePosixPath(urlparse(direct.url).path).name or "plugin.bin"
        archive = fetch(direct.url, Path(tmp) / name, direct.sha256)
        from quill.core.media.plugin_host.library import sha256_file

        if sha256_file(archive) != direct.sha256:  # never trust the fetcher alone
            raise PluginInstallError(
                f"{entry.name} did not match its published checksum, so it was not installed."
            )
        if direct.kind == "vst3":
            final = root / name
            _replace_into(archive, final)
            return [final]
        return unpack_bundles(archive, direct.bundles, root)


def installed_paths(entry: DirectoryEntry, root: Path) -> list[Path]:
    """Where *entry* sits in *root* once Player installed it; [] when it is not there.

    Known only for a plugin Player downloads itself (its bundle names are in the
    directory); one fetched from its author's page could be named anything.
    """
    direct = entry.direct
    if direct is None:
        return []
    if direct.kind == "vst3":
        names = [PurePosixPath(urlparse(direct.url).path).name]
    else:
        names = [PurePosixPath(bundle).name for bundle in direct.bundles]
    paths = [root / name for name in names if name]
    return paths if paths and all(path.exists() for path in paths) else []


def is_64bit_pe(head: bytes) -> bool:
    """True when *head* (a file's first bytes) is a 64-bit x64 Windows binary."""
    if len(head) < 64 or head[:2] != b"MZ":
        return False
    offset = int.from_bytes(head[60:64], "little")
    if offset + 6 > len(head) or head[offset : offset + 4] != b"PE\0\0":
        return False
    return int.from_bytes(head[offset + 4 : offset + 6], "little") == 0x8664


def install_downloaded(picked: Path, root: Path) -> list[Path]:
    """Add a Plugin I Downloaded: a ``.vst3`` (file or the binary inside a bundle) or a zip.

    A bundle is copied whole into the per-user folder, so Player only ever loads
    from a folder it owns or one the user chose; a zip has every ``.vst3``
    bundle or file in it unpacked, with the same path checks as a download.
    """
    if picked.suffix.lower() == ".zip":
        try:
            with zipfile.ZipFile(picked) as zf:
                names = [i.filename.replace("\\", "/") for i in zf.infolist()]
        except zipfile.BadZipFile as error:
            raise PluginInstallError(f"{picked.name} is not a zip file.") from error
        tops: dict[str, str] = {}  # installed name -> path in the zip
        with zipfile.ZipFile(picked) as zf:
            for name in names:
                parts = PurePosixPath(name).parts
                for index, part in enumerate(parts):
                    if not part.lower().endswith(".vst3"):
                        continue
                    top = "/".join(parts[: index + 1])
                    single = index == len(parts) - 1 and not name.endswith("/")
                    # A one-file plugin is kept only when it is 64-bit: TDR Nova's
                    # zip has a Win32 and an x64 file of the same name.
                    if single and not is_64bit_pe(zf.read(name)[:4096]):
                        break
                    tops.setdefault(part.casefold(), top)
                    break
        if not tops:
            raise PluginInstallError(f"{picked.name} has no 64-bit VST3 plugin in it.")
        return unpack_bundles(picked, list(tops.values()), root)
    if picked.suffix.lower() != ".vst3":
        raise PluginInstallError(f"{picked.name} is not a VST3 plugin or a zip.")
    source = picked
    for parent in picked.parents:  # the binary inside Name.vst3/Contents/x86_64-win/
        if parent.suffix.lower() == ".vst3":
            source = parent
    if source.is_file() and not is_64bit_pe(source.read_bytes()[:4096]):
        raise PluginInstallError(
            f"{source.stem} is a 32-bit plugin; QUILL Player loads 64-bit plugins only."
        )
    final = root / source.name
    if source.resolve() == final.resolve():
        return [final]
    with tempfile.TemporaryDirectory(prefix="quill-plugin-add-") as tmp:
        staged = Path(tmp) / source.name
        if source.is_dir():
            shutil.copytree(source, staged)
        else:
            shutil.copy2(source, staged)
        _replace_into(staged, final)
    return [final]


__all__ = [
    "DOWNLOAD_HOSTS",
    "SCHEMA",
    "DirectDownload",
    "DirectoryEntry",
    "PluginDirectory",
    "bundled_directory_path",
    "install_downloaded",
    "install_entry",
    "installed_paths",
    "is_64bit_pe",
    "load_bundled_directory",
    "parse_directory",
    "unpack_bundles",
    "verify_directory_text",
]
