"""The "opens and reads" table, on files of our own (Scribe test plan, priority 1).

``test_scribe_opens_and_reads.py`` runs :data:`RECEIVERS` over every file in a
folder Pneuma's corpus or a live run made, and skips when there is none. That
leaves GitHub CI with nothing: the table is only run on a computer that has the
folder. This runs the same table, with the same readers, on one file of every
format Scribe returns that we made ourselves, so a receiving app that stops
opening or reading a format fails the build.

Nothing here comes from Pneuma's corpus or from Scribe. HTML, the offline
page, EPUB, BRF and DAISY are written by ``own_fixtures`` in the shapes
Scribe's output has (F1 to F6); Word, the PDF and the Kindle book are our own
CC0 documents in ``tests/corpus/scribe_live``; the MP3 is the public-domain
sample in ``tests/corpus/audio``.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path

import pytest

from quill.core.scribe.model import FORMAT_IDS
from tests.unit.core.scribe import own_fixtures as own
from tests.unit.core.scribe.test_scribe_opens_and_reads import RECEIVERS, Reader

_CORPUS = Path(__file__).resolve().parents[3] / "corpus"


def _copy(source: Path) -> Callable[[Path], Path]:
    def make(path: Path) -> Path:
        shutil.copyfile(source, path)
        return path

    return make


#: format -> (file name, how to make it).
_MAKERS: dict[str, tuple[str, Callable[[Path], Path]]] = {
    "html": ("Garden.html", own.accessible_html),
    "offline_html": ("Garden-offline.html", own.offline_page),
    "docx": ("Garden.docx", _copy(_CORPUS / "scribe_live" / "q01-structured.docx")),
    "pdf": ("Garden.pdf", _copy(_CORPUS / "scribe_live" / "q02-structured.pdf")),
    "epub": ("Garden.epub", own.epub2_language_c),
    "mobi": ("Garden.mobi", _copy(_CORPUS / "scribe_live" / "q23-story.mobi")),
    "brf": ("Garden.brf", own.brf_with_quirks),
    "mp3": ("Garden.mp3", _copy(_CORPUS / "audio" / "chaptered-sample.mp3")),
    "daisy": ("Garden-daisy3.zip", own.daisy3_zip),
}


def _cases() -> list[object]:
    return [
        pytest.param(format_id, app, reader, id=f"{format_id}-{app}")
        for format_id, receivers in RECEIVERS.items()
        for app, reader in receivers
    ]


def test_every_format_has_a_file_of_our_own() -> None:
    assert set(_MAKERS) == set(FORMAT_IDS) == set(RECEIVERS)
    for name, _make in _MAKERS.values():
        assert name  # a format with no file would be a row with nothing to open


@pytest.mark.parametrize(("format_id", "app", "reader"), _cases())
def test_our_own_file_opens_and_reads_where_it_is_received(
    format_id: str,
    app: str,
    reader: Reader,
    tmp_path: Path,
    record_property: Callable[[str, object], None],
) -> None:
    record_property("scribe_app", app)
    record_property("scribe_format", format_id)
    name, make = _MAKERS[format_id]
    folder = tmp_path / "files"
    folder.mkdir()
    reader(make(folder / name), tmp_path)
