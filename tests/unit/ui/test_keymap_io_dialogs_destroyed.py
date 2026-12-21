"""Share and Keyboard Pack dialogs are destroyed after OK, Escape and errors (#4690 row 26)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui.main_frame_keymap_io import KeymapIoMixin as _Mixin  # noqa: N814


class _Path:
    def __init__(self, *_a, **_k) -> None:
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False

    def GetPath(self) -> str:  # noqa: N802 - wx name
        return "pack.kqp"


def _wx_with_fake_file_dialog():
    import wx

    class _Wx:
        FileDialog = _Path

        def __getattr__(self, name: str):
            return getattr(wx, name)

    return _Wx()


def _host(answer: int):
    import wx

    seen: list[object] = []
    status: list[str] = []

    def modal(dialog, title):  # noqa: ANN001
        if isinstance(dialog, wx.Dialog):
            # Destroy() on a top-level window is deferred to idle, so count the
            # calls rather than asking whether the window is already gone.
            real_destroy = dialog.Destroy

            def counted() -> bool:
                seen.append(dialog)
                return real_destroy()

            dialog.Destroy = counted
            return answer
        return wx.ID_OK

    host = SimpleNamespace(
        _wx=_wx_with_fake_file_dialog(),
        frame=None,
        _show_modal_dialog=modal,
        _set_status=status.append,
        _show_error_with_hint=lambda *a, **k: None,
        _show_message_box=lambda *a, **k: 0,
        settings=SimpleNamespace(keyboard_pack="QUILL"),
        features=None,
        keymap=None,
        KQP_WILDCARD="*.kqp",
    )
    return host, seen, status


@pytest.mark.parametrize("answer_name", ["ID_OK", "ID_CANCEL"])
def test_export_keyboard_pack_dialog_is_destroyed(wx_session_app, monkeypatch, answer_name) -> None:
    import wx

    monkeypatch.setattr("quill.ui.main_frame_keymap_io.export_keyboard_pack", lambda *a, **k: None)
    host, seen, _status = _host(getattr(wx, answer_name))
    _Mixin.export_keyboard_pack_file(host)
    assert len(seen) == 1


def test_export_keyboard_pack_dialog_is_destroyed_when_the_write_fails(
    wx_session_app, monkeypatch
) -> None:
    import wx

    def boom(*_a, **_k):
        raise OSError("disk full")

    monkeypatch.setattr("quill.ui.main_frame_keymap_io.export_keyboard_pack", boom)
    monkeypatch.setattr("quill.ui.main_frame_keymap_io.report_export_failure", lambda *a, **k: None)
    host, seen, _status = _host(wx.ID_OK)
    _Mixin.export_keyboard_pack_file(host)
    assert len(seen) == 1


@pytest.mark.parametrize("answer_name", ["ID_OK", "ID_CANCEL"])
def test_share_export_dialog_is_destroyed(wx_session_app, monkeypatch, answer_name) -> None:
    import wx

    offer = SimpleNamespace(id="s", title="Settings", summary="all", private=False)
    monkeypatch.setattr("quill.ui.share_dialogs.gather_export_offers", lambda *_a: [offer])
    monkeypatch.setattr(
        "quill.ui.share_dialogs.build_export_document",
        lambda **_k: (_ for _ in ()).throw(ValueError("stop here")),
    )
    host, seen, _status = _host(getattr(wx, answer_name))
    _Mixin.open_share_export_dialog(host)
    assert len(seen) == 1


@pytest.mark.parametrize("answer_name", ["ID_OK", "ID_CANCEL"])
def test_share_import_dialog_is_destroyed(wx_session_app, monkeypatch, answer_name) -> None:
    import wx

    monkeypatch.setattr("quill.ui.share_dialogs.read_import", lambda _p: object())
    monkeypatch.setattr(
        "quill.ui.share_dialogs.importable_sections", lambda _p: [("s", "Settings", "all")]
    )
    monkeypatch.setattr("quill.core.share_package.package_summary", lambda _p: "summary")
    monkeypatch.setattr(
        "quill.ui.share_dialogs.apply_import",
        lambda *_a: SimpleNamespace(applied=[], settings=None, warnings=[]),
    )
    host, seen, _status = _host(getattr(wx, answer_name))
    host._build_menu = lambda: None
    host._settings_dialog_apply_refresh = lambda _m: None
    host.settings = SimpleNamespace()
    host_pkg_warnings = SimpleNamespace(warnings=[])
    monkeypatch.setattr("quill.ui.share_dialogs.read_import", lambda _p: host_pkg_warnings)
    _Mixin.open_share_import_dialog(host)
    assert len(seen) == 1
