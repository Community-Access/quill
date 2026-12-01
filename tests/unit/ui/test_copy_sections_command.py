"""Copy Sections finds the book and player Studio actually keeps (_active_*)."""

from __future__ import annotations

from types import SimpleNamespace

from quill.ui.audio_studio import sections_command, sections_dialog


class _Player:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def playhead_ms(self) -> int:
        return 7_000

    def seek_to(self, ms: int, *, announce: bool = True) -> None:
        self.calls.append(("seek", ms) if not announce else ("seek+say", ms))

    def play(self) -> None:
        self.calls.append(("play",))


def _host(book, player):
    said: list[str] = []
    return SimpleNamespace(
        _active_book_path=str(book) if book else None,
        _active_player=player,
        frame=None,
        _announce=said.append,
        said=said,
    )


def test_opens_for_the_book_open_in_the_workbench(tmp_path, monkeypatch) -> None:
    book = tmp_path / "book.m4b"
    book.write_bytes(b"x")
    player = _Player()
    seen: dict = {}

    class _Dialog:
        def __init__(self, parent, **kwargs) -> None:
            seen.update(kwargs)

        def show(self) -> None:
            seen["shown"] = True

    monkeypatch.setattr(sections_dialog, "CopySectionsDialog", _Dialog)
    host = _host(book, player)

    sections_command.open_copy_sections(host)

    assert host.said == []
    assert seen["source"] == book
    assert seen["playhead_ms"]() == 7_000  # the real player, not zero
    seen["play_range"](3_000, 5_000)
    assert player.calls == [("seek", 3_000), ("play",)]  # the dialog speaks once, not the panel too
    assert seen["shown"]


def test_says_to_open_a_file_when_no_book_is_open() -> None:
    host = _host(None, None)
    sections_command.open_copy_sections(host)
    assert host.said == [sections_command.NOTHING_PLAYING]


def test_adding_a_section_keeps_keyboard_focus_in_the_dialog(tmp_path, monkeypatch) -> None:
    """Add to List clears the marks and disables itself: focus must go to the list."""
    from tests.wx_session import shared_wx_app

    shared_wx_app()
    book = tmp_path / "book.m4b"
    book.write_bytes(b"x")
    pos = {"ms": 1_000}
    dlg = sections_dialog.CopySectionsDialog(
        None, source=book, playhead_ms=lambda: pos["ms"], announce=lambda _m: None
    )
    try:
        dlg.mark_start()
        pos["ms"] = 4_000
        dlg.mark_end()
        landed: list[str] = []
        monkeypatch.setattr(dlg._wx.Window, "FindFocus", staticmethod(lambda: dlg._add_btn))
        monkeypatch.setattr(dlg._list, "SetFocus", lambda: landed.append("list"), raising=False)
        dlg.add_marked()
        assert not dlg._add_btn.IsEnabled()
        assert landed == ["list"]
    finally:
        dlg._dialog.Destroy()
