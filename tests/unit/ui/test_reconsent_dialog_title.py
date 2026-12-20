"""The re-consent dialog carries its own title (#4690 row 28)."""

from __future__ import annotations

from types import SimpleNamespace

from quill.ui import main_frame_onboarding_flow as flow


class _Wx:
    ID_YES = 1
    ID_NO = 2
    YES_NO = 4
    ICON_INFORMATION = 8

    def __init__(self, captions: list[str]) -> None:
        captions_ref = captions

        class _Dialog:
            def __init__(self, parent, message, caption, style) -> None:
                captions_ref.append(caption)

            def SetYesNoLabels(self, *a) -> bool:  # noqa: N802
                return True

            def Destroy(self) -> bool:  # noqa: N802
                return True

        self.MessageDialog = _Dialog


def _run(reconsent: bool) -> list[str]:
    captions: list[str] = []
    host = flow.OnboardingFlowMixin()
    host._wx = _Wx(captions)
    host.frame = None
    host._trust_consent_status = SimpleNamespace(
        accepted=reconsent, needs_reconsent=reconsent, loaded_version=0
    )
    host._show_modal_dialog = lambda dialog, title: _Wx.ID_NO
    host._format_reconsent_deltas = lambda version: "- change"
    assert host._show_trust_consent_onboarding(force=True) is False
    return captions


def test_reconsent_uses_the_distinct_title() -> None:
    assert _run(True) == ["Trust and Privacy Consent"]


def test_first_consent_keeps_its_title() -> None:
    assert _run(False) == ["Trust, Privacy, and Responsible AI Use"]
