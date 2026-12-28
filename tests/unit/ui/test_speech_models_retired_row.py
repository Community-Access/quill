"""Speech Models' remove-only row for the retired earlier speaker pair (T11).

Its strings were reviewed by the accessibility lead before they were written
(2026-12-17): the row says "Downloaded, not used", Download and Use stay
disabled, Remove asks its own question with No the default, and after Remove
the progress field changes silently, focus returns to the list, and one
announcement follows. The dialog never starts on this row.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.wx_session import patch_call_after, set_help_provider, shared_wx_app

wx = pytest.importorskip("wx")


@pytest.fixture(scope="module")
def wx_app():
    app = shared_wx_app()
    set_help_provider(wx.SimpleHelpProvider())
    yield app


class _NowThread:
    def __init__(self, target, name: str = "", daemon: bool = True) -> None:
        self._target = target

    def start(self) -> None:
        self._target()


@pytest.fixture
def module(monkeypatch, tmp_path):
    import quill.ui.dictation_models_dialog as dialog_module
    from quill.core.windows_dictation import model_store

    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path / "models"))
    monkeypatch.setattr(dialog_module.threading, "Thread", _NowThread)
    patch_call_after(monkeypatch, lambda fn, *args: fn(*args))
    monkeypatch.setattr("quill.core.net_metered.connection_cost", lambda: "unmetered")
    return dialog_module


def _old_files() -> Path:
    from quill.core.windows_dictation import model_store
    from quill.core.windows_dictation.model_catalog_speakers import EARLIER_SPEAKER_FINDING

    folder = model_store.model_folder(EARLIER_SPEAKER_FINDING)
    folder.mkdir(parents=True)
    for item in EARLIER_SPEAKER_FINDING.files:
        (folder / item.name).write_bytes(b"\0" * item.size)
    return folder


def _open(module, said: list[str], select: str = ""):
    from quill.core.windows_dictation.speed_check import SpeedCheck

    check = SpeedCheck(tiny=0.01, cores=12, memory_gb=8.0)
    return module.SpeechModelsDialog(None, said.append, run_check=lambda: check, select=select)


def _rows(dialog) -> list[str]:
    return [dialog.models.GetString(i) for i in range(dialog.models.GetCount())]


def _old_index(dialog) -> int:
    return next(i for i, row in enumerate(_rows(dialog)) if row.startswith("Earlier speaker"))


def test_the_row_is_listed_only_where_its_files_are(wx_app, module) -> None:
    dialog = _open(module, [])
    try:
        assert not any(row.startswith("Earlier speaker") for row in _rows(dialog))
    finally:
        dialog.Destroy()
    _old_files()
    dialog = _open(module, [])
    try:
        assert _rows(dialog)[_old_index(dialog)] == (
            "Earlier speaker finding models: Replaced by Speaker finding (Nemotron). "
            "42 MB. Downloaded, not used."
        )
    finally:
        dialog.Destroy()


def test_the_row_is_remove_only(wx_app, module) -> None:
    _old_files()
    dialog = _open(module, [])
    try:
        dialog.models.SetSelection(_old_index(dialog))
        dialog._show_details()
        assert not dialog.download.IsEnabled()
        assert not dialog.use.IsEnabled()
        assert dialog.remove.IsEnabled()
        details = dialog.details.GetValue()
        assert "Find speakers no longer uses them" in details
        assert "Remove deletes them and frees 42 MB." in details
    finally:
        dialog.Destroy()


def test_the_dialog_never_starts_on_the_retired_row(wx_app, module) -> None:
    from quill.core.windows_dictation.model_catalog_speakers import EARLIER_SPEAKER_FINDING

    _old_files()
    for select in ("", EARLIER_SPEAKER_FINDING.id):
        dialog = _open(module, [], select=select)
        try:
            assert dialog.models.GetSelection() != _old_index(dialog)
            assert dialog.selected() is not EARLIER_SPEAKER_FINDING
        finally:
            dialog.Destroy()


def test_remove_asks_no_by_default_then_speaks_once(wx_app, module, monkeypatch) -> None:
    asked: list[tuple[str, int]] = []

    def box(message, caption, style, parent=None, **_kw):
        asked.append((message, style))
        return wx.YES

    monkeypatch.setattr(module, "show_message_box", box)
    folder = _old_files()
    said: list[str] = []
    dialog = _open(module, said)
    try:
        index = _old_index(dialog)
        dialog.models.SetSelection(index)
        dialog._show_details()
        said.clear()
        dialog._on_remove(None)
        [(question, style)] = asked
        assert question == (
            "Remove the earlier speaker finding models? Find speakers no longer uses them. "
            "QUILL and QUILL Lite share these files, so this frees 42 MB for both."
        )
        assert style & wx.NO_DEFAULT
        assert not folder.exists()
        assert said == ["Earlier speaker finding models removed. 42 MB freed."]
        assert dialog.progress.GetValue() == said[0]
        assert dialog.models.GetSelection() == index
        assert _rows(dialog)[index].endswith("42 MB. Removed.")
        assert not dialog.remove.IsEnabled() and not dialog.download.IsEnabled()
    finally:
        dialog.Destroy()


def test_no_keeps_the_files(wx_app, module, monkeypatch) -> None:
    monkeypatch.setattr(module, "show_message_box", lambda *_a, **_k: wx.NO)
    folder = _old_files()
    said: list[str] = []
    dialog = _open(module, said)
    try:
        dialog.models.SetSelection(_old_index(dialog))
        dialog._show_details()
        said.clear()
        dialog._on_remove(None)
        assert folder.exists() and said == []
    finally:
        dialog.Destroy()
