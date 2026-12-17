"""Suggest coarse stripe geometry without decoding, recognizing or storing any value."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from PIL import Image

from quill.io.scanning.card_outline import CardBounds, estimate_bounds


@dataclass(frozen=True)
class RegionEvidence:
    version: str
    card: CardBounds | None
    stripe: tuple[int, int, int, int] | None


def regions(source: Path) -> RegionEvidence:
    with Image.open(source) as image:
        if image.width * image.height > 40_000_000:
            raise ValueError("Side exceeds the image limit.")
        with image.convert("RGB") as rgb:
            digest = sha256(str(rgb.size).encode())
            digest.update(rgb.tobytes())
            small = rgb.convert("L").resize((100, 100))
    runs = []
    pixels = small.tobytes()  # Mode L stores one unsigned byte per pixel.
    for y in range(100):
        row = pixels[100 * y : 100 * (y + 1)]
        transitions = [x for x in range(1, 100) if abs(row[x] - row[x - 1]) >= 55]
        if len(transitions) >= 12:
            runs.append((y, min(transitions), max(transitions)))
    stripe = None
    if runs:
        top, bottom = runs[0][0], runs[-1][0]
        left, right = min(r[1] for r in runs), max(r[2] for r in runs)
        if 4 <= bottom - top <= 40 and len(runs) >= (bottom - top) * 0.85:
            left, top = max(0, left - 3), max(0, top - 3)
            stripe = (left, top, min(100, right + 4) - left, min(100, bottom + 4) - top)
    return RegionEvidence(digest.hexdigest(), estimate_bounds(source), stripe)
