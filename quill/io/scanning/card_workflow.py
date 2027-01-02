"""Local card reading and explicit review state; no GUI, network or export side effects."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event

from PIL import Image

from quill.io.ocr import OcrResult
from quill.io.scanning.card_split import split_cards, whole_card
from quill.io.scanning.card_upright import CardReading, orient_card
from quill.io.scanning.contact_fields import Contact, ContactSuggestions, suggest_contact
from quill.io.scanning.recognition import Preferences, recognize_card


def card_reader(prefs: Preferences, stop: Event) -> Callable[[Image.Image], OcrResult]:
    """Use only a locally available OCR engine, with short-lived private crops."""

    def read(image: Image.Image) -> OcrResult:
        with TemporaryDirectory(prefix="quill-card-") as folder:
            path = Path(folder) / "card.png"
            image.save(path, format="PNG")
            return recognize_card(path, prefs, stop)

    return read


def process_cards(
    image: Image.Image, count: int | None, single: bool, prefs: Preferences, stop: Event
) -> tuple[list[CardReading], str]:
    """Split a working copy and read each card without modifying the source.

    A *count* of None means the person is not sure, so no mismatch is reported.
    """
    split = None if single else split_cards(image, expected_count=count, cancelled=stop.is_set)
    crops = (whole_card(image),) if split is None else split.cards
    reader = card_reader(prefs, stop)
    return (
        [orient_card(crop.image, reader, prefs.engine, cancelled=stop.is_set) for crop in crops],
        "" if split is None else split.warning,
    )


@dataclass
class Draft:
    reading: CardReading
    suggestion: ContactSuggestions
    contact: Contact
    reviewed: bool = False
    skipped: bool = False
    undo: tuple[CardReading, ContactSuggestions, Contact, bool, CardReading | None] | None = None
    back: CardReading | None = None

    @classmethod
    def from_reading(cls, reading: CardReading, back: CardReading | None = None) -> "Draft":
        text = reading.recognition.text
        codes = reading.contact_codes
        if back is not None:
            text += "\n" + back.recognition.text
            codes += back.contact_codes
        suggestion = suggest_contact(text, codes)
        return cls(reading, suggestion, suggestion.contact, back=back)

    def with_reading(self, reading: CardReading, *, back: bool = False) -> "Draft":
        """Replace or attach an explicitly chosen side; all approval is reset."""
        changed = (
            self.from_reading(self.reading, reading)
            if back
            else self.from_reading(reading, self.back)
        )
        changed.skipped = self.skipped
        changed.undo = (self.reading, self.suggestion, self.contact, self.reviewed, self.back)
        return changed


def selected_contacts(drafts: Sequence[Draft]) -> list[Contact]:
    """Every included card requires explicit review, even after corrections."""
    kept = [draft for draft in drafts if not draft.skipped]
    if not kept:
        raise ValueError("No contacts selected.")
    if any(not draft.reviewed for draft in kept):
        raise ValueError("Review and approve every included contact, or skip it, before saving.")
    return [draft.contact for draft in kept]
