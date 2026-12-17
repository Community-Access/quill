"""QuillVille's core: the signed catalogue of every QUILL app, and what to do with it.

QuillVille is the family's own app (``quillville-hub.md``): one window that
knows every QUILL app, whether it is on this computer, whether it is running,
whether a newer version is out, and what changed. This package is everything
that window needs that is not a window. No ``wx``; strict-typed.

* :mod:`.catalog` -- the app entry and news item, strict validation, the merge
  of a verified remote catalogue over the built-in one, and the release gate.
* :mod:`.builtin` -- the built-in catalogue, generated from the release
  catalogue, the runtime and launcher tables and the authored descriptions.
* :mod:`.signature` -- canonical JSON, Ed25519 verification against the
  family's feed key, and the cache of the last verified catalogue.
* :mod:`.fetch` -- the catalogue fetch, the one shared releases listing, and
  each app's releases resolved from it.
* :mod:`.local` -- what is on this computer: the Uninstall keys, the shared
  runtime's registrations, portable folders, launchers and running apps.
* :mod:`.state` -- one state and one sentence per app.
* :mod:`.actions` -- install, update, repair, uninstall, open, Update All.
* :mod:`.finder` -- "What do you want to do?", answered offline.
* :mod:`.backup` -- Back Up and Restore Family Settings.
* :mod:`.health` -- Check the Family, as text for support.
* :mod:`.settings` -- QuillVille's own preferences.
"""

from __future__ import annotations
