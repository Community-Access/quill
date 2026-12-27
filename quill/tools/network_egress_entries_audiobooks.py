"""The reviewed outbound call site for the audiobook collections.

Its own module so the main table stays under its GATE-11 budget; merged into
:data:`quill.tools.network_egress_entries_cast.CAST_EXTRAS_EGRESS`, because
Quill Cast and Quill Radio both offer the command.
"""

from __future__ import annotations

AUDIOBOOK_COLLECTIONS_EGRESS: dict[str, str] = {
    "core/podcasts/audiobook_collections.py::_fetch": (
        "Single egress site for the audiobook collections: one HTTPS GET of "
        "https://quillforall.org/collections/audiobooks/index.json, or of one "
        "collection's OPML file beside it, static files on QUILL's own GitHub "
        "Pages site (built by scripts/build_audiobook_collections.py). Any other "
        "address is refused before a request is made. Nothing about the "
        "listener is sent -- no query, no identifier, no cookie, only the "
        "User-Agent. Reached only when the user runs Add an Audiobook "
        "Collection in Quill Cast or Quill Radio. Verified TLS, no redirect "
        "away from https (no_downgrade_urlopen), a bounded timeout and a "
        "capped response. The last good copy is kept in the machine-local "
        "cache and used when the site cannot be reached. The books' own feeds "
        "(librivox.org/rss) are fetched later, only by the ordinary podcast "
        "refresh. Disabled in Safe Mode via "
        "audiobook_collections.refuse_in_safe_mode."
    ),
}
