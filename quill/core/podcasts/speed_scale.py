"""QUILL Cast's name for the family's playback speed scale.

The scale is decided in :mod:`quill.core.media.speed_scale`, shared by every
app in the family; this module keeps the names Cast has always imported, so no
Cast caller had to change when the scale became the family's. ``models_settings``
re-exports these in turn, for the same reason.

``SPEED_STEP`` is the fine step (0.05), the smallest step a Cast control offers
-- the Default speed spin control moves by it. How far Speed Up and Speed Down
move is the family's Speed Steps choice (:mod:`quill.core.media.speed_prefs`).

wx-free.
"""

from __future__ import annotations

from quill.core.media.speed_scale import FINE_STEP as SPEED_STEP
from quill.core.media.speed_scale import SPEED_MAX as SPEED_MAX
from quill.core.media.speed_scale import SPEED_MIN as SPEED_MIN
from quill.core.media.speed_scale import clamp_speed as clamp_speed
from quill.core.media.speed_scale import speed_label as speed_label

__all__ = ["SPEED_MAX", "SPEED_MIN", "SPEED_STEP", "clamp_speed", "speed_label"]
