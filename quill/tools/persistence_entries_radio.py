"""Quill Radio's reviewed persistence sites for things the listener wrote.

Split from :mod:`quill.tools.persistence_audit` under GATE-11 -- extract, never
rebaseline -- when a per-favourite system-wide key (xradio2 4.9) needed one more
entry. The seam is real: these are the small maps a listener fills in by hand
on a station (a note, their own tags, a key), every one keyed by a station's
stable key and every one ``content`` for the same reason, which is the review.
"""

from __future__ import annotations

RADIO_LISTENER_ENTRIES: dict[str, str] = {
    # The last Spotify sign-in attempt's steps, for Show Diagnostics in Quill
    # Radio and QUILL Cast: disposable, rewritten on every attempt, no secret.
    "core/spotify/diagnostics.py::_save": "cache",
    # A line the listener wrote themselves about a station or a podcast. Their
    # own words, so it is content rather than configuration: additive and
    # self-describing (a flat key -> text map), with no defaults that could
    # change meaning under it, and nothing to migrate. Losing it would lose
    # something somebody made, which is why it is written atomically -- but
    # not something the versioned-delta contract helps with.
    "core/radio/item_notes.py::set_note": "content",
    # Your own tags on stations that are not favorites; additive, self-describing.
    "core/radio/station_tags.py::save_tag_store": "content",
    # The system-wide key the listener gave a favourite (xradio2 4.9): their
    # own choice, a flat favourite-key -> chord map, additive and
    # self-describing with nothing to migrate; an unreadable file is no keys.
    "core/radio/favorite_hotkeys.py::save_hotkeys": "content",
    # Cast public collection metadata, private membership/queue, and reviewed sync.
    "core/podcasts/followed_collections.py::_refresh_locked": "cache",
    "core/podcasts/followed_collections.py::_save_registry": "content",
    "core/podcasts/public_collection_library.py::_commit": "content",
    "core/podcasts/public_collection_queue.py::_commit": "content",
    "core/podcasts/followed_collections.py::_remember_attempt": "cache",
    "core/podcasts/collection_review.py::mark_reviewed": "content",
    "core/sync/cast_collection_device.py::claim_device_identity": "content",
    "core/sync/cast_collection_merge.py::publish": "content",
    "core/radio/followed_playlists.py::_refresh_locked": "cache",
    # The Audiobookshelf servers the listener connected (<data>/audiobookshelf/
    # servers.json, shared by Quill Radio and Quill Player): name, address,
    # user name, the certificate they chose to trust. Their own list, written
    # atomically through write_json_atomic; additive and self-describing, an
    # unreadable file is no servers. Never a token: sign-ins live in Windows'
    # credential store (servers.py _save_secret), not in this file.
    "core/audiobookshelf/servers.py::_write": "content",
    # Places waiting to be sent to an Audiobookshelf server that did not answer
    # (<data>/audiobookshelf/pending_progress.json), written atomically. A retry
    # queue: each entry is sent, or dropped when the server already holds a
    # newer place; lost, the server keeps the last place it was sent.
    "core/audiobookshelf/progress.py::_write": "cache",
    # Public Project Gutenberg catalogue in machine_local_dir()/
    # radio-gutenberg-shelf.json; an atomic snapshot of downloadable book
    # metadata, never a listener's work, credentials or settings. Losing it
    # costs an offline list until a successful explicit refresh.
    "core/radio/gutenberg_shelf.py::save": "cache",
    # machine_local_dir()/radio-gutenberg-shelf-prompt.json records the
    # listener's Not now (one boolean and a timestamp). An unreadable or
    # absent marker permits the next explicit question, never a download.
    "core/radio/gutenberg_shelf.py::remember_declined": "marker",
    # Not something the listener wrote, but it lives here beside the other
    # radio entries: the song changes a recording heard, kept beside it
    # (<recording>.songs.json) for Split into Songs. Version-stamped, and an
    # unknown version or an unreadable file is simply "no song changes"; losing
    # it costs only the chance to split that recording later, never the audio.
    "core/radio/recording_song_log.py::save_song_log": "cache",
    # Cast's clips (<data>/podcast-clips.json): the start and end the listener
    # marked in an episode. Version-stamped; an unreadable file is "no clips".
    # Full snapshots and schedule-only edits write the same shared library.
    "core/podcasts/library_transaction.py::save": "content",
    "core/podcasts/library_transaction.py::write": "content",
    "core/podcasts/clips.py::save": "content",
    # Cast View > Arrange > Export Layout: one named layout to a file the user picks.
    "ui/podcasts/arrange_layout_dialog.py::run_layout": "export",
    # The NOAA Weather Radio directory (machine-local wxindex-cache): refetched
    # when stale and backed by the bundled snapshot, so losing it costs a fetch.
    "core/radio/wxindex.py::_write_cache": "cache",
    # Radio 4.0 listener-made lists. Live moments (<data>/live_moments.json) are
    # the start and end the listener marked in a stream; pinned playback is the
    # named slots (and optional global keys) they pinned; receiver presets are
    # the named frequencies they saved per remote receiver. All three are their
    # own marks, written atomically as flat lists with no defaults to migrate,
    # and an unreadable file is simply "none".
    "core/live_moment.py::save_live_moment": "content",
    "core/pinned_playback.py::save_pinned_slots": "content",
    "core/radio/receiver_presets.py::save_preset": "content",
    # Explicit public-only sync: versioned records with tombstones, and local device identity.
    "core/sync/radio_library_merge.py::publish": "content",
    "core/sync/radio_library_local.py::apply_local": "content",
    "core/sync/radio_library_local.py::claim_device_identity": "content",
    "core/radio/saved_receivers.py::save_saved_receivers": "content",
    # Remote-receiver consent (<data>/radio_receiver_consent.json): the receivers
    # the listener ticked "Remember my choice" for, as a flat sorted list of
    # identities. Default is to ask, so an unreadable file means "ask again".
    "core/radio/receiver_dial.py::remember_consent": "content",
    "core/radio/receiver_dial.py::forget_consent": "content",
    # Saved receiver directory: the receivers the listener saved, "version": 1
    # stamped, public origins only (no secrets), written atomically; an
    # unreadable file reads as an empty directory.
    "core/radio/receiver_directory_store.py::save_receiver_directory": "content",
}

__all__ = ["RADIO_LISTENER_ENTRIES"]
