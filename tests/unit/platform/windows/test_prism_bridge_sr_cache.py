"""The self-voice guard re-checks a missing screen reader within seconds."""

from __future__ import annotations

import types

import quill.platform.windows.sr_detect as sr


def test_a_missing_screen_reader_is_rechecked_within_seconds(monkeypatch):
    # A reader started after QUILL must stop self-voicing quickly, not after the
    # 30 s a positive answer is trusted for.
    answers = iter([False, True, False])
    clock = [1000.0]
    monkeypatch.setattr(sr.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(sr, "_cached", None)
    monkeypatch.setattr(
        sr, "detect_screen_reader", lambda: types.SimpleNamespace(detected=next(answers))
    )
    assert sr.cached_screen_reader_active() is False
    clock[0] += 3.0  # past the short "absent" window, far inside the 30 s one
    assert sr.cached_screen_reader_active() is True
    clock[0] += 3.0  # a positive answer is trusted for the long window
    assert sr.cached_screen_reader_active() is True
    clock[0] += 40.0
    assert sr.cached_screen_reader_active() is False
