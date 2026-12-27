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
    "core/podcasts/stream_address.py::final_address": (
        "Follows one public episode's redirect chain when the player could not "
        "open it: libmpv and the FFmpeg relay stop after 8 redirects, Cast's "
        "episode connection follows 15. Reached only after a streamed episode "
        "the listener chose to play has failed to open (and the playback-cache "
        "recovery had nothing), once per address. Reads one kilobyte through "
        "the same checked episode connection Cast's downloads use "
        "(feed_auth.urlopen_auth_safe with enclosure=True: public addresses "
        "only, every redirect checked) and hands the player the final address. "
        "The episode's own host would be contacted by the player anyway. Never "
        "for a show with a saved sign-in or an address with one in it, and it "
        "carries no credentials."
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

# The Cast field check (podcastfix.md item 9): a maintainer's release tool,
# never imported by the app, run by hand on a library kept outside the repo.
CAST_EXTRAS_EGRESS["tools/podcast_field_check.py::_live_open_episode"] = (
    "Dev-only maintainer tool (python -m quill.tools.podcast_field_check), a step "
    "in Cast's release checklist and never a CI gate; the shipped app never "
    "imports it. For each feed in an OPML file the maintainer names, it opens "
    "the newest episode through the same checked episode connection Cast's "
    "downloads use (feed_auth.urlopen_auth_safe with enclosure=True: public "
    "addresses only, every redirect checked) with a Range header for the first "
    "4 KB, so no episode is downloaded. No credentials are sent. Its other "
    "requests go through Cast's own reviewed sites (the feed reader, the OPML "
    "import check, Feed Repair -- never for a private feed -- and, with "
    "--extras, the chapters, transcript and picture fetches)."
)

#: Subprocess egress the AST scan cannot see (merged into _NON_AST_EGRESS).
CAST_FIELD_CHECK_SUBPROCESS_EGRESS: dict[str, str] = {
    "tools/podcast_field_check.py::_live_curl": (
        "Dev-only maintainer tool, the same field check: when Cast's own code "
        "fails on a feed or an episode, curl (found with shutil.which, never "
        "downloaded) reads the same public address as a referee -- argv through "
        "safe_subprocess, no shell, a Range header, output discarded. An address "
        "carrying a user name or password is never handed to it."
    ),
    "tools/podcast_field_check_stream.py::ffmpeg_decode": (
        "Dev-only maintainer tool, the field check's --stream option: ffmpeg "
        "(already on the machine, never downloaded) decodes three seconds of an "
        "episode's public address with the Sound Enhancements relay's input "
        "flags, to a null output, through safe_subprocess with argv."
    ),
    "tools/podcast_field_check_stream.py::libmpv_open": (
        "Dev-only maintainer tool, the field check's --stream option: the libmpv "
        "the player already uses loads an episode's public address with Cast's "
        "own options, audio switched off, until it reports the file loaded; "
        "nothing is played or kept. ffprobe is asked for the duration through "
        "the player's own probe_source_duration_ms."
    ),
}

# The shared download helper (family #3846) is merged here to keep the main
# table under its GATE-11 budget.
from quill.tools.network_egress_entries_download import DOWNLOAD_EGRESS  # noqa: E402

CAST_EXTRAS_EGRESS = {**CAST_EXTRAS_EGRESS, **DOWNLOAD_EGRESS}

# Add an Audiobook Collection (Cast and Radio), in its own module for the same reason.
from quill.tools.network_egress_entries_audiobooks import (  # noqa: E402
    AUDIOBOOK_COLLECTIONS_EGRESS,
)

CAST_EXTRAS_EGRESS = {**CAST_EXTRAS_EGRESS, **AUDIOBOOK_COLLECTIONS_EGRESS}
