"""Why Scan judged a page blank: the facts, then what to try (QUILL Scan 1.1).

A page is skipped as blank before any reading model runs (``page_quality``):
every pixel, in every colour channel, must be at or above ``PAPER_WHITE``. When
a scanner hands Scan an all-white picture of a printed page, the person hears
"looks blank" and nothing more. This module measures the picture again and
writes a plain report that states what is true of it, where it came from and
which checks were used, then gives next steps that name Scan's real commands.

wx-free and network-free. ``save_files`` writes only where the person chose,
only when asked, and puts the page picture in only when they ticked for it.
"""

from __future__ import annotations

import json
import platform
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageOps, ImageStat

from quill.core.atomic_io import atomic_output
from quill.io.scanning.acquisition import TWAIN_API, PageSource
from quill.io.scanning.page_quality import INK, PAPER_WHITE, blank_original
from quill.stability.redaction import redact_home_folder, redact_text_for_bundle

__all__ = [
    "BLANK_CHECK",
    "ChannelStats",
    "Diagnosis",
    "Measurements",
    "diagnose",
    "measure",
    "next_steps",
    "report",
    "save_files",
    "windows_version",
]

#: The blank check, in the words the report uses.
BLANK_CHECK = (
    f"A page counts as blank only when every pixel, in every colour channel, is "
    f"{PAPER_WHITE} or brighter on a scale of 0 (black) to 255 (white). Pictures with "
    "transparency, and colour formats other than black and white, greyscale and RGB, "
    "are never counted as blank."
)

#: The same limit ``page_quality`` keeps.
MAX_PIXELS = 40_000_000

_MODES = {
    "1": "black and white",
    "L": "greyscale",
    "RGB": "colour (RGB)",
    "RGBA": "colour with transparency (RGBA)",
    "P": "palette colour",
    "LA": "greyscale with transparency",
    "CMYK": "print colour (CMYK)",
}


@dataclass(frozen=True, slots=True)
class ChannelStats:
    name: str
    minimum: int
    maximum: int
    mean: float


@dataclass(frozen=True, slots=True)
class Measurements:
    mode: str
    width: int
    height: int
    dpi: float | None
    channels: tuple[ChannelStats, ...]
    #: Share of pixels with any channel darker than PAPER_WHITE (0 to 1).
    below_white: float
    #: Share of pixels at or darker than INK in a greyscale copy (0 to 1).
    below_ink: float
    #: Whether the blank check can judge this kind of picture at all.
    checkable: bool
    blank: bool

    @property
    def pixels(self) -> int:
        return self.width * self.height

    @property
    def pure_white(self) -> bool:
        return all(channel.minimum >= 255 for channel in self.channels)


@dataclass(frozen=True, slots=True)
class Diagnosis:
    """Everything one report says, ready to show, speak, copy or save."""

    page_number: int
    skipped: bool
    measurements: Measurements
    source: PageSource
    engine: str
    app_version: str
    windows: str
    #: Read anyway, because Skip blank pages was off, and the reading found no text.
    read: bool = False


def windows_version() -> str:
    """This computer's Windows version, as Python reports it."""
    release, version, _csd, _ptype = platform.win32_ver()
    if release:
        return f"Windows {release} (version {version})"
    return platform.platform()


def _below(band: Image.Image, level: int) -> Image.Image:
    return band.point(lambda v: 255 if v < level else 0)


def _share_set(mask: Image.Image) -> float:
    histogram = mask.histogram()
    total = sum(histogram)
    share: float = (histogram[255] / total) if total else 0.0
    return share


def measure(path: Path) -> Measurements:
    """Measure the picture at *path* the way the blank check sees it."""
    with Image.open(path) as image:
        if image.width * image.height > MAX_PIXELS:
            raise ValueError("Page exceeds image limit")
        image.load()
        checkable = image.mode in {"1", "L", "RGB"} and "transparency" not in image.info
        blank = blank_original(image)
        raw_dpi = image.info.get("dpi")
        dpi = round(float(raw_dpi[0]), 1) if raw_dpi else None
        values = image if image.mode in {"L", "RGB", "RGBA", "LA", "CMYK"} else image.convert("L")
        stat = ImageStat.Stat(values)
        channels = tuple(
            ChannelStats(name, int(low), int(high), round(float(mean), 2))
            for name, (low, high), mean in zip(
                values.getbands(), stat.extrema, stat.mean, strict=True
            )
        )
        colour = values.convert("RGB") if values.mode not in {"L", "RGB"} else values
        mask = _below(colour.getchannel(0), PAPER_WHITE)
        for band in colour.split()[1:]:
            mask = ImageChops.lighter(mask, _below(band, PAPER_WHITE))
        grey = ImageOps.grayscale(colour)
        return Measurements(
            mode=image.mode,
            width=image.width,
            height=image.height,
            dpi=dpi,
            channels=channels,
            below_white=_share_set(mask),
            below_ink=_share_set(grey.point(lambda v: 255 if v <= INK else 0)),
            checkable=checkable,
            blank=blank,
        )


def diagnose(
    path: Path,
    *,
    page_number: int,
    skipped: bool,
    source: PageSource,
    engine: str,
    app_version: str,
    windows: str | None = None,
    read: bool = False,
) -> Diagnosis:
    """Measure the page and gather what the report says about it."""
    return Diagnosis(
        page_number=page_number,
        skipped=skipped,
        measurements=measure(path),
        source=source,
        engine=engine,
        app_version=app_version,
        windows=windows if windows is not None else windows_version(),
        read=read,
    )


def _percent(share: float, pixels: int) -> str:
    count = round(share * pixels)
    if count and share < 0.0001:
        return f"less than 0.01 percent ({count:,} of {pixels:,} pixels)"
    return f"{share * 100:.2f} percent ({count:,} of {pixels:,} pixels)"


def next_steps(found: Diagnosis) -> list[str]:
    """What to try, from the facts; each step names a real command in Scan."""
    m, source = found.measurements, found.source
    steps: list[str] = []
    if found.read:
        read = (
            f"Try another reading model: {found.engine} already read this page and found "
            "no text. In the page's context menu (the Applications key), Read this page "
            "again with reads it once with the model you choose."
        )
    elif found.skipped:
        read = (
            "Read it anyway: the Read it anyway button in this window brings the page back "
            "and reads it with the blank check ignored."
        )
    else:
        read = (
            "Read it anyway: the Read it anyway button in this window, or Read, Read this "
            "page again, reads the page with the blank check ignored."
        )
    if m.blank and m.pure_white and source.scanner:
        steps.append(
            "The scanner gave Scan a completely white picture: there is nothing on it for "
            "any reading model to find. If the page has print on it, the picture was lost "
            "between the scanner and Scan."
        )
        steps.append(
            "Test the scanner's Windows driver: scan the same page with Windows Scan, or "
            "Windows Fax and Scan, in greyscale at 300 dots per inch. If that picture is "
            "white too, the problem is in the scanner's Windows (WIA) driver, not in Scan."
        )
        if source.api == TWAIN_API:
            steps.append(
                "Try the scanner's other entry in the Flatbed scanner list: press F4, then "
                "Alt+C, choose the same scanner marked Windows scanning, WIA, and scan the "
                "page again."
            )
        else:
            steps.append(
                "Try the scanner's TWAIN entry in the F4 list: press F4, then Alt+C, and if "
                "the same scanner is also listed as TWAIN driver, choose it and scan the page "
                "again. TWAIN reaches the scanner through its maker's driver rather than WIA. "
                "If no TWAIN row appears, Scan, Scanners, Also list TWAIN drivers may be off. "
                "TWAIN support is new and has not yet been tested on real scanners."
            )
        steps.append(
            "Close the scanner maker's own scanning program and any utility it leaves "
            "running, then scan again in Scan: some hold the scanner while they are open."
        )
        steps.append(
            "Check the USB cable and try another USB port, then install the newest driver "
            "for the scanner from its maker, and press F4 in Scan to look for it again."
        )
        steps.append(
            "Until then: scan with the maker's software, save the picture, and bring it in "
            "with Batch, Add files (Ctrl+Shift+O), or copy the file and paste it with "
            "Ctrl+Shift+V."
        )
    elif m.blank and m.pure_white:
        steps.append(
            "The picture itself is completely white. Open the file in another program to "
            "check it; if it is white there too, the words were lost before the picture "
            "reached Scan."
        )
    elif m.blank:
        darkest = min(channel.minimum for channel in m.channels)
        steps.append(
            f"The picture is not pure white: its darkest pixels are {darkest} of 255, just "
            "above the blank check's limit. Very faint print, pale pencil, or a scanner set "
            "too light can look like this."
        )
        steps.append(read)
        if source.scanner:
            steps.append(
                "Scan the page again with the lid closed and the page flat on the glass. If "
                "the scanner maker's software has a brightness or contrast setting, check "
                "that it is not set too light."
            )
    else:
        steps.append(
            "The picture as it is now is not blank by Scan's check. It may have been "
            "replaced or turned since it was judged; Read, Read this page again reads it."
        )
    if m.blank and m.pure_white:
        steps.insert(1, read)
    if not found.read:  # read anyway means Skip blank pages is already off
        steps.append(
            "Read every page from now on, even ones that look blank: turn off Scan, "
            "Scanning options, Skip blank pages."
        )
    return steps


def report(found: Diagnosis) -> str:
    """The plain-text report: facts first, then next steps."""
    m = found.measurements
    rows = [f"Blank page diagnosis, page {found.page_number}"]
    if not m.blank:
        rows.append("Verdict: this picture is not blank by Scan's check.")
    elif found.read:
        rows.append(
            "Verdict: Scan's blank check judged this page blank, and Scan kept it and read "
            "it anyway, because Skip blank pages is off. The reading found no text."
        )
    elif found.skipped:
        rows.append("Verdict: Scan judged this page blank and skipped it before reading.")
    else:
        rows.append("Verdict: Scan judged this page blank and kept it, flagged, without reading.")
    rows.append(f"Judged by: Scan's own blank check, not a reading model. {BLANK_CHECK}")
    if not m.checkable:
        rows.append("This kind of picture is never counted as blank.")
    kind = _MODES.get(m.mode, m.mode)
    rows.append(f"Picture: {m.width} by {m.height} pixels, {kind} (mode {m.mode}).")
    rows.append(
        f"Resolution: {m.dpi:g} dots per inch."
        if m.dpi
        else "Resolution: not recorded in the picture."
    )
    for channel in m.channels:
        rows.append(
            f"Channel {channel.name}: darkest {channel.minimum}, brightest {channel.maximum}, "
            f"average {channel.mean:.2f}."
        )
    rows.append(
        f"Pixels darker than {PAPER_WHITE}, the blank limit: {_percent(m.below_white, m.pixels)}."
    )
    rows.append(
        f"Pixels at {INK} or darker, what Scan counts as ink: {_percent(m.below_ink, m.pixels)}."
    )
    rows.append(f"Source: {found.source.sentence()}")
    if found.read:
        rows.append(
            f"Reading model selected: {found.engine}. {found.engine} ran and found no text."
        )
    elif m.blank:
        rows.append(
            f"Reading model selected: {found.engine}. It never ran, because the page was "
            "judged blank before reading."
        )
    else:
        rows.append(f"Reading model selected: {found.engine}.")
    rows.append(f"QUILL Scan {found.app_version}, on {found.windows}.")
    rows.append("")
    rows.append("What to try next")
    rows.extend(f"{number}. {step}" for number, step in enumerate(next_steps(found), 1))
    return "\n".join(rows)


def _redact(value: Any) -> Any:
    if isinstance(value, str):
        return redact_home_folder(value)
    if isinstance(value, dict):
        return {key: _redact(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_redact(item) for item in value]
    return value


def as_json(found: Diagnosis) -> dict[str, Any]:
    """The measurements and facts, for a file a helper can read."""
    data = asdict(found)
    data["blank_check"] = {"paper_white": PAPER_WHITE, "ink": INK, "rule": BLANK_CHECK}
    redacted: dict[str, Any] = _redact(data)
    return redacted


def save_files(
    folder: Path, found: Diagnosis, *, picture: Path | None = None, now: datetime | None = None
) -> Path:
    """Write the report, its measurements and (only if given) the picture.

    A new folder inside *folder*, so nothing already there is replaced. Each
    file is written whole or not at all. Nothing is sent anywhere.
    """
    stamp = (now or datetime.now()).strftime("%Y-%m-%d %H%M%S")
    target = Path(folder) / f"QUILL Scan blank page {found.page_number} {stamp}"
    suffix = 2
    while target.exists():
        target = Path(folder) / f"QUILL Scan blank page {found.page_number} {stamp} ({suffix})"
        suffix += 1
    target.mkdir(parents=True)
    with atomic_output(target / "report.txt") as temp:
        temp.write_text(redact_text_for_bundle(redact_home_folder(report(found))), encoding="utf-8")
    with atomic_output(target / "measurements.json") as temp:
        temp.write_text(json.dumps(as_json(found), indent=1), encoding="utf-8")
    if picture is not None:
        name = f"page {found.page_number}{Path(picture).suffix or '.png'}"
        with atomic_output(target / name, require_nonempty=True) as temp:
            temp.write_bytes(Path(picture).read_bytes())
    return target
