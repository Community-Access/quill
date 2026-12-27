"""Quill Radio's reviewed call site for Project Gutenberg's audiobook list.

Beside :mod:`quill.tools.network_egress_entries_radio` rather than inside it,
because that module is at its GATE-11 ceiling (extract, never rebaseline).
"""

from __future__ import annotations

RADIO_GUTENBERG_EGRESS: dict[str, str] = {
    "core/radio/gutenberg_shelf.py::_read_bounded": (
        "Single egress site for Project Gutenberg's audiobook shelf (Quill Radio "
        "4.0.0), two fixed addresses on www.gutenberg.org: (1) the catalogue "
        "file /cache/epub/feeds/pg_catalog.csv.gz (about 5.6 MB, the bulk feed "
        "Project Gutenberg publishes for this; its Sound rows are the "
        "audiobooks), fetched ONLY after explicit consent -- Download in the "
        "one-time launch question, Station > Refresh Audiobook List, or Enter on "
        "the Gutenberg branch's 'not downloaded yet' row -- never on a timer; "
        "and (2) one book's RDF record /cache/epub/<number>/pg<number>.rdf "
        "(about 17 KB), fetched when the listener opens that book in Browse "
        "Stations, to list its recordings, cached a month via "
        "core/radio/directory_cache.py. Sends nothing but the request and a "
        "descriptive User-Agent. Runs on the task manager or the browse "
        "worker, never the UI thread. HTTPS-only over a verified TLS context, "
        "bounded timeout and size, the task's cancel token checked between "
        "chunks. Disabled in Safe Mode (refuse_in_safe_mode; the launch "
        "question is not asked)."
    ),
}


__all__ = ["RADIO_GUTENBERG_EGRESS"]
