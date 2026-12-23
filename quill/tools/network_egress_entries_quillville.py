"""QuillVille's reviewed outbound call sites (``quillville-hub.md`` section 11).

QuillVille makes three outbound calls. Only the first is a new call site; the
other two reuse sites already reviewed in :mod:`quill.tools.network_egress_entries`:

1. The catalogue fetch, below.
2. The releases listing: ``core/updates.py::_fetch_release_json``, called once
   per check by ``core/quillville/fetch.py::fetch_releases_payload`` and shared
   by every row (never one API call per app). An app released from a
   repository of its own (Perspective Meetings) adds that repository's listing,
   once per check, through the same reader
   (``core/quillville/fetch.py::fetch_external_releases``); only
   ``Community-Access/<name>`` repositories can be named, and nothing about the
   person or this computer is sent.
3. The asset download: ``core/update_redirect.py::open_validating_redirects``,
   behind ``core/updates.py::download_release_asset``, with the asset's
   published SHA-256 required (``core/quillville/actions.py::install_app``).

QuillVille listens on nothing.
"""

from __future__ import annotations

QUILLVILLE_EGRESS: dict[str, str] = {
    "core/quillville/fetch.py::fetch_catalogue_bytes": (
        "QuillVille's app list: one plain HTTPS GET of "
        "community-access.github.io/quill/updates/quillville-catalog-v1.json, with no "
        "query string, no cookies and a generic 'QuillVille/1' User-Agent -- nothing "
        "about the person or this computer is sent. Made when the person presses "
        "Refresh, or by the background check only while Options > Check for Updates "
        "Automatically is on (on by default, every 12 hours, shown in Options). "
        "Verified TLS, the updater's HTTPS + trusted-host check, and read_capped. "
        "The reply is used only when its Ed25519 signature verifies against "
        "quill/core/feed-pub.key; anything else is refused and the cached or "
        "built-in list is kept. QUILL_QUILLVILLE_CATALOG_URL redirects it only in a "
        "development build (QUILL_DEV_BUILD=1). Not an AI or Quillin path, so Safe "
        "Mode leaves it as it leaves the update check."
    ),
}
