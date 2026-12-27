"""Ghost publishing: a Ghost site's Admin API, a provider in QUILL's registry.

Ghost (https://ghost.org) gives each integration an Admin API key, ``id:secret``.
:mod:`quill.core.ghost.api` is the HTTP half and its one egress site, and signs a
five-minute token with the key for every request (HS256 with the standard
library's ``hmac``); :mod:`quill.core.ghost.provider` is the
``PublishingProviderClient`` the registry holds; and
:mod:`quill.core.ghost.account` signs in and out, keeping only the key in the
publishing secret store (Credential Manager, or DPAPI where that is missing).

No ``wx``. The windows and commands are ``quill/ui/ghost_*.py``, which QUILL and
QUILL Lite both reach.
"""
