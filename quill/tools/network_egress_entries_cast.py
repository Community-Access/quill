"""QUILL Cast's reviewed outbound call sites for an episode's extras.

Split from :mod:`quill.tools.network_egress_entries` under GATE-11 -- extract,
never rebaseline -- on 2026-11-01, when Cast's pictures (codex.md 10B.5) gave
Cast a second fetch of something an episode merely points at. Both are one
file, fetched once, only when the person opens or asks about it: the
transcript, and a picture for the AI to describe. Feeds and downloads stay in
the main table.
"""

from __future__ import annotations

CAST_EXTRAS_EGRESS: dict[str, str] = {
    "core/podcasts/feed_repair_sources.py::_episode_starts": (
        "Feed Repair's one new request: it opens a candidate feed's newest "
        "episode (at most two per candidate, at most eight candidates) and "
        "reads only its first kilobyte, through the same checked episode "
        "connection Cast's downloads use (feed_auth.urlopen_auth_safe with "
        "enclosure=True: public addresses only, every redirect checked). It "
        "runs only when a feed has failed permanently, or when the listener "
        "asks Cast to find a show's new address, so a feed whose episodes are "
        "dead is never offered as the repair. The same read, at most once a "
        "day per followed feed after a refresh, opens that feed's own newest "
        "episode (and the second only if the first does not start), so a feed "
        "whose episodes are all gone is noticed (podcastfix.md item 5); never "
        "for a private feed, never in Safe Mode. A private feed's address is "
        "never sent to a directory, and this request carries no credentials."
    ),
    "core/podcasts/transcripts.py::_fetch_transcript_bytes": (
        "Single egress site for podcast transcripts: fetches one episode's "
        "Podcasting 2.0 transcript file (VTT/SRT/JSON, parsed locally, no "
        "further network activity) and caches the parsed text so reopening "
        "never re-fetches. Reached only when the user opens the transcript "
        "view for an episode that has a transcript_url. HTTPS-only over a "
        "verified TLS context with a bounded timeout and response size. "
        "Disabled in Safe Mode via refuse_in_safe_mode."
    ),
    "core/podcasts/picture_fetch.py::_fetch_picture_bytes": (
        "Single egress site for QUILL Cast's pictures (codex.md 10B.5): fetches "
        "one image whose address Cast already holds -- a podcast's or episode's "
        "artwork_url, or an <img> in the show notes -- only when the user runs "
        "Ask About an Image (Ctrl+Alt+F5) and chooses that picture. Never in the "
        "background and never cached to disk; the bytes are fitted locally by "
        "picture_prep and then go only to the AI connection the user chose. "
        "HTTPS or HTTP only over a verified TLS context, a bounded timeout and a "
        "20 MB cap. Refused in Safe Mode."
    ),
}

# The shared download helper (family #3846) is merged here to keep the main
# table under its GATE-11 budget.
from quill.tools.network_egress_entries_download import DOWNLOAD_EGRESS  # noqa: E402

CAST_EXTRAS_EGRESS = {**CAST_EXTRAS_EGRESS, **DOWNLOAD_EGRESS}
