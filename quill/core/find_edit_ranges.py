"""Convert Find All results to rich-control ranges in one forward pass."""

from collections.abc import Iterable

from quill.core.find_model import FindMatch
from quill.core.text_units import native_length


def rich_edit_ranges(text: str, matches: Iterable[FindMatch]) -> list[tuple[int, int]]:
    """Keep gaps between ordered matches out of the edit, including formatted text."""
    ranges = []
    previous = position = 0
    for match in matches:
        start = position + native_length(text[previous : match.start])
        position = start + native_length(text[match.start : match.end])
        ranges.append((start, position))
        previous = match.end
    return ranges
