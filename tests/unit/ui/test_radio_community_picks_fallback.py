"""The real Community Picks entry point must offer its shipped list on failure."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core import community_picks as picks
from quill.ui.radio import community_picks_wiring as wiring


def _remote(*, items: bool = True) -> bytes:
    return json.dumps({
        "format": picks.FORMAT,
        "collections": [
            {
                "id": "remote",
                "items": (
                    [
                        {
                            "id": "new",
                            "type": "stream",
                            "title": "New",
                            "stream_url": "https://example.org/radio",
                        }
                    ]
                    if items
                    else []
                ),
            }
        ],
    }).encode()


class _Host:
    def __init__(self) -> None:
        self.said: list[str] = []
        self.problems: list[str] = []
        self.pending: list[tuple[Any, tuple[Any, ...]]] = []
        self._wx = SimpleNamespace(CallAfter=self._later)
        self._task_manager = SimpleNamespace(submit=self._submit)

    def _announce(self, message: str) -> None:
        self.said.append(message)

    def record_recent_problem(self, message: str) -> None:
        self.problems.append(message)

    def _later(self, action: Any, *args: Any) -> None:
        self.pending.append((action, args))

    def _submit(self, _name: str, work: Any, **callbacks: Any) -> None:
        try:
            result = work()
        except Exception as error:
            callbacks["on_failure"]("op", error)
        else:
            callbacks["on_success"]("op", result)

    def finish(self) -> None:
        for action, args in self.pending:
            action(*args)


@pytest.fixture
def entry(monkeypatch: pytest.MonkeyPatch) -> tuple[_Host, list[dict[str, Any]]]:
    host = _Host()
    offered: list[dict[str, Any]] = []

    def choose(_host: Any, **kwargs: Any) -> None:
        offered.append(kwargs)

    monkeypatch.setattr(wiring, "_library", lambda: None)
    monkeypatch.setattr(wiring, "choose_from_catalogue", choose)
    return host, offered


@pytest.mark.parametrize("problem", ["download", "signature", "invalid", "malformed", "empty"])
def test_failed_remote_opens_actual_bundled_copy(
    monkeypatch: pytest.MonkeyPatch,
    entry: tuple[_Host, list[dict[str, Any]]],
    problem: str,
) -> None:
    host, offered = entry

    def fetch(url: str) -> bytes:
        if problem == "download" or (problem == "signature" and url == picks.PICKS_SIGNATURE_URL):
            raise picks.CommunityPicksError("HTTP 404")
        if url == picks.PICKS_SIGNATURE_URL:
            return b"signature"
        return b"not json" if problem == "malformed" else _remote(items=problem != "empty")

    monkeypatch.setattr(picks, "_fetch", fetch)
    monkeypatch.setattr(picks, "verify", lambda *_: (problem != "invalid", "bad signature"))
    wiring.open_picks(host)
    assert not offered and not host.problems  # no reporting or modal on worker
    host.finish()
    assert len(host.problems) == 1
    assert len(offered) == 1
    assert "Showing the list that came with the app" in offered[0]["heading"]
    assert len(offered[0]["items"]) == len(picks.load_bundled().all_picks)
    assert len(offered[0]["items"]) >= 40
    assert all(item.key != "new" for item in offered[0]["items"])


def test_valid_remote_is_not_mislabelled_as_bundled(
    monkeypatch: pytest.MonkeyPatch, entry: tuple[_Host, list[dict[str, Any]]]
) -> None:
    host, offered = entry
    monkeypatch.setattr(picks, "_fetch", lambda *_: _remote())
    monkeypatch.setattr(picks, "verify", lambda *_: (True, ""))
    wiring.open_picks(host)
    host.finish()
    assert not host.problems
    assert [item.key for item in offered[0]["items"]] == ["new"]
    assert "Showing the list that came with the app" not in offered[0]["heading"]


def test_missing_bundled_copy_explains_failure(
    monkeypatch: pytest.MonkeyPatch,
    entry: tuple[_Host, list[dict[str, Any]]],
    tmp_path: Path,
) -> None:
    host, offered = entry
    monkeypatch.setattr(
        wiring, "load_bundled", lambda: picks.load_bundled(tmp_path / "missing.json")
    )
    monkeypatch.setattr(
        picks, "_fetch", lambda *_: (_ for _ in ()).throw(picks.CommunityPicksError("HTTP 404"))
    )
    wiring.open_picks(host)
    host.finish()
    assert not offered
    assert "could not be read or contains no entries" in host.said[-1]
    assert "signature" not in host.problems[-1]


def test_safe_mode_never_fetches(
    monkeypatch: pytest.MonkeyPatch, entry: tuple[_Host, list[dict[str, Any]]]
) -> None:
    host, offered = entry
    host._safe_mode = True  # type: ignore[attr-defined]
    monkeypatch.setattr(picks, "_fetch", lambda *_: pytest.fail("safe mode fetched"))
    wiring.open_picks(host)
    host.finish()
    assert len(offered[0]["items"]) >= 40
