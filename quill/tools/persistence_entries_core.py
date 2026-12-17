"""Reviewed persistence sites in shared quill/core helpers.

Split from :mod:`quill.tools.persistence_audit` under GATE-11 (extract, never
rebaseline).
"""

from __future__ import annotations

CORE_ENTRIES: dict[str, str] = {
    # Take a word back out of the dictionary scope it was added to (undo of Add to
    # Dictionary): the same file and lock add_word_to_scope writes.
    "core/spell_dictionaries.py::remove_word_from_scope": "content",
    # Read strictly, change, write atomically: the shared read-modify-write helper.
    "core/storage.py::update_json_atomic": "content",
    # Data Folder move: copies the user's own files verbatim to the new location
    # (and writes the move-in-progress manifest there) before the switch (#4404).
    "core/data_location_copy.py::copy_into": "content",
    # The update feed cache pair (signed list + signature) and its pending journal,
    # written under _remember's lock. Re-verified on read; losing it costs one
    # offline answer, the same class as feed_fetch._remember.
    "core/updater/feed_fetch.py::_save_pair": "cache",
}
