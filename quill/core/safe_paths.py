"""One shared place for path, archive and file-name safety (family #3847).

Untrusted names (feed titles, archive members, stored ids, remote file names)
become file names and folder paths all over the app. This module is the single
set of checks they go through:

* :func:`is_device_name` -- Windows reserved device names, with or without an
  extension or trailing dots/spaces.
* :func:`safe_filename` -- one untrusted string as one legal Windows file name.
* :func:`safe_join` / :func:`resolve_within` -- a relative untrusted path joined
  under a base folder, refusing ``..``, absolute, drive-relative, UNC, NTFS
  stream (``a.txt:stream``), device-name parts and anything that resolves
  (through links or junctions) outside the base.
* :func:`unique_name` / :func:`unique_path` -- a name that collides with
  nothing already taken, instead of overwriting.
* :func:`safe_extract_zip` / :func:`safe_extract_tar` -- contained extraction
  with member-count, total-size and compression-ratio caps, refusing symlinks,
  reparse points and every unsafe member name.

wx-free, strict-typed.
"""

from __future__ import annotations

import re
import shutil
import stat
import tarfile
import zipfile
import zlib
from collections.abc import Callable, Iterable
from pathlib import Path, PurePosixPath, PureWindowsPath

from quill.core.error_codes import CodedError

__all__ = [
    "MAX_ARCHIVE_FILES",
    "MAX_ARCHIVE_RATIO",
    "MAX_ARCHIVE_TOTAL",
    "UnsafeArchiveError",
    "UnsafePathError",
    "is_device_name",
    "is_reparse_point",
    "is_unsafe_relative",
    "remove_tree_quietly",
    "resolve_within",
    "safe_extract_tar",
    "safe_extract_zip",
    "safe_filename",
    "safe_join",
    "unique_name",
    "unique_path",
]

#: Defaults: far above any real office/sound/tool archive, far below a bomb.
MAX_ARCHIVE_FILES = 20_000
MAX_ARCHIVE_TOTAL = 2 * 1024 * 1024 * 1024  # 2 GiB uncompressed
MAX_ARCHIVE_RATIO = 200
_RATIO_MIN_COMPRESSED = 1024

_RESERVED = frozenset(
    {"con", "prn", "aux", "nul", "conin$", "conout$"}
    | {f"com{i}" for i in range(1, 10)}
    | {f"lpt{i}" for i in range(1, 10)}
)
_CONTROL = re.compile(r'[\x00-\x1f\x7f<>:"/\\|?*]')


class UnsafePathError(CodedError):
    """A name or path that would leave its folder or name a device or stream."""

    code = "QUILL-PATH-UNSAFE"


class UnsafeArchiveError(CodedError):
    """An archive that is too big, too dense, or has an unsafe member."""

    code = "QUILL-ARCHIVE-UNSAFE"


def is_device_name(name: str) -> bool:
    """True when *name* is, or starts like, a Windows reserved device name.

    ``CON``, ``con.txt``, ``NUL.tar.gz``, ``COM1 .x`` and ``LPT9.`` all count:
    Windows ignores the extension, trailing dots and trailing spaces.
    """
    base = str(name).strip().split(".", 1)[0].rstrip(" ").casefold()
    return base in _RESERVED


def safe_filename(name: str, *, fallback: str = "file", max_chars: int = 120) -> str:
    """*name* as one legal Windows file name (keeps a short extension).

    Control characters and ``\\ / : * ? " < > |`` become ``_``; trailing dots and
    spaces go (Windows drops them silently); a device name, empty result or
    dot-only name becomes *fallback*; the length is capped keeping the extension.
    A name holding a colon (an NTFS alternate data stream) has the colon replaced,
    so it can never address a stream.
    """
    text = _CONTROL.sub("_", str(name)).strip()
    text = text.rstrip(" .")
    text = text.lstrip(" ")
    if not text or set(text) <= {".", "_", " "}:
        return fallback
    stem, dot, ext = text.rpartition(".")
    if not dot:
        stem, ext = text, ""
    elif not stem:
        stem, ext = text, ""  # a dotfile: keep whole
    suffix = f".{ext}" if ext and len(ext) <= 16 else ""
    if not suffix:
        stem = text
    stem = stem[: max(1, max_chars - len(suffix))].rstrip(" .")
    result = f"{stem}{suffix}"
    if is_device_name(result):
        return fallback if not suffix else f"_{result}"
    return result or fallback


def is_reparse_point(path: Path) -> bool:
    """True when *path* is a symlink, junction or other reparse point."""
    try:
        if path.is_symlink():
            return True
        attrs = getattr(path.lstat(), "st_file_attributes", 0)
        return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
    except OSError:
        return False


def _check_parts(name: str) -> list[str]:
    """Split an untrusted relative name into safe parts, or raise."""
    if not isinstance(name, str) or not name.strip():
        raise UnsafePathError("The name is empty.")
    if "\x00" in name:
        raise UnsafePathError("The name contains a null character.")
    flat = name.replace("\\", "/")
    win = PureWindowsPath(flat)
    if (
        win.drive
        or win.root
        or win.is_absolute()
        or PurePosixPath(flat).is_absolute()
        or flat.startswith("//")
    ):
        raise UnsafePathError(f"{name!r} is an absolute, drive or network path.")
    parts: list[str] = []
    for part in flat.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            raise UnsafePathError(f"{name!r} climbs out of its folder.")
        if ":" in part:
            raise UnsafePathError(f"{name!r} names a drive or an NTFS data stream.")
        if any(ord(c) < 32 for c in part) or part != part.rstrip(" ."):
            raise UnsafePathError(f"{name!r} has an illegal file name part.")
        if is_device_name(part):
            raise UnsafePathError(f"{name!r} names a Windows device.")
        parts.append(part)
    if not parts:
        raise UnsafePathError(f"{name!r} names no file.")
    return parts


def is_unsafe_relative(name: str) -> bool:
    """True when *name* is not a plain relative path (see :func:`safe_join`)."""
    try:
        _check_parts(name)
    except UnsafePathError:
        return True
    return False


def safe_join(base: Path | str, *names: str) -> Path:
    """Join untrusted relative *names* under *base*; raise if the result escapes.

    Refuses ``..``, absolute, drive, UNC, stream and device-name parts, and any
    result that resolves (through a symlink or junction) outside *base*.
    """
    root = Path(base)
    target = root
    for name in names:
        for part in _check_parts(name):
            target = target / part
    try:
        resolved_root = root.resolve()
        resolved = target.resolve()
    except (OSError, ValueError) as exc:
        raise UnsafePathError(f"{target} cannot be resolved.") from exc
    if resolved != resolved_root and not resolved.is_relative_to(resolved_root):
        raise UnsafePathError(f"{target} resolves outside {root}.")
    return target


def resolve_within(root: Path | str, name: str) -> Path | None:
    """Like :func:`safe_join` for one name, but ``None`` instead of raising."""
    try:
        return safe_join(root, name)
    except UnsafePathError:
        return None


def unique_name(name: str, taken: Iterable[str]) -> str:
    """*name*, or ``stem (2).ext``, ``stem (3).ext`` ... when already in *taken*.

    Comparison is case-insensitive, as Windows file names are.
    """
    used = {t.casefold() for t in taken}
    if name.casefold() not in used:
        return name
    path = PurePosixPath(name)
    stem, suffix = path.stem, path.suffix
    index = 2
    while f"{stem} ({index}){suffix}".casefold() in used:
        index += 1
    return f"{stem} ({index}){suffix}"


def unique_path(folder: Path, name: str) -> Path:
    """A path in *folder* for *name* that does not exist yet (never overwrites)."""
    existing = [p.name for p in folder.iterdir()] if folder.is_dir() else []
    return folder / unique_name(name, existing)


class _Budget:
    def __init__(self, max_files: int, max_total: int) -> None:
        self.max_files = max_files
        self.max_total = max_total
        self.files = 0
        self.total = 0

    def add(self, size: int, label: str) -> None:
        self.files += 1
        self.total += size
        if self.files > self.max_files:
            raise UnsafeArchiveError(f"Refused archive: more than {self.max_files} files.")
        if self.total > self.max_total:
            raise UnsafeArchiveError(
                f"Refused archive: more than {self.max_total} bytes uncompressed "
                f"(possible decompression bomb at {label!r})."
            )


def _target_for(dest: Path, member: str) -> Path:
    try:
        return safe_join(dest, member)
    except UnsafePathError as exc:
        raise UnsafeArchiveError(f"Refused archive member {member!r}: {exc}") from exc


def _copy_capped(src: object, out: object, limit: int, label: str) -> int:
    """Copy at most *limit* bytes; raise if the stream holds more (lying header)."""
    written = 0
    read = src.read  # type: ignore[attr-defined]
    write = out.write  # type: ignore[attr-defined]
    while True:
        chunk = read(1024 * 256)
        if not chunk:
            return written
        written += len(chunk)
        if written > limit:
            raise UnsafeArchiveError(f"Refused archive member {label!r}: larger than declared.")
        write(chunk)


def safe_extract_zip(
    archive: zipfile.ZipFile,
    dest: Path | str,
    *,
    members: Iterable[str] | None = None,
    rename: Callable[[str], str | None] | None = None,
    max_files: int = MAX_ARCHIVE_FILES,
    max_total: int = MAX_ARCHIVE_TOTAL,
    max_ratio: int = MAX_ARCHIVE_RATIO,
) -> list[Path]:
    """Extract *archive* under *dest*, refusing every unsafe member. Returns paths.

    Checks everything before writing anything: member count, total declared
    size, per-member compression ratio, symlink members and every member name.
    The bytes actually written are also capped at the declared size, so a header
    that lies cannot defeat the total. *rename* maps a member name to the name
    to extract it under (strip a ``piper/`` prefix, flatten to a base name) or
    ``None`` to skip the member; the result is checked like any other name.
    """
    root = Path(dest)
    wanted = set(members) if members is not None else None
    infos = [i for i in archive.infolist() if wanted is None or i.filename in wanted]
    budget = _Budget(max_files, max_total)
    plan: list[tuple[zipfile.ZipInfo, Path]] = []
    seen: set[str] = set()
    for info in infos:
        mode = info.external_attr >> 16
        if stat.S_ISLNK(mode):
            raise UnsafeArchiveError(f"Refused archive member {info.filename!r}: a symbolic link.")
        if info.flag_bits & 0x1:
            raise UnsafeArchiveError(f"Refused archive member {info.filename!r}: encrypted.")
        if info.compress_size >= _RATIO_MIN_COMPRESSED and (
            info.file_size / info.compress_size > max_ratio
        ):
            raise UnsafeArchiveError(
                f"Refused archive member {info.filename!r}: unsafe compression ratio."
            )
        out_name = rename(info.filename) if rename is not None else info.filename
        if out_name is None:
            continue
        target = _target_for(root, out_name)
        if not info.is_dir():
            key = str(target).casefold()
            if key in seen:
                raise UnsafeArchiveError(
                    f"Refused archive: {info.filename!r} collides with another member."
                )
            seen.add(key)
            budget.add(info.file_size, info.filename)
        plan.append((info, target))
    root.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for info, target in plan:
        if info.is_dir():
            _make_dir(root, target)
            continue
        _make_dir(root, target.parent)
        if target.exists() and is_reparse_point(target):
            raise UnsafeArchiveError(f"Refused archive member {info.filename!r}: link target.")
        try:
            with archive.open(info) as src, open(target, "wb") as out:
                _copy_capped(src, out, info.file_size, info.filename)
        except (zipfile.BadZipFile, zlib.error, NotImplementedError, RuntimeError) as exc:
            target.unlink(missing_ok=True)
            raise UnsafeArchiveError(
                f"Refused archive member {info.filename!r}: damaged or unsupported ({exc})."
            ) from exc
        written.append(target)
    return written


def _make_dir(root: Path, directory: Path) -> None:
    """Create *directory*, refusing to walk through a link inside *root*."""
    rel = directory.relative_to(root) if directory != root else Path()
    current = root
    for part in rel.parts:
        current = current / part
        if current.exists():
            if is_reparse_point(current):
                raise UnsafeArchiveError(f"Refused archive: {current} is a link.")
        else:
            current.mkdir()


def safe_extract_tar(
    archive: tarfile.TarFile,
    dest: Path | str,
    *,
    max_files: int = MAX_ARCHIVE_FILES,
    max_total: int = MAX_ARCHIVE_TOTAL,
) -> list[Path]:
    """Extract regular files and folders of *archive* under *dest*.

    Symlinks, hard links, devices and FIFOs are refused outright. A tar has no
    compressed size per member, so the total (declared and actually written) is
    the bomb guard.
    """
    root = Path(dest)
    members = archive.getmembers()
    budget = _Budget(max_files, max_total)
    plan: list[tuple[tarfile.TarInfo, Path]] = []
    seen: set[str] = set()
    for member in members:
        if not (member.isfile() or member.isdir()):
            raise UnsafeArchiveError(
                f"Refused archive member {member.name!r}: not a plain file or folder."
            )
        target = _target_for(root, member.name)
        if member.isfile():
            key = str(target).casefold()
            if key in seen:
                raise UnsafeArchiveError(
                    f"Refused archive: {member.name!r} collides with another member."
                )
            seen.add(key)
            budget.add(member.size, member.name)
        plan.append((member, target))
    root.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for member, target in plan:
        if member.isdir():
            _make_dir(root, target)
            continue
        _make_dir(root, target.parent)
        if target.exists() and is_reparse_point(target):
            raise UnsafeArchiveError(f"Refused archive member {member.name!r}: link target.")
        src = archive.extractfile(member)
        if src is None:
            continue
        with src, open(target, "wb") as out:
            _copy_capped(src, out, member.size, member.name)
        written.append(target)
    return written


def remove_tree_quietly(path: Path) -> None:
    """Delete a half-extracted folder (best effort)."""
    shutil.rmtree(path, ignore_errors=True)
