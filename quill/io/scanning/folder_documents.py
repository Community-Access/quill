"""Import a folder into separate, source-preserving Scan sessions."""

from __future__ import annotations

import logging
import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from uuid import uuid4

from quill.core.safe_paths import is_reparse_point, safe_filename
from quill.io.scanning.folders import MOST_FILES, natural_key
from quill.io.scanning.inbox import accepted
from quill.io.scanning.watch_delivery import deliver_separate_document, provenance_notes
from quill.io.scanning.watched_folders import SEPARATE_DOCUMENT, StagedScan

_log = logging.getLogger(__name__)


@dataclass(frozen=True)
class FolderDocumentResult:
    source: Path
    status: str
    detail: str


def _folder_entries(folder: Path, subfolders: bool) -> list[Path]:
    if not folder.is_dir():
        raise ValueError(f"Folder is unavailable: {folder}")
    paths: list[Path] = []

    def failed(error: OSError) -> None:
        raise error

    for root, dirs, files in os.walk(folder, followlinks=False, onerror=failed):
        dirs[:] = (
            [
                name
                for name in dirs
                if not name.startswith(".") and not is_reparse_point(Path(root) / name)
            ]
            if subfolders
            else []
        )
        for name in files:
            paths.append(Path(root) / name)
            if len(paths) > MOST_FILES:
                raise ValueError(f"Folder exceeds the {MOST_FILES}-file limit; nothing was saved.")
    return sorted(paths, key=lambda path: natural_key(path.relative_to(folder)))


def import_folder_documents(
    folder: Path,
    output: Path,
    work_parent: Path,
    *,
    subfolders: bool,
    cancel: Event,
    progress: Callable[[int, int, Path], None],
) -> tuple[list[FolderDocumentResult], bool]:
    """Create one new session per input; never overwrite or modify a source.

    The returned boolean says whether a stop was requested before all files
    were handled. Stop takes effect between files, not during a file.
    """
    folder, output, work_parent = Path(folder), Path(output), Path(work_parent)
    if not output.is_dir() or not work_parent.is_dir():
        raise ValueError("The output and temporary folders must exist.")
    entries = _folder_entries(folder, subfolders)
    results: list[FolderDocumentResult] = []
    for index, source in enumerate(entries, 1):
        if cancel.is_set():
            return results, True
        progress(index, len(entries), source)
        if source.name.startswith(".") or is_reparse_point(source):
            results.append(FolderDocumentResult(source, "skipped", "Hidden or linked file."))
        elif not accepted(source):
            results.append(FolderDocumentResult(source, "skipped", "Unsupported file type."))
        else:
            item_id = uuid4().hex
            item = StagedScan(item_id, source, "", SEPARATE_DOCUMENT, "ready", source, 1, "")
            filename = safe_filename(source.stem, fallback="document", max_chars=110) + ".qscan"
            try:
                target = deliver_separate_document(
                    item,
                    output,
                    output_name=filename,
                    work_parent=work_parent,
                    source_notes=provenance_notes(item)[1:],
                )
            except Exception as error:
                _log.exception("Could not import folder item %s", source)
                results.append(
                    FolderDocumentResult(source, "failed", f"{type(error).__name__}: {error}")
                )
            else:
                results.append(FolderDocumentResult(source, "saved", str(target)))
    return results, False
