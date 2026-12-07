"""Publish dialog: outcomes that arrive after the window closed, and a password
that was not stored (family #3826, #3829)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.speech.book_file import BookFile
from quill.ui.audio_studio import publish_dialog as pd
from tests.wx_session import shared_wx_app


@pytest.fixture
def app():
    return shared_wx_app()


def _book(tmp_path: Path) -> BookFile:
    path = tmp_path / "book.m4b"
    path.write_bytes(b"x")
    return BookFile(path=path, tags={}, chapters=[], total_ms=0)


def _dialog(tmp_path: Path, said: list[str]) -> pd.PublishDialog:
    return pd.PublishDialog(None, _book(tmp_path), data_dir=tmp_path, announce=said.append)


def test_an_outcome_arriving_after_the_window_closed_is_still_announced(app, tmp_path) -> None:
    said: list[str] = []
    dlg = _dialog(tmp_path, said)
    dlg.Destroy()
    dlg._gone = True  # EVT_WINDOW_DESTROY is delivered on the next idle turn

    def done(_result: object) -> str:
        raise RuntimeError("wrapped C/C++ object of type Choice has been deleted")

    dlg._finish(done, None)  # must not raise
    dlg._finish(lambda _r: "Upload finished.", None)
    assert said == ["Upload finished."]


def test_a_password_that_could_not_be_stored_is_not_reported_as_saved(
    app, tmp_path, monkeypatch
) -> None:
    said: list[str] = []
    dlg = _dialog(tmp_path, said)
    shown: list[str] = []
    monkeypatch.setattr(
        "quill.ui.audio_studio.publish_support.show_message_box",
        lambda message, *a, **k: shown.append(message),
    )
    monkeypatch.setattr(dlg, "_save_password", lambda _dest, _pw: False)
    try:
        dlg._dest_name.SetValue("Home")
        dlg._dest_host.SetValue("example.test")
        dlg._dest_password.SetValue("secret")
        dlg._on_save_destination()
        assert shown and "password could not be stored" in shown[0]
        assert not any(s.startswith("Saved destination") for s in said)
    finally:
        dlg.Destroy()


def test_publish_progress_dialog_outlives_the_publish_window() -> None:
    import inspect

    src = inspect.getsource(pd.PublishDialog._progress_ui)
    assert "self.GetParent()" in src
