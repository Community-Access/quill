"""GATE-9 entries for the Quillin host's 'net' capability, kept apart under
GATE-11 like the other feature tables. Merged into ``_REVIEWED_EGRESS``.
"""

from __future__ import annotations

QUILLIN_EGRESS: dict[str, str] = {
    "ui/main_frame_quillins_host.py::fetch": (
        "Quillin host 'net' capability bridge. A Quillin can only reach this "
        "method when its manifest declares the default-deny 'net' capability AND "
        "the user grants explicit per-action consent at the runtime consent gate "
        "(_EditorHostServices reaches fetch only after the host's capability + "
        "consent check passes); there is no silent path."
    ),
    "core/quillins/fetch_guard.py::_pinned_socket": (
        "The socket under that same Quillin fetch, and nothing else: no other caller. "
        "It is not a new destination. It connects to the one address vetted_address() "
        "already resolved and allow-checked for the URL the Quillin asked for (refused "
        "if private, loopback for https, link-local, reserved, unspecified or "
        "unresolved), so a second DNS answer cannot move the request to an internal "
        "host between check and connect (DNS rebinding, #4715 E2-18). TLS is still "
        "verified against the URL's host name (quill.core.net's context), with the "
        "fetch's timeout. Consent basis is the fetch entry above: the manifest's "
        "default-deny 'net' capability plus per-action user consent; Safe Mode "
        "disables Quillin contributions, so it never runs there."
    ),
}
