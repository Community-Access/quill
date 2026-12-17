"""Source contracts for the AI Hub Services tab (OCR PRD §8–§10).

Headless CI cannot import wx, so these pin the wiring that keeps the
customer-facing services surface honest: the tab exists, the API key goes to
the credential vault (never a settings file), Test Connection uploads
nothing, every provider link announces that it opens in the browser, the
service summary excludes the key, and the endpoint stays HTTPS-only.
"""

from __future__ import annotations

from pathlib import Path


def _source() -> str:
    return Path("quill/ui/ai_hub_dialog.py").read_text(encoding="utf-8")


def test_services_tab_is_registered_in_the_notebook() -> None:
    source = _source()
    assert "_build_services_tab" in source
    assert 'str(_("Services"))' in source


def _services_body() -> str:
    source = _source()
    start = source.index("def _build_services_tab")
    end = source.index("def _build_audio_tab")
    return source[start:end]


def test_api_key_goes_to_the_credential_vault_not_settings() -> None:
    body = _services_body()
    assert "save_datalab_api_key" in body
    assert "load_datalab_api_key" in body
    # The key must never be written onto the Settings object.
    assert "datalab_api_key" not in Path("quill/core/settings.py").read_text(encoding="utf-8")


def test_test_connection_never_uploads_a_document() -> None:
    body = _services_body()
    assert "no document is uploaded" in body


def test_every_provider_link_announces_the_browser() -> None:
    body = _services_body()
    assert "(opens in your browser)" in body
    for link_key in ("website", "api_keys", "pricing", "privacy", "docs", "file_types"):
        assert f'"{link_key}"' in body


def test_service_summary_excludes_the_key() -> None:
    body = _services_body()
    assert "API key value: Not included" in body


def test_endpoint_is_https_only() -> None:
    body = _services_body()
    assert "https://" in body
    assert "must start with https://" in body


def test_consent_is_described_as_every_time() -> None:
    body = _services_body()
    assert "asking you first, every time" in body or "consent" in body.lower()


def test_ai_hub_reload_folds_datalab_settings_back_into_the_live_object() -> None:
    frame = Path("quill/ui/main_frame.py").read_text(encoding="utf-8")
    start = frame.index("def open_ai_hub(")
    body = frame[start : frame.index("def open_ocr_service_settings")]
    for field_name in (
        "datalab_enabled",
        "datalab_endpoint",
        "datalab_mode",
        "datalab_output",
        "datalab_paginate",
    ):
        assert field_name in body


def test_audio_tab_has_a_visible_label_before_the_read_only_directions() -> None:
    """Windows gets the edit's name from the preceding static text in z-order."""
    from types import SimpleNamespace
    from unittest.mock import MagicMock

    from quill.ui.ai_hub_dialog import AIHubDialog

    wx = MagicMock()
    wx.TE_MULTILINE, wx.TE_READONLY = 1, 2
    controls: list[tuple[str, object, str]] = []

    def label(parent, *, label):
        controls.append(("label", parent, label))
        return MagicMock()

    def directions(parent, *, value, style):
        assert style == wx.TE_MULTILINE | wx.TE_READONLY
        controls.append(("directions", parent, value))
        return MagicMock()

    wx.StaticText.side_effect = label
    wx.TextCtrl.side_effect = directions
    panel = AIHubDialog._build_audio_tab(SimpleNamespace(_wx=wx, _notebook=object()))
    assert controls[0] == ("label", panel, "Recording and dictation settings")
    assert controls[1][:2] == ("directions", panel)
    assert len(controls) == 2
    assert "Shift+F5" in controls[1][2]
    assert "Deepgram" in controls[1][2]
    assert "Alt+V" in controls[1][2]
    assert "Alt+S" in controls[1][2]
    wx.Button.assert_not_called()


def test_advanced_privacy_text_distinguishes_recording_approval_from_cloud_ai() -> None:
    from types import SimpleNamespace
    from unittest.mock import MagicMock

    from quill.ui.ai_hub_dialog import AIHubDialog

    for app in ("QUILL", "QUILL Lite"):
        wx = MagicMock()
        AIHubDialog._build_advanced_tab(
            SimpleNamespace(
                _wx=wx, _notebook=object(), _app_name=app, _lite_mode=app == "QUILL Lite"
            )
        )
        notice = str(wx.StaticText.call_args_list[0].kwargs["label"])
        assert app in notice
        assert "Recordings need separate permission." in notice
        assert "offline model keeps your audio here" in notice
        assert "Translate Audio" not in notice
