"""Plan against prepared local files. Publish only flushed, verified, complete files."""

from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from quill.core.devices.vr_stream import (
    AUDIO,
    TEXT,
    CardInfo,
    Model,
    SendItem,
    Shelf,
    StreamError,
    fits_path_limit,
    plan_destination,
)
from quill.core.storage import read_json_strict, write_json_atomic
from quill.core.volume_info import format_capacity


@dataclass(frozen=True)
class Job:
    source: Path
    relative: Path
    size: int


def check_space(sizes: Sequence[int], free: int, filesystem: str) -> None:
    if any(size <= 0 for size in sizes) or not sizes:
        raise StreamError("Select files that are not empty.")
    if filesystem.upper() not in {"FAT32", "FAT", "EXFAT"}:
        raise StreamError("Use a Stream V3 card with a recognised file system.")
    if filesystem.upper() != "EXFAT" and max(sizes) >= 2**32:
        raise StreamError("A file reaches the 4 GB FAT32 limit.")
    if sum(sizes) * 102 > free * 100:
        raise StreamError("There is not enough space on the card including the 2 percent reserve.")


def plan(items: Sequence[SendItem], card: CardInfo) -> list[Job]:
    days = Counter(item.published.date() for item in items if item.published)
    jobs = []
    for item in items:
        same_day = item.published is not None and days[item.published.date()] > 1
        relative = plan_destination(item, Model.STREAM3, same_day=same_day)
        if not fits_path_limit(relative) or not item.source.is_file():
            raise StreamError("Check the source file and the length of its destination.")
        jobs.append(Job(item.source, relative, item.source.stat().st_size))
    check_space([j.size for j in jobs], card.free, card.filesystem)
    return jobs


def _folder(root: Path, relative: Path) -> Path:
    current = root
    for part in relative.parts:
        if part in ("..", ".") or Path(part).anchor:
            raise StreamError("Invalid card folder.")
        current = current / part
        current.mkdir(exist_ok=True)
        if current.is_symlink() or current.is_junction() or not current.is_dir():
            raise StreamError("A card folder is a link. Choose another card.")
    return current


def _digest(path: Path, check: Callable[[], None]) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while block := source.read(1024 * 1024):
            check()
            digest.update(block)
    return digest.hexdigest()


def _candidate(target: Path, number: int) -> Path:
    suffix = ("" if number == 1 else f" ({number})") + target.suffix
    return target.with_name(target.stem[: 80 - len(suffix)].rstrip() + suffix)


def _publish(staged: Path, target: Path, check: Callable[[], None]) -> Path:
    # Do not use replace: a second writer can win after any existence check.
    taken = {entry.name.casefold() for entry in target.parent.iterdir()}
    for number in range(1, 10001):
        candidate = _candidate(target, number)
        if candidate.name.casefold() in taken:
            continue
        check()
        try:
            if os.name == "nt":
                staged.rename(candidate)
            else:
                os.link(staged, candidate)
            return candidate
        except FileExistsError:
            continue
    raise StreamError("Too many files with the same name.")


def _copy(job: Job, stage: Path, check: Callable[[], None], advance: Callable[[int], None]) -> str:
    digest = hashlib.sha256()
    with job.source.open("rb") as source, stage.open("xb") as output:
        before = os.fstat(source.fileno())
        while chunk := source.read(1024 * 1024):
            check()
            output.write(chunk)
            digest.update(chunk)
            advance(len(chunk))
        output.flush()
        os.fsync(output.fileno())
        if output.tell() != job.size or before.st_mtime_ns != os.fstat(source.fileno()).st_mtime_ns:
            raise StreamError("The source changed during transfer. Try again.")
    if _digest(stage, check) != digest.hexdigest():
        raise StreamError("The card copy did not match the source.")
    return digest.hexdigest()


def transfer(
    card: CardInfo,
    jobs: Sequence[Job],
    *,
    check: Callable[[], None],
    progress: Callable[[int], None],
    eject: Callable[[], str] | None = None,
    converted: int = 0,
) -> str:
    """check raises on cancellation or a changed volume, including drive-letter reuse."""
    sent = skipped = total = 0
    root = card.root
    try:
        check()
        check_space([j.size for j in jobs], shutil.disk_usage(root).free, card.filesystem)
        for job in jobs:
            parts = job.relative.parts
            allowed = (
                (
                    len(parts) == 4
                    and parts[0] == Shelf.PODCASTS
                    and parts[1] in ("podcasts", "Radio Recordings")
                    and job.relative.suffix in AUDIO
                )
                or (parts[:-1] == (Shelf.PODCASTS, "Recordings") and job.relative.suffix in AUDIO)
                or (
                    parts[:-1] in ((Shelf.TEXT,), (Shelf.TEXT, "Scans"))
                    and job.relative.suffix in TEXT
                )
            )
            if (
                not allowed
                or not fits_path_limit(job.relative)
                or any(":" in part or "\\" in part or part.rstrip(". ") != part for part in parts)
            ):
                raise StreamError("Unsafe destination. No files sent.")
        staging = _folder(root, Path("QUILL Transfer"))
        manifest = _folder(root, Path("QUILL")) / "stream-manifest.json"
        if (
            manifest.is_symlink()
            or manifest.is_junction()
            or (manifest.exists() and manifest.stat().st_size > 8 * 1024 * 1024)
        ):
            raise StreamError("Cannot safely read the card transfer record.")
        record = read_json_strict(manifest, {"version": 1, "files": {}})
        if (
            not isinstance(record, dict)
            or record.get("version") != 1
            or not isinstance(record.get("files"), dict)
        ):
            raise StreamError("Unknown card transfer record. It was left unchanged.")
        files = record["files"]
        expected = sum(j.size for j in jobs)
        copied = 0

        def advance(amount: int) -> None:
            nonlocal copied
            copied += amount
            progress(min(100, copied * 100 // expected))

        for job in jobs:
            check()
            with tempfile.TemporaryDirectory(
                dir=staging, prefix="send-", ignore_cleanup_errors=True
            ) as temp:
                stage = Path(temp) / "audio.part"
                digest = _copy(job, stage, check, advance)
                check()
                folder = _folder(root, job.relative.parent)
                target = folder / job.relative.name
                # Reconstruct collision names locally. Do not open a path supplied by the card.
                sibling_count = sum(1 for _ in folder.iterdir())
                if any(
                    files.get(path.relative_to(root).as_posix()) == digest
                    and not path.is_symlink()
                    and path.is_file()
                    and _digest(path, check) == digest
                    for path in (
                        _candidate(target, n) for n in range(1, min(10001, sibling_count + 2))
                    )
                ):
                    skipped += 1
                    continue
                final = _publish(stage, target, check)
                sent += 1
                total += job.size
                check()
                files[final.relative_to(root).as_posix()] = digest
                write_json_atomic(manifest, record, base=root)
        check()
        free = shutil.disk_usage(root).free
    except Exception as exc:
        return (
            f"Sent {sent} of {len(jobs)}. Already present: {skipped}. "
            f"Transfer stopped. {exc} Check the card before retrying."
        )
    result = (
        f"Sent {sent} files, {format_capacity(total)}. Already present: {skipped}. "
        f"Converted to MP3: {converted}. {free / 2**30:.2f} GB free."
    )
    if eject:
        try:
            check()
            return result + " " + eject()
        except Exception:
            return result + " Eject failed. Use Safely Remove Hardware in Windows."
    return result + " Use Safely Remove Hardware in Windows before removing the card."
