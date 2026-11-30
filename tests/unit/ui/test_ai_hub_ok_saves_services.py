"""#3517: OK on the AI Hub keeps what was typed on the Services tab."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui.ai_hub_dialog import AIHubDialog


class _Ctl:
    def __init__(self, value: object) -> None:
        self.value = value

    def GetValue(self) -> object:  # noqa: N802
        return self.value

    def GetSelection(self) -> int:  # noqa: N802
        return int(self.value)  # type: ignore[call-overload]


def _dialog(monkeypatch: pytest.MonkeyPatch, *, endpoint: str = "https://www.datalab.to"):
    saves: list[str] = []
    announced: list[str] = []
    fake = SimpleNamespace(
        _lite_mode=False,
        _wx=SimpleNamespace(ID_OK=5100),
        _datalab_enabled_cb=_Ctl(False),
        _datalab_key_ctrl=_Ctl(""),
        _datalab_endpoint_ctrl=_Ctl("https://www.datalab.to"),
        _datalab_mode_ctrl=_Ctl(1),
        _datalab_output_ctrl=_Ctl(0),
        _datalab_paginate_cb=_Ctl(False),
        _auphonic_token_ctrl=_Ctl(""),
        _auphonic_saved="",
        _sessions_panel=SimpleNamespace(save_preferences=lambda: True),
        _deepgram_key_ctrl=_Ctl(""),
        _max_speakers_spin=_Ctl(0),
        _inst_editor=_Ctl(""),
        _img_editor=_Ctl(""),
        _instructions={},
        _vision_overrides={},
        _vision_disabled=set(),
        _selected_inst_task_id=lambda: "",
        _selected_img_style_id=lambda: "",
        _announce=announced.append,
        dialog=SimpleNamespace(EndModal=lambda code: saves.append(f"end:{code}")),
        _services_status=SimpleNamespace(SetLabel=lambda _t: None),
        _notebook=SimpleNamespace(
            GetPageCount=lambda: 0, GetPageText=lambda _i: "", SetSelection=lambda _i: None
        ),
    )
    for name in (
        "_services_values",
        "_services_snapshot",
        "_services_dirty",
        "_persist_services",
        "_persist_auphonic_token",
        "_select_tab",
        "_refresh_services_status",
    ):
        setattr(fake, name, getattr(AIHubDialog, name).__get__(fake))
    fake._services_saved = fake._services_snapshot()
    import quill.core.datalab_ocr as ocr
    import quill.core.live_settings as live
    import quill.platform.windows.credential_manager as cm
    import quill.ui.ai_hub_dialog as mod

    monkeypatch.setattr(ocr, "save_datalab_api_key", lambda key: saves.append(f"key:{key}") or True)
    monkeypatch.setattr(ocr, "load_datalab_api_key", lambda: "")
    monkeypatch.setattr(live, "change_and_save", lambda fn: saves.append("settings"))
    monkeypatch.setattr(
        cm, "save_generic_credential", lambda *a, **k: saves.append(f"token:{a[1]}")
    )
    monkeypatch.setattr(mod, "_save_deepgram_key", lambda _k: None)
    monkeypatch.setattr(mod, "_save_deepgram_max_speakers", lambda _v: None)
    monkeypatch.setattr(mod, "spin_value", lambda c: c.GetValue())
    import quill.core.ai.custom_instructions as ci

    monkeypatch.setattr(ci, "save_instructions", lambda _i: None)
    fake._on_ok = AIHubDialog._on_ok.__get__(fake)
    return fake, saves, announced


def test_ok_saves_unsaved_service_settings_and_token(monkeypatch: pytest.MonkeyPatch) -> None:
    fake, saves, _ = _dialog(monkeypatch)
    fake._datalab_enabled_cb.value = True
    fake._datalab_key_ctrl.value = "sekret"
    fake._auphonic_token_ctrl.value = "tok"
    fake._on_ok(None)
    assert "key:sekret" in saves
    assert "token:tok" in saves
    assert saves[-1] == "end:5100"


def test_ok_with_bad_endpoint_refuses_to_close(monkeypatch: pytest.MonkeyPatch) -> None:
    fake, saves, announced = _dialog(monkeypatch)
    fake._datalab_endpoint_ctrl.value = "http://insecure"
    fake._on_ok(None)
    assert "end:5100" not in saves
    assert any("https://" in a for a in announced)


def test_ok_without_service_edits_touches_no_vault(monkeypatch: pytest.MonkeyPatch) -> None:
    fake, saves, _ = _dialog(monkeypatch)
    fake._on_ok(None)
    assert not any(s.startswith(("key:", "token:")) for s in saves)
