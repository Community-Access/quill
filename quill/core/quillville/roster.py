"""Which apps QuillVille may offer: the owner's roster.

Owner decision (Jeff, 2026-12-23): "QuillVille should only offer Perspective
Meetings and Weather initially." The others are added back one at a time,
after he has tested each in QuillVille.

An app not in :data:`OFFERED` is dark on QuillVille's street and says "held by
its owner" (:func:`quill.core.quillville.signs.read_signs`), exactly as
``wave="held"`` in :mod:`quill.core.release_catalog` does. It is a separate
lever because ``wave="held"`` reaches past QuillVille: it turns off the app's
release channels and updater profile (``channels_enabled``), and the feed
tools (``publish_release``, the release-feeds and promotion workflows) refuse
a held app. The roster changes only ``signs.json`` and the published
catalogue, so every app keeps its own update feed and Check for Updates.

Being on the roster lights nothing by itself: the app still needs every sign.

**To offer the next app**, add one line -- its key, e.g. ``"radio",`` -- and
run ``python scripts/build_quillville_catalog.py``.

wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Collection

__all__ = ["OFFERED", "is_held"]

#: The apps QuillVille may offer, by release-catalogue key.
OFFERED: frozenset[str] = frozenset({
    "perspectivemeetings",
    "weather",
})


def is_held(key: str, wave: str, roster: Collection[str] | None = None) -> bool:
    """Whether its owner keeps *key*'s house dark: ``wave="held"``, or not offered.

    *roster* defaults to :data:`OFFERED`; a test passes its own.
    """
    return wave == "held" or key not in (OFFERED if roster is None else roster)
