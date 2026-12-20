"""The empty-window menu bar is rebuilt without leaking the last build's handlers (#3193)."""

from __future__ import annotations

from types import SimpleNamespace

import wx

from quill.apps.lite_shell_menu import ShellMenuMixin


class _Host(ShellMenuMixin):
    def __init__(self) -> None:
        self.app = SimpleNamespace()
        self.bound: list[int] = []
        self.unbound: list[int] = []
        self.bars: list[wx.MenuBar] = []
        self.ran: list[str] = []

    def Bind(self, _event, handler, source=None, **_kwargs) -> None:  # noqa: N802 - wx shape
        self.bound.append(source.GetId())

    def Unbind(self, _event, id=wx.ID_ANY, **_kwargs) -> bool:  # noqa: N802, A002
        self.unbound.append(id)
        return True

    def SetMenuBar(self, bar) -> None:  # noqa: N802 - wx shape
        self.bars.append(bar)


def test_a_rebuild_unbinds_every_row_of_the_previous_bar(wx_session_app) -> None:
    host = _Host()
    host._build_placeholder_menu()
    first = list(host.bound)
    assert first, "the empty-window bar has rows"
    assert host.unbound == [], "nothing to release on the first build"

    host._build_placeholder_menu()
    assert sorted(host.unbound) == sorted(first)

    host._build_placeholder_menu()
    # The third build releases the second build's rows, not the first's again.
    second = host.bound[len(first) : 2 * len(first)]
    assert sorted(host.unbound[len(first) :]) == sorted(second)
    assert len(host.bars) == 3
