"""An update with no published checksum must never be offered for install (#2649)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.update_digest import has_verified_digest

_GOOD = "a" * 64


@pytest.mark.parametrize(
    ("digest", "expected"),
    [("", False), ("not-hex", False), ("a" * 63, False), (_GOOD, True), (_GOOD.upper(), True)],
)
def test_has_verified_digest(digest: str, expected: bool) -> None:
    assert has_verified_digest(SimpleNamespace(download_digest=digest)) is expected


def test_has_verified_digest_missing_attribute() -> None:
    assert has_verified_digest(SimpleNamespace()) is False


def _offer(monkeypatch, digest: str) -> dict:
    import wx

    from quill.ui import update_download

    monkeypatch.setattr(update_download.sys, "platform", "win32")
    seen: dict = {"applied": False}

    def modal(dialog, _title):
        seen["has_install"] = dialog.FindWindowById(wx.ID_OK) is not None
        seen["has_later"] = dialog.FindWindowById(wx.ID_APPLY) is not None
        seen["body"] = next(
            c for c in dialog.GetChildren() if isinstance(c, wx.TextCtrl)
        ).GetValue()
        return wx.ID_CANCEL

    monkeypatch.setattr(
        update_download, "apply_and_restart", lambda **_k: seen.update(applied=True)
    )
    frame = wx.Frame(None)
    try:
        update_download.offer_install(
            frame,
            release=SimpleNamespace(version="9.9.9", download_digest=digest),
            target=Path("QUILL-Setup.exe"),
            portable=False,
            announce=lambda _m: None,
            show_message_box=lambda *_a, **_k: 0,
            show_modal_dialog=modal,
            close_app=lambda: None,
        )
    finally:
        frame.Destroy()
    return seen


def test_no_digest_offers_no_install(wx_session_app, monkeypatch) -> None:
    seen = _offer(monkeypatch, "")
    assert seen["has_install"] is False
    assert seen["has_later"] is False
    assert "could not be verified" in seen["body"]


def test_digest_still_offers_install(wx_session_app, monkeypatch) -> None:
    seen = _offer(monkeypatch, _GOOD)
    assert seen["has_install"] is True
    assert "could not be verified" not in seen["body"]
