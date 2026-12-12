"""Offline checks through the commands used by three Windows feedback reports."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

wx = pytest.importorskip("wx")


@pytest.mark.parametrize(
    "error",
    [wx.wxAssertionError("m_hDWP in EndRepositioningChildren"), RuntimeError("closed")],
)
def test_queued_status_survives_unavailable_layout_and_refreshes_again(
    monkeypatch, wx_call_after, error
):
    from quill.ui import main_frame_statusbar as bar

    host = bar.StatusBarMixin()
    status = Mock()
    status.Layout.side_effect = [error, None]
    button = Mock()
    spoken = []
    queued = []
    wx_call_after(lambda fn, *args: queued.append((fn, args)))
    monkeypatch.setattr(bar, "sync_native_status_bar", Mock())
    monkeypatch.setattr(bar, "announce", spoken.append)
    host._wx = SimpleNamespace(CallLater=Mock())
    host._STATUS_BAR_LABELS = {"message": "Message"}
    host._statusbar_cells = [bar._StatusBarCell("message", button)]
    host._record_spoken = Mock()
    host._statusbar_button_label = lambda item: host._status_message
    host._statusbar_help_text = lambda item: ""
    host.settings = SimpleNamespace(announcement_throttle_ms=0)
    host.statusbar = status
    for message in ("Opening", "Ready"):
        wx.CallAfter(host._set_status, message)
    for fn, args in queued:
        fn(*args)
    assert status.Layout.call_count == 2
    assert spoken == ["Opening", "Ready"]
    button.SetLabel.assert_called_with("Ready")


@pytest.mark.parametrize("provider", ["gemini", "openrouter"])
def test_add_provider_distinguishes_retired_model_from_account_restriction(
    monkeypatch, wx_call_after, provider, quill_data_dir
):
    from quill.core import assistant_ai
    from quill.core.ai import providers
    from quill.ui import ai_setup_wizard as setup

    # The only external boundaries are replaced. Drive the real Add handler,
    # setup probe, provider backend, model selection and result handler.
    asked, listed, saved, consent, status = [], [], [], [], []
    option = SimpleNamespace(id=provider, name=provider, local=False)
    wizard = setup.AISetupWizard.__new__(setup.AISetupWizard)
    wizard._busy = False
    wizard._available_providers = lambda: [option]
    wizard._provider_choice = SimpleNamespace(GetSelection=lambda: 0)
    wizard._consent_cb = SimpleNamespace(GetValue=lambda: True)
    wizard._key_ctrl = SimpleNamespace(GetValue=lambda: "synthetic")
    wizard._alive = lambda: True
    wizard._render = Mock()
    wizard._added = []
    wizard._set_status = status.append
    wx_call_after()
    monkeypatch.setattr(setup.ob, "remember_provider_key", lambda p, k: saved.append(p))
    monkeypatch.setattr(setup.ob, "grant_provider_consent", consent.append)
    monkeypatch.setattr(
        setup,
        "threading",
        SimpleNamespace(Thread=lambda target, **kw: SimpleNamespace(start=target)),
    )

    def respond(endpoint, headers, body, provider, **kwargs):
        asked.append(endpoint)
        if provider == "gemini" and "gemini-3.5-flash" in endpoint:
            return "ok", None
        detail = (
            "This models/gemini-2.5-flash is no longer available to new users."
            if provider == "gemini"
            else "This workspace is restricted to BYOK capacity, please add provider keys at "
            "https://openrouter.ai/settings/integrations"
        )
        return None, assistant_ai._FetchError("http_error", detail, 404, None)

    def available(*args, **kwargs):
        listed.append(provider)
        return ["models/gemini-3.5-flash"], None

    if provider == "gemini":
        monkeypatch.setattr(providers, "default_model_for_provider", lambda p: "gemini-2.5-flash")
    monkeypatch.setattr(assistant_ai, "_post_chat", respond)
    monkeypatch.setattr(assistant_ai, "list_assistant_models", available)
    wizard._verify_and_add()
    assert not wizard._busy
    if provider == "gemini":
        assert listed == ["gemini"]
        assert len(asked) == 2 and "gemini-3.5-flash" in asked[-1]
        assert saved == consent == ["gemini"]
        assert wizard._added == [("gemini", "gemini")]
    else:
        assert len(asked) == 1 and not listed
        assert not (saved or consent or wizard._added)
        assert "openrouter.ai/settings/integrations" in status[-1]


def test_original_report_command_opens_the_shared_support_dialog(monkeypatch):
    from quill.ui import support_dialog
    from quill.ui.main_frame_diagnostics import DiagnosticsMixin

    show = Mock()
    monkeypatch.setattr(support_dialog._SupportDialog, "show", show)
    DiagnosticsMixin.report_bug(SimpleNamespace())
    show.assert_called_once()
