"""Audiobookshelf: the listener's own audiobook and podcast server.

Audiobookshelf (https://www.audiobookshelf.org) is self-hosted: the address
is whatever the listener typed, at home on the LAN or out on the internet
behind a reverse proxy or Tailscale. This package is the shared, wx-free half
-- the address rules, the HTTP client, the model, the saved servers, and the
progress sync -- so Quill Radio uses it today and Quill Player can later.

Modules:

* :mod:`.address` -- what an address is, and whether plain http is allowed.
* :mod:`.client` -- every request to a server (one reviewed egress site).
* :mod:`.models` and :mod:`.parse` -- the API's JSON as plain records.
* :mod:`.servers` -- the saved servers; their tokens live in Windows'
  credential store, never in a settings file.
* :mod:`.progress` -- listening position back to the server, with a queue.
* :mod:`.wording` -- every sentence the apps say about any of it.
"""
