"""Where Auphonic results are saved, and how large one upload may be (#2200).

Two things a person decides for Quill Converter's Process with Auphonic, kept in
``ConverterSettings`` and set in File > Preferences:

* **Where results go** (:class:`ResultsPlace`). The Converter's own rule -- a
  folder named after the file, inside the output folder (``Converted`` beside
  the source when none is chosen) -- or literally beside the source file, or one
  folder the person picked. Whichever it is applies to sound and video results
  alike, is the folder checked for writing before anything is uploaded
  (:meth:`ResultsPlace.problems`), and is written into the production's record,
  so Auphonic Work Waiting and Download Again save where the run said it would.
  Nothing is ever replaced: the shared client numbers a name that is taken
  ("name (2).mp4").
* **The upload size ceiling** (:func:`limit_bytes`). Quill Converter's own guard
  against a file queued by mistake, not a limit Auphonic publishes; 8 GB unless
  changed, and always between :data:`MIN_LIMIT_GB` and :data:`MAX_LIMIT_GB`.

Pure apart from the folder check, which creates a missing folder and proves it
writable. wx-free, strict-typed.
"""

from __future__ import annotations

import math
import re
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

#: The Converter's own rule: a folder named after the file, inside the output folder.
CONVERTER = "converter"
#: Literally beside the source file.
BESIDE = "beside"
#: One folder the person picked.
CUSTOM = "custom"
RESULT_MODES: tuple[str, ...] = (CONVERTER, BESIDE, CUSTOM)
#: The chooser's rows, in :data:`RESULT_MODES` order.
MODE_LABELS: dict[str, str] = {
    CONVERTER: "In a folder named after each file, inside the output folder",
    BESIDE: "Beside each original file",
    CUSTOM: "In a folder you choose",
}

DEFAULT_LIMIT_GB = 8.0
MIN_LIMIT_GB = 1.0
MAX_LIMIT_GB = 64.0
_GIB = 1024 * 1024 * 1024


# -- the upload size ceiling ----------------------------------------------------------


def clamp_limit_gb(value: object) -> float:
    """*value* as a whole number of gigabytes inside the allowed range.

    Anything that is not a number (or is not finite) is the default; a number
    outside the range is brought to its nearer end.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return DEFAULT_LIMIT_GB
    if not math.isfinite(value):
        return DEFAULT_LIMIT_GB
    return float(min(max(round(value), MIN_LIMIT_GB), MAX_LIMIT_GB))


def typed_gigabytes(text: str) -> float | None:
    """The number a person typed, as it was typed; ``None`` when it is not one.

    "16", "16 GB" and "16.0" are all sixteen. Not clamped: the caller clamps,
    and can then say that the limit was brought to an end of the range.
    """
    cleaned = re.sub(r"\s*(gb|gigabytes?)\s*$", "", text.strip(), flags=re.IGNORECASE)
    try:
        number = float(cleaned.replace(",", "."))
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def limit_words(gigabytes: float) -> str:
    return f"{clamp_limit_gb(gigabytes):g} GB"


def limit_bytes(gigabytes: object) -> int:
    """The most one upload may be, in bytes, for the setting's value.

    The default is the video module's own constant, read when asked, so the two
    cannot drift apart.
    """
    from quill.core.publish import auphonic_video

    chosen = clamp_limit_gb(gigabytes)
    if chosen == DEFAULT_LIMIT_GB:
        return auphonic_video.UPLOAD_LIMIT_BYTES
    return int(chosen) * _GIB


# -- folder names ---------------------------------------------------------------------


def folder_name(name: str) -> str:
    """*name* as one safe folder name (never a path, never empty)."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", name)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(". ")
    return cleaned[:120] or "Auphonic"


def result_folder(dest: Path, name: str) -> Path:
    """The Converter's own rule: a folder named *name* inside *dest*."""
    return dest / folder_name(name)


def result_mode(value: object) -> str:
    """*value* when it is one of :data:`RESULT_MODES`, else the Converter's rule."""
    return value if isinstance(value, str) and value in RESULT_MODES else CONVERTER


def _temporary(source: Path) -> bool:
    """A file from Convert from URL sits in a temp folder Windows may empty."""
    try:
        source.resolve().relative_to(Path(tempfile.gettempdir()).resolve())
    except (OSError, ValueError):
        return False
    return True


# -- the place ------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ResultsPlace:
    """The person's choice of where results are saved.

    *dest* in every method is the Converter's output folder for this queue, the
    one its own conversions use. *source* is the file a production was made
    from (a multitrack production's first track).
    """

    mode: str = CONVERTER
    custom: str = ""

    @property
    def rule(self) -> str:
        """The rule in force: a custom choice with no usable folder is the Converter's."""
        if self.mode == CUSTOM:
            return CUSTOM if self._custom() is not None else CONVERTER
        return BESIDE if self.mode == BESIDE else CONVERTER

    def _custom(self) -> Path | None:
        text = self.custom.strip()
        if not text:
            return None
        folder = Path(text).expanduser()
        return folder if folder.is_absolute() else None

    def _beside(self, source: Path | None) -> bool:
        return self.rule == BESIDE and source is not None and not _temporary(source)

    def folder(self, dest: Path, source: Path | None, name: str) -> Path:
        """Where one production's results are saved.

        *name* names the folder under the Converter's rule. Beside the source
        falls back to that rule for a file in the temp folder (Convert from
        URL) and for a production with no source on this computer.
        """
        custom = self._custom()
        if self.rule == CUSTOM and custom is not None:
            return custom
        if self._beside(source) and source is not None:
            return source.parent
        return result_folder(dest, name)

    def checked(self, dest: Path, source: Path | None) -> Path:
        """The folder proved writable before anything is uploaded.

        Under the Converter's rule that is the output folder itself, which the
        per-file folders are made inside; otherwise the folder the results go in.
        """
        custom = self._custom()
        if self.rule == CUSTOM and custom is not None:
            return custom
        if self._beside(source) and source is not None:
            return source.parent
        return dest

    def problems(self, dest: Path, sources: Sequence[Path]) -> dict[Path, str]:
        """Each of *sources* whose results could not be saved, with why.

        One check per distinct folder. Asked before the first upload: a bad
        folder found afterwards is found after credit is spent.
        """
        from quill.core.publish.auphonic_safety import folder_problem

        asked: dict[Path, str] = {}
        found: dict[Path, str] = {}
        for source in sources:
            folder = self.checked(dest, source)
            if folder not in asked:
                asked[folder] = folder_problem(folder)
            if asked[folder]:
                found[source] = asked[folder]
        return found

    def root(self, dest: Path, sources: Sequence[Path]) -> Path:
        """The one folder to open after a run that saved more than one production."""
        return self.checked(dest, sources[0] if sources else None)

    def words(self, dest: Path, sources: Sequence[Path], *, title: str = "") -> str:
        """The confirmation's sentence about where results go.

        With *title* the run is one multitrack production of that name;
        without, one production for each of *sources*.
        """
        first = sources[0] if sources else None
        if title:
            return f"The final mix is saved in {self.folder(dest, first, title)}."
        custom = self._custom()
        if self.rule == CUSTOM and custom is not None:
            return f"Every file's results are saved in {custom}."
        named = f"Each file's results are saved in a folder named after it, inside {dest}."
        if self.rule != BESIDE:
            return named
        away = [source for source in sources if _temporary(source)]
        if away and len(away) == len(sources):
            return named  # every one came from a web address
        words = "Each file's results are saved beside it, in the folder it is in."
        if away:
            words += (
                " A file that came from a web address has no folder of its own: its "
                f"results are saved in a folder named after it, inside {dest}."
            )
        return words


def open_folder(out_dirs: Sequence[str], *, nested: bool) -> Path:
    """The one folder a fetch of waiting work offers to open.

    *out_dirs* are the productions' own results folders. When they share one
    it is that folder -- or, with *nested* (the Converter's rule, a folder per
    file), the output folder it sits in. Otherwise the folder they have in
    common, else the first.
    """
    import os

    folders = [Path(text) for text in out_dirs if text]
    if not folders:
        return Path.home()
    if len(set(folders)) == 1:
        return folders[0].parent if nested else folders[0]
    try:
        return Path(os.path.commonpath([str(folder) for folder in folders]))
    except ValueError:  # different drives
        return folders[0]
