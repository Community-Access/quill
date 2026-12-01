"""Changing the Downloads filter must not strand a pending removal check (#3806)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from quill.ui.podcasts.downloads_dialog import DownloadsDialog


class _Job:
    def __init__(self) -> None:
        self.cancelled = False

    def cancel(self) -> None:
        self.cancelled = True


def test_a_refresh_leaves_the_removal_check_running() -> None:
    removal = _Job()
    usage = _Job()
    jobs = SimpleNamespace(usage=lambda _ready, _failed: usage)
    fake: Any = SimpleNamespace(
        _alive=lambda: True,
        _reader=_Job(),
        _removal_reader=removal,
        _render=None,
        _refresh_generation=0,
        _selected_show=lambda: None,
        _unheard_only=lambda: False,
        _remove_show_btn=SimpleNamespace(Enable=lambda _v: None),
        _summary=SimpleNamespace(SetLabel=lambda _t: None),
        _storage_jobs=jobs,
        _failed=lambda _e: None,
    )
    old_reader = fake._reader
    DownloadsDialog._refresh(fake)
    assert old_reader.cancelled
    assert not removal.cancelled
    assert fake._reader is usage
