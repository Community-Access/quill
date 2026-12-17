"""QUILL Scan's on/off options, kept in one small JSON file beside its settings.

Each is a plain switch a person turns on or off from a menu (qs.md, Parts 3 to
6). An unreadable file, or a value of the wrong type, falls back to the default
for that switch alone, so one bad field never costs the others.
"""

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Self

from quill.core.atomic_io import atomic_output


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
    #: Where F5 gets the next page (scan_source): flatbed, camera, phone or files.
    source: str = "flatbed"
    #: The PDF kind File > Export as PDF opens on: the last one chosen,
    #: "searchable" or "images" (scan_pdf_export).
    pdf_kind: str = "searchable"
    #: Also ask the TWAIN drivers installed on this computer for scanners, in a
    #: child process, beside Windows scanning (WIA). Off never starts a TWAIN
    #: driver or the TWAIN helper. Scan > Scanners > Also list TWAIN drivers.
    use_twain: bool = True

    @classmethod
    def load(cls, path: Path) -> Self:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        if not isinstance(raw, dict):
            return cls()
        kept = {
            field.name: raw[field.name]
            for field in fields(cls)
            if type(raw.get(field.name)) is type(field.default)  # bool stays bool, str str
        }
        return cls(**kept)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with atomic_output(path) as dest:
            dest.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
