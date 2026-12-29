"""Inkwell's expansion sound has its own switch, and UI Automation warms up quietly."""

from __future__ import annotations

import builtins
import sys
from types import SimpleNamespace as NS
from typing import Any
from unittest.mock import Mock

import pytest

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
from quill.ui import inkwell_expansion as ink


def _host(**settings: Any) -> Any:
    host = ink.InkwellExpansionMixin()
    host._settings = NS(**settings)
    host._announce = Mock()
    host._hook = None
    host._play_expansion_sound = Mock()  # type: ignore[method-assign]
    return host


def _expand(host: Any, sound: str) -> None:
    entry = Abbreviation("key", "a", "example", sound=sound, speak_mode="none")
    host._library = AbbreviationLibrary(1, [entry])
    host._after_expansion(NS(abbreviation=entry, text="example"))


@pytest.mark.parametrize(
    ("play", "announce", "sounds"),
    [(True, False, 1), (False, True, 0), (True, True, 1), (False, False, 0)],
)
def test_inherit_follows_play_a_sound_not_the_announcement(
    play: bool, announce: bool, sounds: int
) -> None:
    host = _host(play_expansion_sound=play, announce_expansions=announce)
    _expand(host, "inherit")
    assert host._play_expansion_sound.call_count == sounds


def test_an_entry_set_to_on_or_off_ignores_the_switch() -> None:
    host = _host(play_expansion_sound=False, announce_expansions=False)
    _expand(host, "on")
    assert host._play_expansion_sound.call_count == 1
    host = _host(play_expansion_sound=True, announce_expansions=True)
    _expand(host, "off")
    assert host._play_expansion_sound.call_count == 0


def test_settings_without_the_field_still_sound() -> None:
    host = _host(announce_expansions=False)
    _expand(host, "inherit")
    assert host._play_expansion_sound.call_count == 1


def test_the_warm_up_never_raises_without_comtypes(monkeypatch: pytest.MonkeyPatch) -> None:
    real_import = builtins.__import__

    def no_comtypes(name: str, *args: Any, **kwargs: Any) -> Any:
        if name.startswith("comtypes"):
            raise ImportError("no comtypes here")
        return real_import(name, *args, **kwargs)

    for name in [n for n in sys.modules if n.startswith("comtypes")]:
        monkeypatch.delitem(sys.modules, name)
    monkeypatch.setattr(builtins, "__import__", no_comtypes)
    ink.warm_up_ui_automation()  # logged, not raised


def test_the_warm_up_runs_once_in_the_background_and_never_in_safe_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    host = _host()
    host._safe_mode = False
    host._hook = object()
    host._task_manager = Mock()
    host._warm_up_ui_automation()
    host._warm_up_ui_automation()
    host._task_manager.submit.assert_called_once()
    args = host._task_manager.submit.call_args.args
    # Called the way QuillTaskManager calls every task: the build-2 test build
    # logged a TypeError here at every start, which a bare call never showed.
    ran: list[bool] = []
    monkeypatch.setattr(ink, "warm_up_ui_automation", lambda: ran.append(True))
    args[1](cancellation_token=Mock(), operation_id="op", progress_callback=None)
    assert ran == [True]

    safe = _host()
    safe._safe_mode = True
    safe._hook = object()
    safe._task_manager = Mock()
    safe._warm_up_ui_automation()
    safe._task_manager.submit.assert_not_called()


def test_the_undo_is_said_in_one_word() -> None:
    source = ink.__file__
    with open(source, encoding="utf-8") as handle:
        text = handle.read()
    assert 'self._say_outcome, "Undone."' in text  # its own sound too (IW-SR-7)
    assert "is back." not in text
