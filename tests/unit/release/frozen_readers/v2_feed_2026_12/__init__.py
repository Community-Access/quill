"""FROZEN -- the signed v2 feed reader every published Quill Weather build runs
(``quillville-release-feed/2``). QUILL Scan 1.1.1-1.2.0 share its version
order (``versioning.py``) and its offer policy (``policy.py``) but never read a feed.

Copied from tag ``quill-weather-v3.0.0-build.2``. ``git diff`` from that tag to
``quill-weather-v3.1.1-build.1``, ``quill-quillscan-v1.2.0-build.1`` and the main
branch of 2026-12-23 is empty
for ``versioning.py``, ``release_tags.py``, ``updater/feed.py`` and
``updater/policy.py``; ``updater/feed_fetch.py`` changed only in its cache and
sequence bookkeeping, not in what it accepts (``offers.py`` is its unchanged
offer half). ``feed-pub.key`` is the key those builds bundle.

Imports were made package-relative and nothing else changed. Installed copies
cannot be updated by us, so neither may this: if a feed today's publisher
writes stops passing these files, the publisher is what is wrong
(``docs/release/upgrade-path-contract.md``).
"""
