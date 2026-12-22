"""Capture-time splitting for a two-page book spread."""

from pathlib import Path

from PIL import Image, ImageOps


def split_book_spread(
    source: Path,
    destination: Path,
    *,
    left_to_right: bool = True,
    mode: str = "middle",
) -> tuple[Path, Path]:
    """Split a spread down the middle and write two lossless PNG pages."""
    with Image.open(source) as opened:
        opened.load()
        if opened.width < 2:
            raise ValueError("The spread is too narrow to split.")
        middle = opened.width // 2
        if mode == "auto":
            gray = ImageOps.grayscale(opened)
            low, high = (
                max(1, int(opened.width * 0.2)),
                min(opened.width - 1, int(opened.width * 0.8)),
            )
            scores = []
            for column in range(low, high):
                band = gray.crop((column, 0, min(opened.width, column + 5), opened.height))
                scores.append((sum(band.histogram()[:210]), column))
            if scores:
                middle = min(scores)[1] + 2
        elif mode != "middle":
            raise ValueError("Book split mode must be middle or auto.")
        left = opened.crop((0, 0, middle, opened.height))
        right = opened.crop((middle, 0, opened.width, opened.height))
        ordered = (left, right) if left_to_right else (right, left)
        destination.mkdir(parents=True, exist_ok=True)
        first = destination / "spread-left.png"
        second = destination / "spread-right.png"
        ordered[0].save(first, format="PNG")
        ordered[1].save(second, format="PNG")
    return first, second
