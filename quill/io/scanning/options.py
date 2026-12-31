"""QUILL Scan's on/off options, kept in one small JSON file beside its settings.

Each is a plain switch a person turns on or off from a menu (qs.md, Parts 3 to
6). An unreadable file, or a value of the wrong type, falls back to the default
for that switch alone, so one bad field never costs the others.
"""

import json
import logging
import shutil
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path
from typing import Self

from quill.core.atomic_io import atomic_output

_log = logging.getLogger(__name__)


@dataclass(frozen=True)
class ScanOptions:
    #: Read each page after scanning it (the Scan menu's toggle). Off keeps the
    #: picture only; Shift+F5 scans once the other way.
    read_after_scan: bool = True
    #: When a page reads poorly, try another ready model and keep the better result.
    second_model: bool = True
    #: Speak each page's text as soon as it is read, while the next one scans.
    read_while_scanning: bool = False
    #: Turn a sideways or upside-down working copy before reading it.
    auto_turn: bool = True
    #: Check placement after each scan and say when the paper looks cut off or tilted.
    placement_warnings: bool = True
    #: Skip pages that look blank (they can be brought back); off reads every page.
    skip_blank: bool = True
    #: Say a short summary (who from, date, amount due) before the text.
    summary_first: bool = True
    #: Short sounds for scanning started, page read and lines to check. The
    #: sentences are always spoken too: they carry counts, which no tone can.
    sound_cues: bool = True
    #: Read pages that have never been read while Scan is otherwise idle.
    #: Reading only: describing sends a picture, which is always asked first.
    background_read: bool = False
    #: Pausing on a page in the page list says what its row does not: the
    #: summary and description made when it was read or described.
    pause_speak: bool = False
    #: F5 scans the next book page and says when it is safe to turn it.
    book_mode: bool = False
    #: Removing a page (Delete in the page list) asks first. Off removes it at
    #: once; Undo last arrangement still brings it back.
    ask_before_removing: bool = True
    #: When Scan does not ask, also send a removed page's picture file (a
    #: selfie, a phone photo) to the Recycle Bin. Off keeps the file.
    remove_picture_files: bool = False
    #: Adding a folder (pasted or dropped) whose folders inside hold pictures
    #: asks whether to add those too, with Do not ask again (2026-12-09).
    ask_about_subfolders: bool = True
    #: When Scan does not ask, also add the pictures in a folder's subfolders.
    include_subfolders: bool = False
    #: Ask before sending anything to an AI (scan_send_ask). Off sends as soon
    #: as a command is chosen; sensitive card sides are still refused.
    ask_before_ai: bool = True
    #: Show features still in beta (Perspective Connect jobs), which may change.
    #: Off by default; Scan > Scanning options > Show beta features.
    beta_features: bool = False
    #: Separate explicit opt-in for local business-card recognition.
    experimental_business_cards: bool = False
    #: Check spelling while typing in the page text: a short tone (or the words,
    #: with no sound pack) for a misspelled word just finished. Off by default,
    #: because a page of OCR text arrives all at once (wv.md Q4).
    spell_as_you_type: bool = False
    #: The spelling language chosen in Edit > Spelling; "" follows each page's
    #: reading language.
    spelling_language: str = ""
    #: Where F5 gets the next page (scan_source): flatbed, camera, phone or files.
    source: str = "flatbed"
    #: The PDF kind File > Export as PDF opens on: the last one chosen,
    #: "searchable" or "images" (scan_pdf_export).
    pdf_kind: str = "searchable"
    #: Also ask the TWAIN drivers installed on this computer for scanners, in a
    #: child process, beside Windows scanning (WIA). Off never starts a TWAIN
    #: driver or the TWAIN helper. Scan > Scanners > Also list TWAIN drivers.
    use_twain: bool = True
    #: Saved .qscan documents shown in File > Search session library. Empty means
    #: the person has not selected a persistent library location.
    library_folder: str = ""
    #: Local storage kept free before a scanner or feeder starts.
    reserve_mb: int = 200
    #: OCR runtime threads; 0 lets the runtime choose.
    ocr_threads: int = 0
    #: Braille export table and page geometry.
    brf_table: str = "en-ueb-g2.ctb"
    brf_cells: int = 40
    brf_lines: int = 25

    @classmethod
    def load(cls, path: Path) -> Self:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except OSError:
            return cls()
        except ValueError:
            try:
                damaged = path.with_name(path.name + ".damaged")
                counter = 2
                while damaged.exists():
                    damaged = path.with_name(f"{path.name}.damaged-{counter}")
                    counter += 1
                shutil.copy2(path, damaged)
                _log.warning("Preserved damaged Scan settings at %s", damaged)
            except OSError:
                _log.exception("Could not preserve damaged Scan settings at %s", path)
            return cls()
        if not isinstance(raw, dict):
            return cls()
        kept = {
            field.name: raw[field.name]
            for field in fields(cls)
            if type(raw.get(field.name)) is type(field.default)  # bool stays bool, str str
        }
        loaded = cls(**kept)
        return replace(
            loaded,
            reserve_mb=max(1, min(100_000, loaded.reserve_mb)),
            ocr_threads=max(0, min(64, loaded.ocr_threads)),
            brf_cells=max(10, min(100, loaded.brf_cells)),
            brf_lines=max(5, min(100, loaded.brf_lines)),
            brf_table=loaded.brf_table[:200] or "en-ueb-g2.ctb",
            library_folder=loaded.library_folder[:4096],
            spelling_language=loaded.spelling_language[:40],
            source=(
                loaded.source
                if loaded.source in {"flatbed", "camera", "phone", "files"}
                else "flatbed"
            ),
            pdf_kind=loaded.pdf_kind
            if loaded.pdf_kind in {"searchable", "images"}
            else "searchable",
        )

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with atomic_output(path) as dest:
            dest.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
