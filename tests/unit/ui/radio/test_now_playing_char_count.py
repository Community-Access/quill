"""The 'N characters' line follows a refreshed Now Playing window (#3809)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from quill.ui.radio.now_playing_dialog import NowPlayingDialog


def test_refresh_updates_the_character_count() -> None:
    label = SimpleNamespace(text="")
    label.SetLabel = lambda text: setattr(label, "text", text)
    noop = lambda *_a, **_k: None  # noqa: E731
    fake: Any = SimpleNamespace(
        _text="",
        _title="",
        _field=SimpleNamespace(SetValue=noop, SetInsertionPoint=noop, SetFocus=noop),
        _char_label=label,
        _copy_btn=SimpleNamespace(Enable=noop),
        _win=SimpleNamespace(SetTitle=noop, Raise=noop),
        _modeless=False,
        _windows=None,
    )
    NowPlayingDialog.refresh(fake, "x" * 1234, "Title")
    assert label.text == "1,234 characters"
