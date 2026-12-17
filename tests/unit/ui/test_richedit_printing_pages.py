"""Rich print draws each page from its own offset, never the whole document (#3797)."""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from quill.ui import richedit_printing as rp

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" or not rp._AVAILABLE, reason="EM_FORMATRANGE needs Windows"
)


class _FakeDC:
    def GetHandle(self) -> int:  # noqa: N802 - wx API shape
        return 1

    def GetPPI(self) -> SimpleNamespace:  # noqa: N802 - wx API shape
        return SimpleNamespace(width=96, height=96)

    def GetSize(self) -> tuple[int, int]:  # noqa: N802 - wx API shape
        return (800, 1000)


def test_print_rich_page_draws_once_from_the_pages_own_start(monkeypatch) -> None:
    draws: list[int] = []
    frees: list[int] = []

    def fake_send(_hwnd, _msg, wparam, lparam):
        if lparam is None:
            frees.append(1)
            return 0
        if wparam:  # a drawing call
            draws.append(lparam._obj.chrg.cpMin)
        return 500  # the offset the control reached; a loop would call again

    monkeypatch.setattr(rp, "_SendMessageW", fake_send)
    margins = (720, 720, 720, 720)
    assert rp.print_rich_page(42, _FakeDC(), margins_twips=margins, start=300) is True
    assert draws == [300]  # one drawing call, from this page's start, not from 0
    assert frees == [1]  # the layout cache is released after the page


def test_print_rich_page_without_a_window_draws_nothing(monkeypatch) -> None:
    monkeypatch.setattr(rp, "_SendMessageW", lambda *a: pytest.fail("must not send"))
    assert rp.print_rich_page(0, _FakeDC(), margins_twips=(0, 0, 0, 0), start=0) is False


@pytest.mark.parametrize(
    ("responses", "document_length", "expected"),
    [
        ([500, 500], 500, [0]),
        ([200, 500, 500], 500, [0, 200]),
    ],
)
def test_pagination_does_not_add_the_document_end_as_a_page_start(
    monkeypatch, responses: list[int], document_length: int, expected: list[int]
) -> None:
    response_index = 0
    frees: list[int] = []

    def fake_send(_hwnd, msg, _wparam, lparam):
        nonlocal response_index
        if lparam is None:
            frees.append(1)
            return 0
        if msg == rp._EM_GETTEXTLENGTHEX:
            return document_length
        result = responses[response_index]
        response_index += 1
        return result

    monkeypatch.setattr(rp, "_SendMessageW", fake_send)
    assert (
        rp.print_rich_document(42, _FakeDC(), margins_twips=(720, 720, 720, 720), draw=False)
        == expected
    )
    assert frees == [1]


def test_lite_printout_asks_for_the_requested_pages_offset(monkeypatch) -> None:
    from quill.apps import lite_printing

    asked: list[int] = []
    monkeypatch.setattr(
        lite_printing,
        "print_rich_page",
        lambda _h, _dc, *, margins_twips, start: asked.append(start),
    )
    dc = SimpleNamespace(
        GetSize=lambda: (800, 1000), GetTextExtent=lambda _t: (50, 10), DrawText=lambda *a: None
    )
    printout = SimpleNamespace(
        _rich_page_starts=[0, 120, 260],
        _rich_hwnd=7,
        _margins_twips=(0, 0, 0, 0),
        _title="T",
        _page_total=lambda: 3,
    )
    for page in (3, 1, 2):  # any order: no state is carried between pages
        assert lite_printing._LitePrintout._print_rich_page(printout, dc, page)
    assert asked == [260, 0, 120]
