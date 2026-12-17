"""Explicitly saved scan documents. Read and write images one page at a time."""

import json
import re
import shutil
import struct
from pathlib import Path
from uuid import uuid4
from zipfile import ZIP_STORED, ZipFile

from quill.core.atomic_io import atomic_output
from quill.io.scanning.attempts import attempts_from_json
from quill.io.scanning.document import ScanPage

MAX_PAGES = 500
MAX_IMAGE = 128 * 1024 * 1024
MAX_MANIFEST = 16 * 1024 * 1024
MAX_SESSION = 4 * 1024**3


#: The longest summary or description a session may hold for one page.
MAX_NOTE_TEXT = 20_000


def write_session(path: Path, pages: list[ScanPage], current: int) -> None:
    if not 0 <= current < len(pages) <= MAX_PAGES:
        raise ValueError("Invalid page count or selection")
    rows = [
        {
            "id": p.page_id,
            "pair": p.pair_id,
            "side": p.side,
            "comparison": [attempt.to_json() for attempt in p.comparison],
            "replacement": p.replacement is not None,
            "original": p.original,
            "corrected": p.corrected,
            "selection": p.selection,
            "edited": p.edited,
            "turns": p.turns,
            "history": p.history,
            "candidate": p.candidate,
            "attempted": p.attempted,
            "problem": p.problem,
            "accessibility": [p.alt_short, p.alt_extended, p.alt_version],
            "alternatives": [p.alt_concise, p.alt_medium],
            "alt_purpose": p.alt_purpose,
            "import_evidence": p.import_evidence,
            "reading": [p.reading.to_json()] if p.reading is not None else [],
            "summary": p.summary,
            "description": p.description,
            "notes": list(p.notes),
            "source_file": p.source_file,
            "connect_job": p.connect_job,
        }
        for p in pages
    ]
    metadata = json.dumps(
        {"version": 1, "current": current, "pages": rows}, ensure_ascii=False
    ).encode()
    if len(metadata) > MAX_MANIFEST:
        raise ValueError("Text limit exceeded")
    with atomic_output(path, require_nonempty=True) as temp, ZipFile(temp, "w") as archive:
        archive.writestr("document.json", metadata)
        total = len(metadata)
        for index, page in enumerate(pages):
            for member, image in (
                (f"pages/{index}.png", page.image),
                (f"working/{index}.png", page.replacement),
            ):
                if image is None:
                    continue
                size = image.stat().st_size
                total += size
                if not 0 < size <= MAX_IMAGE or total > MAX_SESSION:
                    raise ValueError("Image size limit exceeded")
                archive.write(image, member)


def read_png(archive: ZipFile, name: str, target: Path) -> None:
    member = archive.getinfo(name)
    if not 0 < member.file_size <= MAX_IMAGE:
        raise ValueError("Invalid image size")
    with archive.open(member) as source, target.open("xb") as output:
        header = source.read(24)
        if header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
            raise ValueError("Invalid PNG")
        width = int.from_bytes(header[16:20], "big")
        height = int.from_bytes(header[20:24], "big")
        if not 0 < width * height <= 40_000_000:
            raise ValueError("Image size limit exceeded")
        output.write(header)
        shutil.copyfileobj(source, output)


def read_session(path: Path, destination: Path) -> tuple[list[ScanPage], int]:
    """Read into a new private directory owned and cleaned up by the caller."""
    if path.stat().st_size > MAX_SESSION + MAX_MANIFEST:
        raise ValueError("Session size limit exceeded")
    # The format writes a classic ZIP directory with no comment. Bound its size
    # before ZipFile allocates one Python object for every member.
    with path.open("rb") as stream:
        stream.seek(-22, 2)
        signature, disk, start_disk, count, total, size, offset, comment = struct.unpack(
            "<4s4H2IH", stream.read(22)
        )
        if (
            signature != b"PK\x05\x06"
            or disk
            or start_disk
            or count != total
            or not 1 < total <= 2 * MAX_PAGES + 1
            or size > 256 * 1024
            or comment
            or offset + size + 22 != stream.tell()
        ):
            raise ValueError("Invalid session directory")
    with ZipFile(path) as archive:
        members = archive.infolist()
        if len(members) > 2 * MAX_PAGES + 1 or any(m.compress_type != ZIP_STORED for m in members):
            raise ValueError("Unsupported archive")
        if archive.getinfo("document.json").file_size > MAX_MANIFEST:
            raise ValueError("Text limit exceeded")
        data = json.loads(archive.read("document.json"))
        if not isinstance(data, dict) or data.get("version") != 1:
            raise ValueError("Unsupported document version")
        rows = data.get("pages")
        current = data.get("current")
        if not isinstance(rows, list) or type(current) is not int or not 0 <= current < len(rows):
            raise ValueError("Invalid page index")
        if len(rows) > MAX_PAGES or any(
            not isinstance(r, dict) or type(r.get("replacement", False)) is not bool for r in rows
        ):
            raise ValueError("Invalid pages")
        if len(members) != len(rows) + 1 + sum(bool(r.get("replacement")) for r in rows):
            raise ValueError("Invalid archive member count")
        ids: set[str] = set()
        pages: list[ScanPage] = []
        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                raise ValueError("Invalid page")
            original, corrected = row.get("original"), row.get("corrected")
            selection = row.get("selection")
            if not isinstance(original, str) or not isinstance(corrected, str):
                raise ValueError("Invalid page text")
            if (
                not isinstance(selection, list)
                or len(selection) != 2
                or not all(type(i) is int and i >= 0 for i in selection)
            ):
                raise ValueError("Invalid selection")
            target = destination / f"page-{index + 1}.png"
            read_png(archive, f"pages/{index}.png", target)
            replacement = None
            if row.get("replacement", False):
                replacement = destination / f"working-{index + 1}.png"
                read_png(archive, f"working/{index}.png", replacement)
            page_id = row.get("id", uuid4().hex)
            if (
                not isinstance(page_id, str)
                or not re.fullmatch(r"[0-9a-f]{32}", page_id)
                or page_id in ids
            ):
                raise ValueError("Invalid or duplicate page ID")
            pair, side = row.get("pair", ""), row.get("side", "")
            if (pair, side) != ("", "") and (
                not isinstance(pair, str)
                or not re.fullmatch(r"[0-9a-f]{32}", pair)
                or side not in ("Front", "Back")
                or any(p.pair_id == pair and p.side == side for p in pages)
            ):
                raise ValueError("Invalid sensitive side metadata")
            ids.add(page_id)
            comparison = attempts_from_json(row.get("comparison", []))
            turns, history = row.get("turns", 0), row.get("history", [])
            candidate = row.get("candidate")
            attempted, problem = row.get("attempted", bool(original)), row.get("problem", "")
            if (
                type(turns) is not int
                or turns not in range(4)
                or not isinstance(history, list)
                or len(history) > 64
                or any(type(i) is not int or i not in range(4) for i in history)
                or (candidate is not None and not isinstance(candidate, str))
                or type(attempted) is not bool
                or not isinstance(problem, str)
                or not isinstance(row.get("import_evidence", ""), str)
            ):
                raise ValueError("Invalid working page metadata")
            reading = attempts_from_json(row.get("reading", []))
            summary, description = row.get("summary", ""), row.get("description", "")
            notes = row.get("notes", [])
            source_file = row.get("source_file", "")
            connect_job = row.get("connect_job", "")  # absent before 2026-12-09
            if (
                not isinstance(source_file, str)
                or len(source_file) > 1024
                or not isinstance(connect_job, str)
                or len(connect_job) > 200
                or len(reading) > 1
                or not isinstance(summary, str)
                or not isinstance(description, str)
                or len(summary) > MAX_NOTE_TEXT
                or len(description) > MAX_NOTE_TEXT
                or not isinstance(notes, list)
                or len(notes) > 16
                or not all(isinstance(n, str) and len(n) <= 200 for n in notes)
            ):
                raise ValueError("Invalid page reading metadata")
            accessibility = row.get("accessibility", ["", "", ""])
            alternatives = row.get("alternatives", ["", ""])
            if any(
                not isinstance(values, list)
                or len(values) != size
                or not all(isinstance(value, str) for value in values)
                for values, size in ((accessibility, 3), (alternatives, 2))
            ):
                raise ValueError("Invalid accessibility text")
            # Absent in sessions saved before 2026-12-09: Informative, as it was.
            purpose = row.get("alt_purpose", "")
            if not isinstance(purpose, str) or len(purpose) > 40:
                raise ValueError("Invalid accessibility text")
            pages.append(
                ScanPage(
                    target,
                    original,
                    corrected,
                    tuple(selection),
                    bool(row.get("edited")),
                    turns,
                    tuple(history),
                    candidate,
                    attempted,
                    problem,
                    alt_short=accessibility[0],
                    alt_extended=accessibility[1],
                    alt_version=accessibility[2],
                    alt_concise=alternatives[0],
                    alt_medium=alternatives[1],
                    alt_purpose=purpose,
                    import_evidence=row.get("import_evidence", ""),
                    page_id=page_id,
                    replacement=replacement,
                    pair_id=pair,
                    side=side,
                    comparison=comparison,
                    reading=reading[0] if reading else None,
                    summary=summary,
                    description=description,
                    notes=tuple(notes),
                    source_file=source_file,
                    connect_job=connect_job,
                )
            )
        return pages, current
