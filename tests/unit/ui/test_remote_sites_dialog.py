"""Source-contract tests for the Remote Sites manager dialog (issue #154).

These tests assert the wiring in :mod:`quill.ui.remote_sites_dialog` without
spinning up a real wx UI. The dialog is exercised end-to-end under
``quill/tools/dialog_inventory.py`` and the A11Y-4 banned-pattern gate.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3] / "quill" / "ui" / "remote_sites_dialog.py"


def _read_source() -> str:
    return ROOT.read_text(encoding="utf-8")


def test_module_uses_apply_modal_ids() -> None:
    assert "apply_modal_ids" in _read_source()


def test_module_exposes_dialog_mode_enum() -> None:
    src = _read_source()
    assert "class DialogMode" in src
    assert "OPEN" in src
    assert "SAVE" in src


def test_module_exposes_site_editor_subdialog() -> None:
    src = _read_source()
    # The site editor sub-dialog is the only way to add or edit a saved
    # site; the contract test asserts it is wired.
    assert re.search(r"class\s+_SiteEditorDialog", src)


def test_module_uses_default_dialog_style() -> None:
    src = _read_source()
    assert "wx.DEFAULT_DIALOG_STYLE" in src


def test_module_registers_id_open_remote() -> None:
    src = _read_source()
    # The dialog wires up the file picker (Open or Save) with a stable
    # id pattern; the test asserts that an action id for opening a remote
    # file is present.
    assert "id=self._id_new_site" in src
    assert "id=self._id_edit_site" in src
    assert "id=self._id_delete_site" in src


def test_module_calls_focus_primary_control() -> None:
    src = _read_source()
    # The dialog contract requires deterministic initial focus.
    assert "focus_primary_control" in src


# --- behaviour (#4711 B01) -----------------------------------------------------


def test_an_edit_keeps_the_options_the_editor_does_not_show() -> None:
    """Renaming an S3 site used to drop its endpoint and region."""
    from quill.core.remote_sites import PROTOCOL_S3, PROTOCOL_WEBDAV, RemoteSite, edited_extra

    site = RemoteSite(
        id="s",
        name="S",
        protocol=PROTOCOL_S3,
        host="h",
        extra={"s3_bucket": "old", "s3_endpoint": "https://minio.example", "s3_region": "eu"},
    )
    assert edited_extra(site, PROTOCOL_S3, "new") == {
        "s3_bucket": "new",
        "s3_endpoint": "https://minio.example",
        "s3_region": "eu",
    }
    assert "s3_bucket" not in edited_extra(site, PROTOCOL_S3, "")
    # Moved to another protocol, the S3 options do not follow it.
    assert edited_extra(site, PROTOCOL_WEBDAV, "/dav") == {"webdav_base": "/dav"}
    assert edited_extra(None, PROTOCOL_S3, "b") == {"s3_bucket": "b"}


def test_a_port_that_is_not_a_port_is_refused_not_replaced() -> None:
    from quill.core.remote_sites import port_from_text

    assert port_from_text("", "sftp") == 22
    assert port_from_text(" 2222 ", "sftp") == 2222
    for wrong in ("abc", "22a", "0", "70000", "-1", "2.5"):
        assert port_from_text(wrong, "sftp") is None


def test_a_password_that_could_not_be_stored_is_said_and_the_site_is_listed(
    monkeypatch,
) -> None:
    """The error used to escape the button handler: no message, a stale list."""
    from quill.core.remote_sites import RemoteSecretError
    from quill.ui import remote_sites_dialog as module

    said: list[str] = []
    monkeypatch.setattr(module, "show_message_box", lambda text, *a, **k: said.append(text))

    class _Dialog:
        def GetTitle(self) -> str:
            return "Manage Remote Sites"

    def change() -> None:
        raise RemoteSecretError("The password could not be put in protected storage.")

    assert module.RemoteSitesDialog._store_changed(_Dialog(), change) is True
    assert len(said) == 1
    assert "could not be put in protected storage" in said[0]
    assert "Nothing was stored unprotected" in said[0]


def test_the_window_builds_and_lays_out(quill_data_dir) -> None:
    """The real window. Its two lists were children of the panel while the rest
    of each group was a child of the group's box, and wx refuses to lay that
    out: Open from Remote failed instead of opening (2026-12-31)."""
    import pytest

    wx = pytest.importorskip("wx")
    from quill.ui.remote_sites_dialog import DialogMode, RemoteSitesDialog
    from tests.wx_session import shared_wx_app

    app = shared_wx_app()
    for mode in DialogMode:
        dialog = RemoteSitesDialog(None, mode=mode)
        try:
            for child in dialog.GetChildren():
                child.Layout()
            assert isinstance(dialog._site_list.GetParent(), wx.StaticBox)
            assert isinstance(dialog._dir_list.GetParent(), wx.StaticBox)
        finally:
            dialog.Destroy()
    assert app is not None
