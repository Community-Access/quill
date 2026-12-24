"""F1's safety net: a window no catalogue knows answers with the help it set on itself.

The shared WordPress dialogs (``ask_choice``, ``show_list``...) take their
title and their purpose from the caller and call ``SetHelpText(purpose)`` on
themselves. Before 2026-12-23 that text never reached F1's "In this window"
paragraph: an app's resolver did not know the title, so F1 said the generic
paragraph. :func:`quill.ui.app_context_help.topics_for` now uses the window's
own help text when -- and only when -- the resolver has nothing but a generic
paragraph. Driven with stand-in widgets, so no focus or display is needed.
"""

from __future__ import annotations

from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core import control_help, quillpress_surface_help
from quill.ui import app_context_help


class _Window:
    def __init__(
        self, *, title: str = "", help_text: str = "", parent: Any = None, label: str = ""
    ) -> None:
        self._title = title
        self._help = help_text
        self._parent = parent
        self._label = label

    def GetTitle(self) -> str:  # noqa: N802 - wx's name
        return self._title

    def GetHelpText(self) -> str:  # noqa: N802
        return self._help

    def GetParent(self) -> Any:  # noqa: N802
        return self._parent

    def GetLabel(self) -> str:  # noqa: N802
        return self._label

    def GetName(self) -> str:  # noqa: N802
        return self._label


class _Top(_Window):
    """Stands in for wx.Dialog / wx.Frame."""


def _wx(focused: Any) -> Any:
    return SimpleNamespace(
        Window=SimpleNamespace(FindFocus=lambda: focused), Frame=_Top, Dialog=_Top
    )


@pytest.fixture(autouse=True)
def _resolver() -> Iterator[None]:
    saved = app_context_help._purpose_resolver
    yield
    app_context_help._purpose_resolver = saved


def _topics(top: _Top, control: _Window | None) -> tuple[Any, Any]:
    return app_context_help.topics_for(top, _wx(control))


CALLER_PURPOSE = "Choose what kind of item to open."


def test_an_unknown_window_speaks_the_purpose_it_set_on_itself() -> None:
    app_context_help._purpose_resolver = lambda _title: ""
    top = _Top(title="Some Caller's Title", help_text=CALLER_PURPOSE)
    button = _Window(parent=top, label="Open", help_text="Opens the chosen kind.")
    surface, control = _topics(top, button)
    assert surface.body == CALLER_PURPOSE
    assert "Opens the chosen kind." in control.body


def test_a_control_without_help_does_not_repeat_the_windows_purpose() -> None:
    app_context_help._purpose_resolver = lambda _title: ""
    top = _Top(title="Some Caller's Title", help_text=CALLER_PURPOSE)
    bare = _Window(parent=top, label="Rows")
    surface, control = _topics(top, bare)
    assert surface.body == CALLER_PURPOSE
    assert CALLER_PURPOSE not in control.body


def test_an_authored_purpose_is_never_replaced() -> None:
    app_context_help._purpose_resolver = lambda _title: "The authored purpose."
    top = _Top(title="Known Window", help_text=CALLER_PURPOSE)
    surface, control = _topics(top, _Window(parent=top, label="Rows"))
    assert surface.body == "The authored purpose."
    # The window's help still reaches a control with none of its own, as before.
    assert CALLER_PURPOSE in control.body


def test_an_apps_own_generic_paragraph_counts_as_generic() -> None:
    """QuillPress's resolver answers its own floor ("A QuillPress window..."), not ""."""
    app_context_help._purpose_resolver = quillpress_surface_help.purpose_for_title
    unknown = _Top(title="Some Caller's Title", help_text=CALLER_PURPOSE)
    assert _topics(unknown, None)[0].body == CALLER_PURPOSE
    known = _Top(title="QuillPress", help_text=CALLER_PURPOSE)
    assert _topics(known, None)[0].body == quillpress_surface_help.PURPOSES["QuillPress"]


def test_a_window_with_no_help_of_its_own_keeps_the_generic_paragraph() -> None:
    app_context_help._purpose_resolver = None
    top = _Top(title="Nobody Wrote This")
    assert _topics(top, None)[0].body == control_help.GENERIC_PURPOSE


def test_is_generic_purpose() -> None:
    app_context_help._purpose_resolver = quillpress_surface_help.purpose_for_title
    assert app_context_help.is_generic_purpose(control_help.GENERIC_PURPOSE)
    assert app_context_help.is_generic_purpose(quillpress_surface_help.GENERIC_PURPOSE)
    assert not app_context_help.is_generic_purpose("The authored purpose.")
