"""Where a page came from, as Scan asked for it: the facts a diagnosis reports.

The flatbed and the feeder both ask PageScan for the same picture, so the
request lives here once and both use it (``start_flatbed``, ``spool_feeder``).
A page keeps a :class:`PageSource` for the session only: a reopened session
knows a picture file's name but not the scanner that made it.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["API", "COLOR", "DPI", "TWAIN_API", "PageSource", "colour_words"]

#: What Scan asks every scanner for.
DPI = 300
COLOR = "gray"
#: How the request reaches the scanner.
API = "PageScan, through Windows Image Acquisition (WIA)"
#: A TWAIN source (quill.io.scanning.twain) asks for the same picture another way.
TWAIN_API = "TWAIN, through the TWAIN Data Source Manager installed on this computer (TWAINDSM)"


def colour_words(color: str) -> str:
    """PageScan's colour name in plain words."""
    return {"gray": "greyscale", "color": "colour", "bw": "black and white"}.get(color, color)


@dataclass(frozen=True, slots=True)
class PageSource:
    """How one page reached Scan. *kind* is flatbed, feeder, camera or file."""

    kind: str
    device: str = ""
    source: str = ""
    dpi: int = 0
    color: str = ""
    api: str = ""
    file_name: str = ""

    @property
    def scanner(self) -> bool:
        return self.kind in {"flatbed", "feeder"}

    def sentence(self) -> str:
        """One plain sentence: what made the page, and what Scan asked for."""
        if self.scanner:
            what = "Flatbed scanner" if self.kind == "flatbed" else "Document feeder"
            name = f" {self.device}" if self.device else ""
            source = f", source {self.source}" if self.source else ""
            asked = (
                f"; Scan asked for {self.dpi} dots per inch in {colour_words(self.color)}"
                if self.dpi
                else ""
            )
            api = f", through {self.api}" if self.api else ""
            return f"{what}{name}{source}{asked}{api}."
        if self.kind == "camera":
            return "A picture taken with the camera in Scan."
        if self.file_name:
            return f"An imported file: {self.file_name}."
        return "Not recorded. The page may come from a reopened session."
