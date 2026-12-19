"""#4699 D111: the Library's rights rule and item identity.

* The Internet Archive's rights rule admits only an explicit open signal:
  membership of ``opensource`` (community uploads, mostly with no licence) or
  ``cdl`` (controlled lending) is not one, and a rights statement that says
  "not in the public domain" is never read as saying it is.
* Two records one catalogue lists separately stay two results, even when they
  share a title and author; the same book from two sources still merges.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from quill.core.library import internet_archive_books as ia
from quill.core.library import opds
from quill.core.library.model import Book
from quill.core.library.providers import dedupe_books


def _record(**fields: object) -> dict[str, object]:
    return {"identifier": "x", "title": "T", **fields}


@pytest.mark.parametrize("collection", ["opensource", "cdl", ["opensource", "community"]])
def test_an_unlicensed_upload_in_a_broad_collection_is_not_offered(collection: object) -> None:
    assert not ia.is_safe(_record(collection=collection))


def test_an_opensource_upload_with_a_real_licence_is_still_offered() -> None:
    record = _record(
        collection="opensource", licenseurl="https://creativecommons.org/licenses/by/4.0/"
    )
    assert ia.is_safe(record)


@pytest.mark.parametrize(
    "rights",
    [
        "This work is not in the public domain.",
        "Not public domain; all rights reserved.",
        "In copyright. Educational use only.",
    ],
)
def test_a_rights_statement_that_says_no_is_not_an_open_signal(rights: str) -> None:
    assert not ia.has_open_signal(_record(rights=rights, collection="gutenberg"))


def test_a_plain_public_domain_statement_is_still_open() -> None:
    assert ia.has_open_signal(_record(rights="Public domain in the USA."))


def _book(book_id: str, source: str, fmt: str) -> Book:
    return Book(
        book_id=book_id,
        title="Poems",
        authors=("Anon",),
        source=source,
        formats={"txt": fmt},
    )


def test_two_items_from_one_catalogue_are_not_merged() -> None:
    first = _book("opds:1", "opds", "https://a.example/1.txt")
    second = _book("opds:2", "opds", "https://a.example/2.txt")
    assert dedupe_books([first, second]) == [first, second]


def test_the_same_book_from_two_sources_still_merges() -> None:
    first = _book("gutenberg:1", "gutenberg", "https://g.example/1.txt")
    second = _book("archive:1", "archive", "https://ia.example/1.txt")
    merged = dedupe_books([first, second])
    assert len(merged) == 1


def test_opds_entries_without_an_id_do_not_share_one() -> None:
    atom = "http://www.w3.org/2005/Atom"

    def entry(href: str) -> ET.Element:
        node = ET.Element(f"{{{atom}}}entry")
        ET.SubElement(node, f"{{{atom}}}title").text = "Poems"
        ET.SubElement(
            node,
            f"{{{atom}}}link",
            rel="http://opds-spec.org/acquisition",
            href=href,
            type="application/epub+zip",
        )
        return node

    one = opds._entry_to_book(entry("/a.epub"), "https://lib.example/")
    two = opds._entry_to_book(entry("/b.epub"), "https://lib.example/")
    assert one is not None and two is not None
    assert one.book_id != two.book_id
