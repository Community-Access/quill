"""Verbosity Preferences: Close must not claim L, which Preview Lab owns (#4690 row 36)."""

from __future__ import annotations

import inspect
import re

from quill.ui import main_frame_verbosity, verbosity_prefs


def _mnemonics(source: str) -> list[str]:
    return [m.lower() for m in re.findall(r'label=f?"[^"&]*&(\w)', source)]


def test_close_has_no_access_key() -> None:
    source = inspect.getsource(
        main_frame_verbosity.VerbosityCommandsMixin.open_verbosity_preferences
    )
    assert 'label="Close"' in source
    assert "C&lose" not in source


def test_dialog_and_panel_mnemonics_do_not_collide() -> None:
    panel = _mnemonics(inspect.getsource(verbosity_prefs.VerbosityPrefsPanel.__init__))
    assert "l" in panel  # Preview Lab keeps L
    hosted = _mnemonics(
        inspect.getsource(main_frame_verbosity.VerbosityCommandsMixin.open_verbosity_preferences)
    )
    assert not set(hosted) & set(panel)
