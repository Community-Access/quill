"""GATE-9 entries for Perspective Connect app jobs (quill/core/connect), kept
apart under GATE-11 like the other feature tables. Merged into
``_REVIEWED_EGRESS``.
"""

from __future__ import annotations

CONNECT_EGRESS: dict[str, str] = {
    "core/connect/client.py::_open": (
        "Perspective Connect app jobs (docs/design/perspective-connect.md), the one call site "
        "for every Perspective Connect request: whoami and the workspace plan, the list of "
        "jobs waiting for this app, one job, claim, complete, fail and release, downloading a "
        "claimed job's input files from their signed downloadUrl (sent WITHOUT the bearer "
        "token, as the service requires), and uploading the result (reserve with POST "
        "/api/attachments, the bytes to /content with the token or to the signed uploadUrl "
        "with only its uploadHeaders and no token, then complete). Nothing runs without the "
        "person having signed in through their own browser with the app's client ID, and "
        "the app checks for jobs only when the person has turned Perspective Connect on; "
        "refused in Safe Mode by the callers. HTTPS only (loopback http for tests), verified "
        "TLS, redirects never followed with the bearer token. Logs methods, paths (IDs), "
        "status codes and byte counts only; never tokens, signed-link queries, bodies or "
        "file contents. The OAuth token exchange, refresh and revoke reuse the reviewed "
        "core/ai/oauth_poster.py::_real_opener site."
    ),
}
