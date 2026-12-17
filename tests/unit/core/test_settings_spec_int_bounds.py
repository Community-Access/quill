"""Every int setting carries both bounds, and its default fits them (#3094).

The Settings dialog calls ``wx.SpinCtrl.SetRange`` only when a spec has both
``minimum`` and ``maximum``. Without them the control keeps wx's default 0..100
range and clamps the current value into it, so opening a tab and pressing OK
rewrote ``multi_press_window_ms`` 400 -> 100, the restore-point limit 200 MB
-> 100 MB and the voice-conversation timers to 100 ms -- a tenth-of-a-second
silence window ends every utterance at once.
"""

from __future__ import annotations

import pytest

from quill.core.settings import Settings
from quill.core.settings_specs import SETTING_SPECS

_INT_SPECS = [spec for spec in SETTING_SPECS if spec.kind == "int"]


@pytest.mark.parametrize("spec", _INT_SPECS, ids=lambda spec: spec.key)
def test_every_int_setting_has_both_bounds_around_its_default(spec) -> None:
    assert spec.minimum is not None and spec.maximum is not None, (
        f"{spec.key} has no full range, so its spin box is 0..100 and OK clamps it"
    )
    default = getattr(Settings(), spec.key)
    assert spec.minimum <= default <= spec.maximum


@pytest.mark.parametrize(
    "key",
    ["restore_points_max_mb", "recovery_keep_days", "multi_press_window_ms"],
)
def test_the_dialog_range_is_the_range_the_loader_keeps(key: str) -> None:
    # A value the loader accepts must survive the dialog untouched, and one the
    # dialog offers must survive a reload: both ends of each range round-trip.
    spec = next(spec for spec in SETTING_SPECS if spec.key == key)
    for edge in (int(spec.minimum), int(spec.maximum)):
        assert getattr(Settings.from_dict({key: edge}), key) == edge
    assert getattr(Settings.from_dict({key: int(spec.maximum) + 1}), key) != spec.maximum + 1


@pytest.mark.parametrize(
    "key",
    [
        "voice_conversation_silence_ms",
        "voice_conversation_review_ms",
        "voice_conversation_followup_ms",
        "voice_conversation_thinking_ms",
    ],
)
def test_voice_timers_keep_zero_and_their_defaults(key: str) -> None:
    # 0 is documented for each (engine default / act at once / off), so it must
    # be reachable from the spin box.
    spec = next(spec for spec in SETTING_SPECS if spec.key == key)
    assert spec.minimum == 0
    assert getattr(Settings(), key) <= spec.maximum
