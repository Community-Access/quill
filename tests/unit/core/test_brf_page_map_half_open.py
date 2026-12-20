"""BRF page map: a page's first character belongs to that page (#4708 Row 6, #2903)."""

from __future__ import annotations

from quill.core.braille_position import BraillePositionResolver
from quill.core.brf_document import BRFDocument
from quill.core.brf_page_map import build_page_map


def _calculated_doc(lines: int, line_height: int = 2) -> BRFDocument:
    doc = BRFDocument.from_text_and_suffix("\n".join(f"L{i}" for i in range(lines)), "brf")
    doc.line_height = line_height
    return doc


def test_first_character_of_a_calculated_page_maps_to_that_page() -> None:
    page_map = build_page_map(_calculated_doc(6), mode="calculated")
    assert page_map.page_count == 3
    for page in page_map.pages:
        assert page_map.page_containing(page.start_offset) is page
        # The character before it is still the previous page.
        if page.index:
            assert page_map.page_containing(page.start_offset - 1).index == page.index - 1


def test_form_feed_still_belongs_to_the_page_it_ends() -> None:
    doc = BRFDocument.from_text_and_suffix("AAA\x0cBBB\x0cCCC", "brf")
    page_map = build_page_map(doc)
    assert page_map.page_containing(3).index == 0  # the first FF
    assert page_map.page_containing(4).index == 1  # first character after it
    assert page_map.page_containing(7).index == 1  # the second FF
    assert page_map.page_containing(8).index == 2


def test_next_page_walks_every_page_without_form_feeds() -> None:
    # Next Braille Page from the top of page 2 used to land on page 2 again.
    resolver = BraillePositionResolver(_calculated_doc(6), mode="calculated")
    offset = 0
    visited = [resolver.resolve(offset).page]
    while True:
        following = resolver.next_page_offset(offset)
        if following == offset:
            break
        offset = following
        visited.append(resolver.resolve(offset).page)
    assert visited == [1, 2, 3]


def test_go_to_page_then_position_reports_that_page() -> None:
    resolver = BraillePositionResolver(_calculated_doc(6), mode="calculated")
    for page in (1, 2, 3):
        position = resolver.resolve(resolver.go_to_page(page))
        assert (position.page, position.line, position.cell) == (page, 1, 1)


def test_previous_page_from_a_page_start_goes_back_one() -> None:
    resolver = BraillePositionResolver(_calculated_doc(6), mode="calculated")
    third = resolver.go_to_page(3)
    assert resolver.previous_page_offset(third) == resolver.go_to_page(2)
