"""Deliver one staged watch item as a new, independent Scan document.

Run on a worker thread. This function does not acknowledge the watch item:
the caller must acknowledge only after it returns successfully. A private
receipt allows a previously published, unchanged document to be recognized
after a crash. Unverified existing destinations are never overwritten.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import uuid
from hashlib import sha256
from pathlib import Path

from quill.core.safe_paths import is_reparse_point, safe_filename
from quill.io.scanning.alt_text import offer_file_alt_text
from quill.io.scanning.document import ScanPage
from quill.io.scanning.inbox import accepted, expand, import_image
from quill.io.scanning.session import MAX_PAGES, MAX_SESSION, write_session
from quill.io.scanning.watched_folders import SEPARATE_DOCUMENT, StagedScan

_log = logging.getLogger(__name__)


def _cleanup(path: Path) -> None:
    try:
        shutil.rmtree(path)
    except OSError:
        _log.warning("Could not remove watch delivery temporary folder %s", path, exc_info=True)


def provenance_notes(item: StagedScan) -> tuple[str, ...]:
    # source_file triggers Scan's optional automatic recycle-on-page-removal;
    # a note preserves provenance without ever making the original deletable.
    source = str(item.source_path)
    chunks = [source[i : i + 160] for i in range(0, len(source), 160)] or [""]
    return (
        f"Watch item: {item.item_id}",
        *(f"Source file ({i}/{len(chunks)}): {part}" for i, part in enumerate(chunks, 1)),
    )


def _signature(path: Path) -> tuple[int, int, int, int, int]:
    stat = path.stat()
    return stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_dev, stat.st_ino


def _digest(path: Path) -> str:
    if is_reparse_point(path):
        raise OSError("A delivery file is linked; review it before continuing")
    digest = sha256()
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
        after = os.fstat(stream.fileno())
    current = path.stat()
    if (
        (before.st_size, before.st_mtime_ns, before.st_ctime_ns, before.st_dev, before.st_ino)
        != (after.st_size, after.st_mtime_ns, after.st_ctime_ns, after.st_dev, after.st_ino)
        or (after.st_size, after.st_mtime_ns, after.st_dev, after.st_ino)
        != (current.st_size, current.st_mtime_ns, current.st_dev, current.st_ino)
        or is_reparse_point(path)
    ):
        raise OSError("A delivery file changed while checking it")
    return digest.hexdigest()


def _receipt_data(receipt: Path) -> dict[str, str]:
    if is_reparse_point(receipt):
        raise OSError("Delivery receipt is linked; review it before continuing")
    with receipt.open("rb") as stream:
        data = stream.read(16385)
    if len(data) > 16384:
        raise ValueError("Invalid delivery receipt; review the saved document")
    try:
        value = json.loads(data)
    except (ValueError, UnicodeError) as error:
        raise ValueError("Invalid delivery receipt; review the saved document") from error
    if (
        not isinstance(value, dict)
        or set(value) != {"item", "target", "source_digest", "document_digest"}
        or any(not isinstance(part, str) for part in value.values())
        or any(
            not re.fullmatch(r"[0-9a-f]{64}", value[key])
            for key in ("source_digest", "document_digest")
        )
    ):
        raise ValueError("Invalid delivery receipt; review the saved document")
    return value


def _recover_delivery(item: StagedScan, source: Path, target: Path, receipt: Path) -> bool:
    if not receipt.exists():
        if target.exists() or target.is_symlink():
            raise FileExistsError(f"Existing document has no delivery receipt: {target}")
        return False
    record = _receipt_data(receipt)
    if (
        record["item"] != item.item_id
        or record["target"] != str(target.resolve())
        or record["source_digest"] != _digest(source)
    ):
        raise ValueError("Delivery receipt does not match this input or destination; review it")
    if not target.exists() and not target.is_symlink():
        # A previous attempt stopped after recording intent but before publication.
        receipt.unlink()
        return False
    if _digest(target) != record["document_digest"]:
        raise FileExistsError(f"Saved document changed; review it before retrying: {target}")
    return True


def deliver_separate_document(
    item: StagedScan,
    output_dir: Path,
    *,
    output_name: str | None = None,
    work_parent: Path | None = None,
    source_notes: tuple[str, ...] | None = None,
) -> Path:
    """Atomically publish a ready item's ``.qscan``, without overwriting.

    The output directory must already exist and support same-volume hard links.
    No OCR is performed. Text carried by PDFs/KES is marked as imported, just
    as in ScanInbox. The caller retains the ready item on all errors and must
    explicitly acknowledge it only after this function returns. For a watched
    item, an unchanged prior output can be confirmed using its private receipt.
    """
    if item.state != "ready" or item.mode != SEPARATE_DOCUMENT or item.staged_path is None:
        raise ValueError("A ready separate-document item is required")
    if not re.fullmatch(r"[0-9a-f]{32}", item.item_id):
        raise ValueError("Invalid watch item ID")
    source = Path(item.staged_path)
    if not accepted(source) or not source.is_file():
        raise ValueError("Staged input is missing or not a Scan file")
    signature = _signature(source)
    output = Path(output_dir)
    if not output.is_dir():
        raise ValueError("The output directory must already exist")
    if output_name is not None and (
        Path(output_name).name != output_name
        or Path(output_name).suffix.lower() != ".qscan"
        or output_name in (".", "..")
        or safe_filename(output_name) != output_name
    ):
        raise ValueError("Invalid output document name")
    target = output / (output_name or f"scan-{item.item_id}.qscan")
    receipt = source.parent / f".delivery-{item.item_id}.json" if output_name is None else None
    if receipt is not None and _recover_delivery(item, source, target, receipt):
        return target
    provenance = provenance_notes(item) if source_notes is None else source_notes
    if len(provenance) > 13:
        raise ValueError("Original source path is too long to preserve")

    # Separate workspaces keep intermediate images out of a watched output
    # folder, while the finished document remains on the destination volume.
    work = (work_parent if work_parent is not None else source.parent) / (
        f".scan-delivery-{uuid.uuid4().hex}"
    )
    publish = output / f".scan-delivery-{uuid.uuid4().hex}"
    work.mkdir()
    try:
        publish.mkdir()
        try:
            incoming = expand([source], work)
            if not 0 < len(incoming) <= MAX_PAGES:
                raise ValueError("Invalid Scan page count")
            pages: list[ScanPage] = []
            used = 0
            for index, entry in enumerate(incoming):
                page = ScanPage(work / f"import-{index}.png")
                page.import_evidence = import_image(entry.picture, page.image, MAX_SESSION - used)
                used += page.image.stat().st_size
                offer_file_alt_text(page, entry.picture)
                notes = page.notes
                if entry.taken_from:
                    page.recognize(entry.text)
                    notes = (
                        *notes,
                        f"Text taken from {entry.taken_from}, not read again.",
                    )
                page.notes = (*notes, *entry.notes, *provenance)
                if len(page.notes) > 16 or any(len(note) > 200 for note in page.notes):
                    raise ValueError("Page notes exceed Scan's limits")
                pages.append(page)

            completed = publish / "document.qscan"
            write_session(completed, pages, 0)
            with completed.open("r+b") as stream:
                os.fsync(stream.fileno())
            if _signature(source) != signature:
                raise OSError("Staged input changed while building the document")
            if receipt is not None:
                record = {
                    "item": item.item_id,
                    "target": str(target.resolve()),
                    "source_digest": _digest(source),
                    "document_digest": _digest(completed),
                }
                if _signature(source) != signature:
                    raise OSError("Staged input changed while recording the delivery")
                with receipt.open("xb") as stream:
                    stream.write(json.dumps(record, ensure_ascii=True).encode("utf-8"))
                    stream.flush()
                    os.fsync(stream.fileno())
            # Unlike write_session's replace-based publication, this fails at once
            # if another writer already published this item.
            _publish_new(completed, target)
            return target
        finally:
            _cleanup(publish)
    finally:
        _cleanup(work)


def _publish_new(completed: Path, target: Path) -> None:
    """Name the finished document; a name already taken is refused, never replaced.

    USB sticks (exFAT, FAT32) have no hard links; there Windows' own rename
    refuses a taken name just as firmly. Elsewhere rename would replace, so the
    error stands.
    """
    try:
        os.link(completed, target)
    except FileExistsError:
        raise
    except OSError:
        if os.name != "nt":
            raise
        os.rename(completed, target)


__all__ = ["deliver_separate_document", "provenance_notes"]
