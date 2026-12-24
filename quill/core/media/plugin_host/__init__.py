"""QUILL Player's plugin host: VST3 effects in a process of their own (spike).

Phase 0 of ``winamp.md`` Part 5. Nothing here is wired into Player yet; the
switch that will route playback through it (``QUILL_PLAYER_PLUGIN_HOST=1``)
is off by default and read only by :func:`plugin_host_enabled`.

Two halves, kept apart on purpose:

* **The helper** (:mod:`quill.core.media.plugin_host.helper`) is a separate
  process, started with ``python -m quill.core.media.plugin_host.helper``.
  While a plugin chain is on it *is* the audio engine: it decodes, runs the
  chain in small blocks inside the WASAPI callback, and plays. It is the only
  module that imports Spotify's pedalboard, which is GPLv3; that import never
  happens in Player's process, and ``tests/unit/core/media/plugin_host``
  asserts that no other module in ``quill/`` imports it.
* **Everything else** here is Player-side, wx-free and strict-typed: the
  protocol (:mod:`.protocol`), the session that starts and watches the helper
  (:mod:`.session`), the router that falls back to libmpv when the helper dies
  (:mod:`.router`), the VST3 bundle resolver (:mod:`.bundle`), and the model the
  accessible parameter editor will be built on (:mod:`.params`,
  :mod:`.presets`).
"""

from __future__ import annotations

import os

#: The off-by-default switch. Read at call time so a test can flip it.
ENV_FLAG = "QUILL_PLAYER_PLUGIN_HOST"


def plugin_host_enabled() -> bool:
    """True only when the user (or a developer) has switched the host on."""
    return os.environ.get(ENV_FLAG, "").strip() == "1"


__all__ = ["ENV_FLAG", "plugin_host_enabled"]
