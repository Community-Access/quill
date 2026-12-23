"""Portable named acquisition profiles for QUILL Scan."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from quill.core.atomic_io import atomic_output

MAX_PROFILES = 100
MAX_PROFILE_NAME = 80
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _().-]{0,79}$")
KINDS = (
    "scan-read",
    "background",
    "feeder",
    "timed",
    "book",
    "image-only",
    "batch",
    "mail",
    "archive",
)
SPLITS = ("auto", "middle", "off")
SIDES = ("both", "left", "right")
TASKS = ("general", "book", "newspaper", "financial", "receipt", "photograph")


@dataclass(frozen=True, slots=True)
class ScannerProfile:
    name: str
    device: str = ""
    source: str = ""
    kind: str = "scan-read"
    builtin: bool = False
    dpi: int = 300
    color: str = "gray"
    duplex: bool = False
    manual_duplex: bool = False
    timeout: int = 90
    countdown: int = 10
    countdown_sound: bool = True
    split: str = "middle"
    right_to_left: bool = False
    sides: str = "both"
    recognize: bool = True
    wait_to_recognize: bool = False
    read: bool = True
    move_cursor: bool = True
    task: str = "general"
    languages: tuple[str, ...] = ("eng",)
    engine: str = ""
    denoise: bool = False
    tables: bool = True
    remove_blank: bool = False
    skip_blank: bool = True
    read_ready: bool = True
    deferred_ocr: bool = False
    category: str = ""
    searchable_pdf: bool = False

    def as_json(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class TaskReading:
    """How a profile's recognition task finishes a page read as it is scanned.

    *summary* says the short summary first (True), never (False), or as Scanning
    options' "Say a short summary first" says (None). *columns* puts a page read
    as two columns back into reading order, left column first.
    """

    summary: bool | None
    columns: bool


#: What each recognition task changes. A receipt or a statement is laid out in
#: rows of item and amount: reading its "left column first" would part every
#: amount from its line, so those tasks keep the lines in order. A book page or a
#: newspaper is prose, where a summary of a letter or bill would be a guess.
TASK_READING = {
    "general": TaskReading(summary=None, columns=True),
    "book": TaskReading(summary=False, columns=True),
    "newspaper": TaskReading(summary=False, columns=True),
    "financial": TaskReading(summary=True, columns=False),
    "receipt": TaskReading(summary=True, columns=False),
    "photograph": TaskReading(summary=False, columns=False),
}


def task_reading(profile: ScannerProfile | None) -> TaskReading:
    """The reading *profile*'s task asks for; Scan's usual reading without one."""
    task = profile.task if profile is not None else "general"
    return TASK_READING.get(task, TASK_READING["general"])


def validate_profile(profile: ScannerProfile) -> None:
    if not NAME.fullmatch(profile.name):
        raise ValueError("Enter a profile name using letters, numbers, spaces or punctuation.")
    if profile.kind not in KINDS:
        raise ValueError("Choose a supported acquisition profile kind.")
    if profile.dpi not in (150, 200, 300, 400, 600):
        raise ValueError("Resolution must be 150, 200, 300, 400 or 600 DPI.")
    if profile.color not in ("gray", "color", "bw"):
        raise ValueError("Unsupported colour mode.")
    if not 2 <= profile.countdown <= 300:
        raise ValueError("Countdown must be from 2 to 300 seconds.")
    if not 5 <= profile.timeout <= 300:
        raise ValueError("Timeout must be from 5 to 300 seconds.")
    if profile.split not in SPLITS:
        raise ValueError("Book split must be automatic, middle or off.")
    if profile.sides not in SIDES:
        raise ValueError("Book sides must be both, left or right.")
    if profile.task not in TASKS:
        raise ValueError("Choose a supported scan task.")
    if not profile.recognize and (profile.read or profile.wait_to_recognize):
        raise ValueError("A profile that does not recognize pages cannot read or defer OCR.")
    if len(profile.languages) > 16 or any(
        not isinstance(language, str) or not re.fullmatch(r"[A-Za-z0-9_+.-]{1,80}", language)
        for language in profile.languages
    ):
        raise ValueError("Language choices must contain up to 16 valid codes.")


def profile_path(folder: Path, name: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "-", name.strip()).strip("-.")[:80]
    if not safe:
        raise ValueError("Profile name is empty.")
    return Path(folder) / f"profile-{safe}.json"


def save_profile(folder: Path, profile: ScannerProfile) -> Path:
    validate_profile(profile)
    folder.mkdir(parents=True, exist_ok=True)
    paths = list(folder.glob("profile-*.json"))
    target = profile_path(folder, profile.name)
    if not target.exists() and len(paths) >= MAX_PROFILES:
        raise ValueError("Profile limit reached.")
    with atomic_output(target) as output:
        output.write_text(
            json.dumps(profile.as_json(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return target


def load_profiles(folder: Path) -> tuple[ScannerProfile, ...]:
    if not folder.is_dir():
        return ()
    profiles: list[ScannerProfile] = []
    for path in sorted(folder.glob("profile-*.json"), key=lambda item: item.name.casefold()):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                continue
            profile = ScannerProfile(
                name=str(raw.get("name", "")),
                device=str(raw.get("device", "")),
                source=str(raw.get("source", "")),
                kind=str(raw.get("kind", "scan-read")),
                builtin=raw.get("builtin", False) is True,
                dpi=raw.get("dpi", 300),
                color=str(raw.get("color", "gray")),
                duplex=raw.get("duplex", False) is True,
                manual_duplex=raw.get("manual_duplex", False) is True,
                timeout=raw.get("timeout", 90),
                countdown=raw.get("countdown", 10),
                countdown_sound=raw.get("countdown_sound", True) is True,
                split=str(raw.get("split", "middle")),
                right_to_left=raw.get("right_to_left", False) is True,
                sides=str(raw.get("sides", "both")),
                recognize=raw.get("recognize", True) is True,
                wait_to_recognize=raw.get("wait_to_recognize", False) is True,
                read=raw.get("read", True) is True,
                move_cursor=raw.get("move_cursor", True) is True,
                task=str(raw.get("task", "general")),
                languages=tuple(
                    item for item in raw.get("languages", ["eng"]) if isinstance(item, str)
                )
                if isinstance(raw.get("languages", ["eng"]), list)
                else ("eng",),
                engine=str(raw.get("engine", "")),
                denoise=raw.get("denoise", False) is True,
                tables=raw.get("tables", True) is True,
                remove_blank=raw.get("remove_blank", False) is True,
                skip_blank=raw.get("skip_blank", True) is True,
                read_ready=raw.get("read_ready", True) is True,
                deferred_ocr=raw.get("deferred_ocr", False) is True,
                category=str(raw.get("category", ""))[:80],
                searchable_pdf=raw.get("searchable_pdf", False) is True,
            )
            validate_profile(profile)
            profiles.append(profile)
        except (OSError, ValueError, json.JSONDecodeError, TypeError):
            continue
    return tuple(profiles)


def delete_profile(folder: Path, name: str) -> bool:
    target = profile_path(folder, name)
    if not target.is_file():
        return False
    target.unlink()
    return True


def copy_profile(profile: ScannerProfile, name: str) -> ScannerProfile:
    copied = replace(profile, name=name, builtin=False)
    validate_profile(copied)
    return copied


def rename_profile(folder: Path, profile: ScannerProfile, name: str) -> ScannerProfile:
    renamed = copy_profile(profile, name)
    target = profile_path(folder, name)
    if target.exists():
        raise ValueError("A profile already uses that name.")
    save_profile(folder, renamed)
    delete_profile(folder, profile.name)
    return renamed


def builtin_profiles() -> tuple[ScannerProfile, ...]:
    """Default acquisition behaviors; independent copies of each built-in."""
    return (
        ScannerProfile("Scan and Read", kind="scan-read", builtin=True),
        ScannerProfile(
            "Background Scanning",
            kind="background",
            builtin=True,
            read=False,
            move_cursor=False,
            wait_to_recognize=True,
        ),
        ScannerProfile(
            "Automatic Multipage",
            kind="feeder",
            builtin=True,
            read=True,
            read_ready=True,
        ),
        ScannerProfile(
            "Timed Flatbed",
            kind="timed",
            builtin=True,
            read=False,
            move_cursor=False,
        ),
        ScannerProfile(
            "Book",
            kind="book",
            builtin=True,
            task="book",
            split="auto",
            read=False,
            move_cursor=False,
        ),
        ScannerProfile(
            "Image Only",
            kind="image-only",
            builtin=True,
            recognize=False,
            read=False,
            move_cursor=False,
            wait_to_recognize=False,
        ),
        ScannerProfile(
            "Batch Scanning",
            kind="batch",
            builtin=True,
            wait_to_recognize=True,
            read=False,
            move_cursor=False,
        ),
        ScannerProfile("Mail Sorter", kind="mail", builtin=True, task="general"),
        ScannerProfile(
            "Archive",
            kind="archive",
            builtin=True,
            color="color",
            read=False,
            move_cursor=False,
            searchable_pdf=True,
        ),
    )


def restore_builtin_profiles(folder: Path) -> tuple[ScannerProfile, ...]:
    """Restore or replace built-ins while preserving user-created profiles."""
    existing = [profile for profile in load_profiles(folder) if not profile.builtin]
    for profile in builtin_profiles():
        save_profile(folder, profile)
    return tuple((*builtin_profiles(), *existing))
