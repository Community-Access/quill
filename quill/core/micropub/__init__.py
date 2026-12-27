"""Micropub publishing: Micro.blog and any IndieWeb site, a provider in QUILL's registry.

Micropub is a W3C Recommendation (https://www.w3.org/TR/micropub/): a site
names its Micropub endpoint in an HTTP ``Link`` header or an HTML
``<link rel="micropub">``, and a client holding a token posts to it.
:mod:`quill.core.micropub.api` is the HTTP half and its one egress site;
:mod:`quill.core.micropub.indieauth` builds the browser sign-in (IndieAuth with
PKCE and a one-time loopback redirect); :mod:`quill.core.micropub.provider` is
the ``PublishingProviderClient`` the registry holds; and
:mod:`quill.core.micropub.account` signs in and out, keeping only the token in
the publishing secret store (Credential Manager, or DPAPI where that is missing).

No ``wx``. The windows and commands are ``quill/ui/micropub_*.py``, which QUILL
and QUILL Lite both reach.
"""
