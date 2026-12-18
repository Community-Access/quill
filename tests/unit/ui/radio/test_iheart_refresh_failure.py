"""A failed iHeart directory refresh keeps the good cache and says so (#3807)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.radio import iheart
from quill.ui.radio.station_browser_dialog import StationBrowserDialog


def _fake(submitted: list[Any]) -> Any:
    return SimpleNamespace(
        _safe_mode=False,
        _source_on=lambda source: source == "iheart",
        _iheart_index_cache=["cached"],
        _refresh_btn=SimpleNamespace(Enable=lambda _v: None),
        _status=SimpleNamespace(SetLabel=lambda _t: None),
        _wx=SimpleNamespace(CallAfter=lambda *_a: None),
        _task_manager=SimpleNamespace(
            submit=lambda name, work, **_k: submitted.append(work),
        ),
    )


@pytest.mark.parametrize("outcome", [iheart.IHeartError("down"), []])
def test_a_failed_refresh_raises_and_leaves_the_cache(
    monkeypatch: pytest.MonkeyPatch, outcome: Any
) -> None:
    def fetch(**_k: Any) -> Any:
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(iheart, "fetch_station_index", fetch)
    submitted: list[Any] = []
    fake = _fake(submitted)
    StationBrowserDialog._on_refresh_directory(fake, None)
    with pytest.raises(iheart.IHeartError):
        submitted[0]()
    assert fake._iheart_index_cache == ["cached"]


def test_the_failure_is_announced_not_only_written_to_the_label() -> None:
    said: list[str] = []
    labels: list[str] = []
    fake = SimpleNamespace(
        _refresh_btn=SimpleNamespace(Enable=lambda _v: None),
        _status=SimpleNamespace(SetLabel=labels.append),
        _announce=said.append,
    )
    StationBrowserDialog._on_refresh_done(fake, 0, RuntimeError("offline"))
    assert said == labels == ["Could not refresh the directory: offline"]
