"""Per-page original and corrected text for a live scan document."""

from dataclasses import dataclass
from pathlib import Path


@dataclass
class ScanPage:
    image: Path
    original: str = ""
    corrected: str = ""
    selection: tuple[int, int] = (0, 0)
    edited: bool = False

    def recognize(self, text: str) -> None:
        self.original = text
        if not self.edited:
            self.corrected = text
