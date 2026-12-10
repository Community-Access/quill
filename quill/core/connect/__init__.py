"""Perspective Connect jobs, for the QUILL family (docs/design/perspective-connect.md).

Perspective Connect lets a person, or an AI agent working for them, send a
*job* -- one or more files with a title and instructions -- to an app the
person signed in to. The app claims the job, downloads the files, does the
work, uploads a result file and completes (or fails) the job.

The package is wx-free and strict-typed:

* :mod:`.client` -- the REST API (one reviewed egress site, GATE-9).
* :mod:`.auth` -- OAuth 2.1 + PKCE on a loopback port, tokens in the vault.
* :mod:`.model` -- workspaces, plans, jobs and their files, read defensively.
* :mod:`.device` -- the stable per-install device ID and a recognisable name.
* :mod:`.errors` -- every failure as a coded error with a plain sentence.

**Which app.** Jobs are addressed to an app by its OAuth client ID, so the
shared package never hard-codes one: each app passes a :class:`ConnectApp`
(client ID, the name it shows, its redirect port). QUILL Scan's is
:data:`QUILL_SCAN`. A public OAuth (PKCE) client ID identifies the app; it is
not a secret. A development build may set ``QUILL_CONNECT_CLIENT_ID`` (and
``QUILL_CONNECT_BASE_URL``) to try another registration or a test server;
release builds ignore both, as they ignore ``QUILL_DATA_DIR``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

#: The service's own name, said wherever the person hears about it.
PRODUCT_NAME = "Perspective Connect"

#: The service. Every API path, the token endpoint and the resource hang off it.
BASE_URL = "https://perspectiveconnect.com"

#: OAuth endpoints, relative to the base URL (the jobs guide, section 1).
AUTHORIZE_PATH = "/oauth/authorize"
TOKEN_PATH = "/api/oauth/token"
REVOKE_PATH = "/api/oauth/revoke"

#: Both scopes are required: only an app with write access can receive jobs.
SCOPE = "read write"

#: The loopback redirects registered for QUILL Scan (2026-12-09): Connect
#: matches a redirect exactly, port included, so every port Scan may listen on
#: is registered, and the listener tries them in this order when one is busy.
REDIRECT_PORTS = (49218, 49219, 49220, 49221, 49222)
REDIRECT_PORT = REDIRECT_PORTS[0]
CALLBACK_PATH = "/callback"

#: QUILL Scan's Perspective Connect client ID, issued by Connect when the app
#: was registered on 2026-12-09 (client_name "QUILL Scan", the five redirects
#: above, no client secret). Connect only accepts IDs it issued, so this is the
#: one every copy ships; register again only for a new app. It identifies the
#: app and is not a credential.
CLIENT_ID = "00df9823-1caf-4acf-8f81-eef931a0d2b5"


@dataclass(frozen=True, slots=True)
class ConnectApp:
    """One family app as Perspective Connect knows it.

    *client_id* is what jobs are addressed to; *display_name* is how the app
    names itself (registration's ``client_name``, the browser page, the
    device name); *redirect_ports* and *callback_path* make the loopback
    redirect URIs that were registered for it (:meth:`redirect_uris`).
    """

    client_id: str
    display_name: str
    redirect_ports: tuple[int, ...] = REDIRECT_PORTS
    callback_path: str = CALLBACK_PATH

    @property
    def redirect_port(self) -> int:
        """The first registered port, the one tried first."""
        return self.redirect_ports[0]

    @property
    def redirect_uri(self) -> str:
        return f"http://127.0.0.1:{self.redirect_port}{self.callback_path}"

    def redirect_uris(self) -> tuple[str, ...]:
        """Every redirect URI to register for this app, in the order they are tried."""
        return tuple(f"http://127.0.0.1:{port}{self.callback_path}" for port in self.redirect_ports)

    def effective_client_id(self) -> str:
        """The client ID to use: a dev build's override, else :attr:`client_id`."""
        from quill.core import paths

        if getattr(paths, "_DEV_BUILD", False):
            override = os.environ.get("QUILL_CONNECT_CLIENT_ID", "").strip()
            if override:
                return override
        return self.client_id.strip()


#: QUILL Scan, the first app in the family to take Perspective Connect jobs.
QUILL_SCAN = ConnectApp(client_id=CLIENT_ID, display_name="QUILL Scan")


def base_url() -> str:
    """The service address; a development build may point at a test server."""
    from quill.core import paths

    if getattr(paths, "_DEV_BUILD", False):
        override = os.environ.get("QUILL_CONNECT_BASE_URL", "").strip().rstrip("/")
        if override:
            return override
    return BASE_URL


def resource_for(base: str) -> str:
    """The OAuth ``resource`` indicator: the API under *base* (RFC 8707)."""
    return f"{base.rstrip('/')}/api"


def safe_mode_active() -> bool:
    """True in Safe Mode, which turns every network feature off."""
    return os.environ.get("QUILL_SAFE_MODE") == "1"


__all__ = [
    "AUTHORIZE_PATH",
    "BASE_URL",
    "CALLBACK_PATH",
    "CLIENT_ID",
    "PRODUCT_NAME",
    "QUILL_SCAN",
    "REDIRECT_PORT",
    "REVOKE_PATH",
    "SCOPE",
    "TOKEN_PATH",
    "ConnectApp",
    "base_url",
    "resource_for",
    "safe_mode_active",
]
