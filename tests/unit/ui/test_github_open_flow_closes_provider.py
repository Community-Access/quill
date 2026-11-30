"""Opening a file from GitHub hands the worker something it can use in ``with``."""

from __future__ import annotations

from types import SimpleNamespace

import quill.ui.main_frame_github as mfg


class _Provider:
    closed = False

    def close(self) -> None:
        self.closed = True


def test_the_open_worker_receives_a_context_manager_that_closes_the_provider(monkeypatch):
    started: list[tuple] = []

    class _Thread:
        def __init__(self, *, target, args, daemon):
            started.append((target, args))

        def start(self):
            pass

    monkeypatch.setattr(mfg.threading, "Thread", _Thread)
    host = object.__new__(mfg.GitHubRemoteMixin)
    host._set_status_quiet = lambda _text: None
    host._announce = lambda _text: None
    provider = _Provider()
    result = SimpleNamespace(path="docs/readme.md")

    host._github_open_file(provider, result, None)

    _target, (guarded, _result, _identity) = started[0]
    with guarded as live:  # the bug: a bare provider raised TypeError here
        assert live is provider
    assert provider.closed
