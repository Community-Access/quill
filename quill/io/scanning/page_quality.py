"""Look at a scanned picture before reading it (qs.md Part 5, items 1 to 3).

Check the original for blankness and a small grey copy for placement with Pillow.

- **blank**: the entire original is effectively white, including all margins.
- **fingerprint**: a 64-bit difference hash, so the same sheet scanned twice is noticed;
- **cut-off edges**: ink in a thin strip along an edge means the page runs off there;
- **tilt**: the angle at which the rows of text line up best.

Blank pages can be skipped before OCR with undo. The other answers are hints.
The original image is kept as scanned. wx-free and engine-free, so the tests drive it
with drawn pictures, never photographs.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps

#: Grey level (0 black, 255 white) at or below which a pixel counts as ink.
INK = 110
#: The working copy's longest side, in pixels: small enough to be quick.
SAMPLE = 600
#: Allow only the top few levels of white for automatic skipping.
PAPER_WHITE = 251
#: Width of an edge strip, as a share of the page's side.
EDGE = 0.015
#: Share of an edge strip that must be ink for that edge to count as cut off.
EDGE_SHARE = 0.03
#: Two fingerprints this close (bits that differ, of 64) are the same sheet.
SAME_SHEET = 4
#: Smallest tilt worth mentioning, in degrees.
TILT_WORTH_SAYING = 2


@dataclass(frozen=True)
class PageLook:
    blank: bool
    fingerprint: int
    cut_edges: tuple[str, ...]  # "top", "bottom", "left", "right"
    tilt: int  # degrees, positive is clockwise; 0 when level or blank

    def placement_sentence(self) -> str:
        """One sentence about placement, or "" when the page looks well placed."""
        parts = []
        if self.cut_edges:
            edges = _join(self.cut_edges)
            plural = "edges look" if len(self.cut_edges) > 1 else "edge looks"
            parts.append(f"The {edges} {plural} cut off.")
            moves = [MOVES[edge] for edge in self.cut_edges if edge in MOVES]
            if moves:
                parts.append(f"Move the paper {_join(moves)} and scan again.")
        if abs(self.tilt) >= TILT_WORTH_SAYING:
            way = "clockwise" if self.tilt > 0 else "anticlockwise"
            parts.append(f"The page is tilted about {abs(self.tilt)} degrees {way}.")
        return " ".join(parts)


#: Which way to move the paper so text no longer runs off an edge.
MOVES = {"left": "right", "right": "left", "top": "down", "bottom": "up"}


def _join(words: Iterable[str]) -> str:
    unique: list[str] = list(dict.fromkeys(words))
    return unique[0] if len(unique) == 1 else ", ".join(unique[:-1]) + " and " + unique[-1]


def _blank_original(image: Image.Image) -> bool:
    """Only skip near-white originals. Prefer extra OCR to losing a small mark.

    A thumbnail can erase a digit or a narrow stroke. Grayscale can erase a
    yellow highlight. Check every channel before either transformation. Keep
    unfamiliar encodings, transparent images and ambiguous scans for OCR.
    """
    if image.mode not in {"1", "L", "RGB"} or "transparency" in image.info:
        return False
    # Pillow concatenates one 256-bin histogram per band in these modes.
    bins = image.histogram()
    return all(not any(bins[i : i + PAPER_WHITE]) for i in range(0, len(bins), 256))


def _sample(path: Path) -> tuple[Image.Image, bool]:
    with Image.open(path) as image:
        if image.width * image.height > 40_000_000:
            raise ValueError("Page exceeds image limit")
        blank = _blank_original(image)
        grey = ImageOps.grayscale(image)
    grey.thumbnail((SAMPLE, SAMPLE))
    return grey, blank


def _ink(image: Image.Image) -> Image.Image:
    """1 where there is ink, 0 elsewhere, as an 8-bit image of 255s and 0s."""
    return image.point(lambda v: 255 if v <= INK else 0)


def _share(ink: Image.Image, box: tuple[int, int, int, int]) -> float:
    region = ink.crop(box)
    pixels = region.width * region.height
    if not pixels:
        return 0.0
    histogram = region.histogram()
    # Pillow is untyped where the strict-typing CI runs, so name the type here.
    share: float = histogram[255] / pixels
    return share


def fingerprint(image: Image.Image) -> int:
    """A difference hash: does each of 8x8 cells get brighter to its right?"""
    small = image.resize((9, 8))
    values = list(small.tobytes())
    bits = 0
    for row in range(8):
        for col in range(8):
            left, right = values[row * 9 + col], values[row * 9 + col + 1]
            bits = (bits << 1) | (1 if left > right else 0)
    return bits


def same_sheet(a: int, b: int) -> bool:
    return (a ^ b).bit_count() <= SAME_SHEET


def _tilt(ink: Image.Image) -> int:
    """The whole-degree angle (-8 to 8) where the rows of ink line up most sharply."""
    best, best_angle = -1.0, 0
    for angle in range(-8, 9):
        turned = ink.rotate(angle, fillcolor=0) if angle else ink
        # One pixel wide: each row's average ink, all rows at once.
        rows = list(turned.resize((1, turned.height), Image.Resampling.BOX).tobytes())
        mean = sum(rows) / len(rows)
        spread = sum((r - mean) ** 2 for r in rows) / len(rows)
        if spread > best * 1.02:  # a level page wins a near tie
            best, best_angle = spread, angle
    # PIL turns anticlockwise for a positive angle; the page leans the other way.
    return -best_angle


def look(path: Path) -> PageLook:
    """Look at the picture at *path* once and answer all four questions."""
    grey, blank = _sample(path)
    ink = _ink(grey)
    width, height = ink.size
    edge_x, edge_y = max(1, round(width * EDGE)), max(1, round(height * EDGE))
    if width <= 2 * edge_x or height <= 2 * edge_y:
        # Too small to have margins (a pasted icon, a sliver): the boxes below
        # would turn inside out, so say nothing about blankness, edges or tilt
        # (the smoke run's tiny pages raised here, 2026-12-08).
        return PageLook(blank=False, fingerprint=fingerprint(grey), cut_edges=(), tilt=0)
    inner = (edge_x, edge_y, width - edge_x, height - edge_y)
    strips = {
        "top": (edge_x, 0, width - edge_x, edge_y),
        "bottom": (edge_x, height - edge_y, width - edge_x, height),
        "left": (0, edge_y, edge_x, height - edge_y),
        "right": (width - edge_x, edge_y, width, height - edge_y),
    }
    cut = () if blank else tuple(e for e, box in strips.items() if _share(ink, box) >= EDGE_SHARE)
    # A page whose ink fills every edge is a dark photograph or a scan with the
    # lid open, not a page cut off on all four sides: say nothing about edges.
    if len(cut) == 4:
        cut = ()
    tilt = 0 if blank else _tilt(ink.crop(inner))
    return PageLook(blank=blank, fingerprint=fingerprint(grey), cut_edges=cut, tilt=tilt)
