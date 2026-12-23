"""Scribe for Documents, for the whole QUILL family (docs/planning/scribe-for-documents-prd.md).

Pneuma Solutions' Scribe for Documents rebuilds inaccessible documents (scans,
badly made PDFs, pictures of text, Office files) into accessible HTML, Word,
tagged PDF, EPUB, MOBI, DAISY, MP3 and BRF. Each person signs in with their
own Scribe account and pays Scribe for their own pages; QUILL never takes
payment and never sees a Scribe password.

The package is wx-free and strict-typed:

* :mod:`.client` -- the REST API (one reviewed egress site, GATE-9).
* :mod:`.channel` -- the Phoenix document channel over a WebSocket.
* :mod:`.auth` -- OAuth 2.0 + PKCE on a loopback port, tokens in the vault.
* :mod:`.model` -- formats, stages, settings and the server's shapes.
* :mod:`.queue` -- the family queue: one document at a time, per Windows user.
* :mod:`.runner` -- one job, from upload to downloads.
* :mod:`.library` -- the local record of what was downloaded where.
* :mod:`.sentences` -- every sentence the person hears, and when.
* :mod:`.options` -- the family's shared Scribe options.

**The client ID.** QUILL is a public OAuth client (PKCE, no secret), so its
ID ships in the source: it identifies the app, it is not a credential.
Pneuma approved QUILL on 2026-11-21 and issued it, so Scribe is on in
release builds. A build with :data:`CLIENT_ID` empty says plainly that the
service is not available in it. A development build may set
``QUILL_SCRIBE_CLIENT_ID`` (and ``QUILL_SCRIBE_BASE_URL``) to try a test
server; release builds ignore both variables.
"""

from __future__ import annotations

import os

#: Pneuma's product name, said by every command, title and result (SCR-POL-1).
PRODUCT_NAME = "Scribe for Documents"

#: The two Scribe windows, named for where the documents are (Jeff, 2026-11-23:
#: "I do not mind two but they should be clearly named"). The account's library
#: is on Scribe's servers; the conversions are the jobs this computer is running.
DOCUMENTS_TITLE = "Documents in My Scribe Account"
CONVERSIONS_TITLE = "Conversions on This Computer"
#: The Scribe Status dialog (who is signed in, pages left, what is converting).
STATUS_TITLE = "Scribe Status"

#: The issued client ID (Pneuma, 2026-11-21). A public OAuth (PKCE) client ID, not a
#: secret, so secret scanners are told to allow it (gitleaks:allow).
CLIENT_ID = "ec9bd0194b2e5f518924993b4d37ad050690e30e3c46cd39000e75f17344ac2f"  # gitleaks:allow

#: The service. The channel is the same host over ``wss``.
BASE_URL = "https://scribeit.io"

#: Pneuma's own client library (github.com/PneumaSolutions/scribe-api-client,
#: ``scribe-client`` on PyPI and crates.io) is the reference this package is
#: written from, but QUILL does not depend on it and pins no version
#: (``client.py`` says why). These constants stand in for the pin, and
#: ``scripts/scribe_upstream.py`` (the weekly ``scribe-upstream.yml`` check)
#: compares them with what Pneuma has published.
#:
#: :data:`UPSTREAM_CLIENT_VERSION` is the newest Pneuma client release that
#: QUILL's model (formats, settings, endpoints, channel) has been **reviewed**
#: against. A newer tag or package than this opens the weekly issue.
#: :data:`UPSTREAM_REVIEWED_COMMIT` is that release's commit, so the issue
#: can list what came after it.
#:
#: :data:`UPSTREAM_IMPLEMENTED` is the newest release whose wire changes QUILL
#: actually **implements**. It trails the reviewed one: 0.5.0's
#: ``paper_size`` setting and 0.6.0's ``ebraille`` format,
#: ``braille_math_code`` setting and ``scribe-output-formats`` header are
#: reviewed but not built yet (gaps G1 to G4 of the 2026-12-23 study), and the
#: weekly issue says so.
#:
#: After reviewing a new release, raise the version and its commit; after
#: building what a release added, raise :data:`UPSTREAM_IMPLEMENTED`.
UPSTREAM_CLIENT_VERSION = "0.6.0"
UPSTREAM_REVIEWED = UPSTREAM_CLIENT_VERSION
UPSTREAM_REVIEWED_COMMIT = "576db82c5785f5989127a692bfa1af2bfadd86fa"
UPSTREAM_IMPLEMENTED = "0.4.1"

#: Where the person buys pages, manages retention and deletes the account.
LINKS: dict[str, str] = {
    "website": "https://scribeit.io",
    "terms": "https://scribeit.io/terms",
    "privacy": "https://scribeit.io/privacy",
    "manual": "https://manual.scribeit.io",
    "purchase": "https://scribeit.io/purchase",
}

#: Said when a command is chosen but the build has no client ID.
NOT_AVAILABLE_SENTENCE = (
    "Scribe for Documents is not available in this build of {app} yet. "
    "It will arrive in an update once Pneuma Solutions has approved {app}."
)


def client_id() -> str:
    """The issued client ID, or ``""`` when this build has none.

    A development build may name another in ``QUILL_SCRIBE_CLIENT_ID`` to
    test against a server (it wins there, so the override still works now
    that the issued ID ships); a release build ignores the variable.
    """
    from quill.core import paths

    if getattr(paths, "_DEV_BUILD", False):
        override = os.environ.get("QUILL_SCRIBE_CLIENT_ID", "").strip()
        if override:
            return override
    return CLIENT_ID


def base_url() -> str:
    """The service address; a development build may point at a test server."""
    from quill.core import paths

    if getattr(paths, "_DEV_BUILD", False):
        override = os.environ.get("QUILL_SCRIBE_BASE_URL", "").strip().rstrip("/")
        if override:
            return override
    return BASE_URL


def safe_mode_active() -> bool:
    """True in Safe Mode, which turns every Scribe command off (PRD 10.1.3)."""
    return os.environ.get("QUILL_SAFE_MODE") == "1"


def unavailable_reason(app_name: str = "QUILL") -> str:
    """Why Scribe cannot be used right now, or ``""`` when it can.

    Safe Mode first (the family's usual sentence), then a build with no
    client ID. Nothing is queued when this is not empty.
    """
    if safe_mode_active():
        return (
            f"{PRODUCT_NAME} is disabled in Safe Mode. Restart {app_name} without "
            "--safe-mode to use network features."
        )
    if not client_id():
        return NOT_AVAILABLE_SENTENCE.format(app=app_name)
    return ""


__all__ = [
    "BASE_URL",
    "CLIENT_ID",
    "CONVERSIONS_TITLE",
    "DOCUMENTS_TITLE",
    "LINKS",
    "NOT_AVAILABLE_SENTENCE",
    "PRODUCT_NAME",
    "STATUS_TITLE",
    "UPSTREAM_CLIENT_VERSION",
    "UPSTREAM_IMPLEMENTED",
    "UPSTREAM_REVIEWED",
    "UPSTREAM_REVIEWED_COMMIT",
    "base_url",
    "client_id",
    "safe_mode_active",
    "unavailable_reason",
]
