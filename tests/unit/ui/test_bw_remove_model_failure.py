"""Remove Downloaded Model says so when the folder could not be deleted (#3835 row 10).

``remove_model`` called ``shutil.rmtree(..., ignore_errors=True)`` and returned
True whatever happened, so a model whose files were locked by a running
transcription or a virus scanner was announced as removed and stayed on disk.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

import quill.core.bw_speech as bw_speech


def test_remove_model_raises_when_the_folder_cannot_be_deleted(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    model = bw_speech.get_model("whisper-base")
    assert model is not None
    folder = bw_speech.model_path(model)
    (folder / "snapshots").mkdir(parents=True)

    def locked(_path: object, *_a: object, ignore_errors: bool = False, **_k: object) -> None:
        if not ignore_errors:  # what the real rmtree does with a locked file
            raise PermissionError(32, "The process cannot access the file")

    monkeypatch.setattr(shutil, "rmtree", locked)
    with pytest.raises(OSError):
        bw_speech.remove_model(model)


class _Choice:
    def __init__(self, picks: list[int]) -> None:
        self._picks = picks

    def __call__(self, *_a: object, **_k: object) -> _Choice:
        return self

    def GetSelection(self) -> int:  # noqa: N802 - wx naming
        return self._picks.pop(0)

    def Destroy(self) -> None:  # noqa: N802 - wx naming
        pass


def test_the_command_reports_a_failed_removal(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.ui.main_frame_bw import BwSpeechMixin

    spec = bw_speech.get_model("whisper-base")
    assert spec is not None
    models = bw_speech.list_models()
    monkeypatch.setattr(bw_speech, "downloaded_model_ids", lambda: {spec.id})

    def locked(_spec: object) -> bool:
        raise PermissionError(32, "The process cannot access the file")

    monkeypatch.setattr(bw_speech, "remove_model", locked)
    # quick action 1 = Choose model manually; then the model; then action 1 = Remove.
    choice = _Choice([1, [m.id for m in models].index(spec.id), 1])
    wx = SimpleNamespace(SingleChoiceDialog=choice, ID_OK=5100, ID_CANCEL=5101)
    host = SimpleNamespace(_wx=wx, frame=object(), statuses=[])
    host._show_modal_dialog = lambda _d, _t: wx.ID_OK
    host._set_status = host.statuses.append

    BwSpeechMixin.open_bw_model_manager(host)  # type: ignore[arg-type]

    assert host.statuses and host.statuses[-1].startswith(f"Could not remove {spec.name}")
