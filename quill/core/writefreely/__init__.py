"""WriteFreely publishing: a provider in QUILL's publishing registry.

WriteFreely (and Write.as, which runs it) takes Markdown posts through the
Write.as API. :mod:`quill.core.writefreely.api` is the HTTP half and its one
egress site; :mod:`quill.core.writefreely.provider` is the
``PublishingProviderClient`` the registry in
:mod:`quill.core.publishing_clients` holds; :mod:`quill.core.writefreely.account`
signs in and out, keeping only the access token -- never the password -- in the
publishing secret store (Credential Manager, or DPAPI where that is missing).

No ``wx`` here. The windows and commands are ``quill/ui/writefreely_*.py``,
which QUILL and QUILL Lite both reach.
"""
