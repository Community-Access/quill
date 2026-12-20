"""Issue #4697 row 13: hand-edited timeouts persist only finite supported values.

``quill_key_timeout_seconds: NaN`` slipped past both comparisons and was kept;
``console_python_timeout: 1e999`` (infinity) raised ``OverflowError`` out of
``Settings.from_dict``, and ``-5`` was accepted although the setting's own
spec allows 5 to 300 seconds.
"""

from __future__ import annotations

import json
import math

import pytest

from quill.core.settings import Settings


def _load(text: str) -> Settings:
    return Settings.from_dict(json.loads(text))  # json reads NaN / Infinity / 1e999


@pytest.mark.parametrize("raw", ["NaN", "Infinity", "-Infinity", "1e999", '"soon"', "null"])
def test_quill_key_timeout_falls_back_for_non_finite_or_junk(raw: str) -> None:
    settings = _load(f'{{"quill_key_timeout_seconds": {raw}}}')
    assert math.isfinite(settings.quill_key_timeout_seconds)
    assert settings.quill_key_timeout_seconds == 2.5


@pytest.mark.parametrize("raw,expected", [("-3", 0.0), ("99", 60.0), ("4.5", 4.5)])
def test_quill_key_timeout_still_clamps_finite_values(raw: str, expected: float) -> None:
    assert _load(f'{{"quill_key_timeout_seconds": {raw}}}').quill_key_timeout_seconds == expected


@pytest.mark.parametrize("key", ["console_python_timeout", "console_typescript_timeout"])
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("1e999", 30),  # used to raise OverflowError
        ("NaN", 30),
        ("-5", 5),  # used to be kept as -5
        ("0", 5),
        ("100000", 300),
        ('"x"', 30),
        ("45", 45),
    ],
)
def test_console_timeouts_are_clamped_to_their_spec(key: str, raw: str, expected: int) -> None:
    assert getattr(_load(f'{{"{key}": {raw}}}'), key) == expected
