"""Cancelling the GitHub repository browser closes its provider and returns focus (#4690 row 25)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

import quill.ui.github_repository_browser_dialog as browser
from quill.ui.main_frame_github import GitHubRemoteMixin


class _Provider:
    def __init__(self) -> None:
        self.closed = 0

    def close(self) -> None:
        self.closed += 1


def _frame(log: list[str]):
    editor = SimpleNamespace(SetFocus=lambda: log.append("focus"))
    return SimpleNamespace(
        frame=object(),
        editor=editor,
        _announce=lambda _m: None,
        _set_status=lambda m: log.append(m),
        _github_open_file=lambda *_a: log.append("open"),
    )


def _dialog(result):
    class _Dlg:
        def __init__(self, *_a: object, **_k: object) -> None:
            pass

        def show(self):
            if isinstance(result, Exception):
                raise result
            return result

    return _Dlg


def test_cancel_closes_provider_and_restores_focus(monkeypatch) -> None:
    monkeypatch.setattr(browser, "GitHubRepositoryBrowserDialog", _dialog(None))
    log: list[str] = []
    provider = _Provider()
    GitHubRemoteMixin._github_open_repo_dialog(_frame(log), provider, None)
    assert provider.closed == 1
    assert log == ["GitHub browse cancelled", "focus"]


def test_dialog_error_closes_provider(monkeypatch) -> None:
    monkeypatch.setattr(browser, "GitHubRepositoryBrowserDialog", _dialog(RuntimeError("x")))
    provider = _Provider()
    with pytest.raises(RuntimeError):
        GitHubRemoteMixin._github_open_repo_dialog(_frame([]), provider, None)
    assert provider.closed == 1


def test_choice_hands_provider_to_the_download(monkeypatch) -> None:
    monkeypatch.setattr(browser, "GitHubRepositoryBrowserDialog", _dialog(object()))
    log: list[str] = []
    provider = _Provider()
    GitHubRemoteMixin._github_open_repo_dialog(_frame(log), provider, None)
    assert provider.closed == 0
    assert log == ["open"]
