"""Cancelling the Describe Image style picker must not send the image again (#4690 row 3)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui.main_frame_image import ImageCaptureMixin
from quill.ui.ocr_review_dialog import OcrReviewDialog


def test_picker_cancel_reshows_review_without_resubmitting(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent: list[str] = []
    monkeypatch.setattr("quill.core.ai.model_manager.load_ai_enabled", lambda: True)
    monkeypatch.setattr(
        "quill.core.settings.load_settings",
        lambda: SimpleNamespace(
            vision_default_prompt_style="x",
            vision_prompt_picker_enabled=False,
            vision_disabled_builtin_styles=[],
            vision_custom_prompts=[],
            vision_builtin_overrides={},
        ),
    )
    monkeypatch.setattr(
        "quill.core.ai.vision_prompts.resolve_prompt_text", lambda *a, **k: "prompt"
    )
    monkeypatch.setattr("quill.core.ai.vision.describe_image", lambda *a, **k: "unused")

    def fake_run(wx, frame, title, message, work):
        sent.append("submitted")
        return ("A cat on a sofa.", None), None, False

    monkeypatch.setattr("quill.ui.cancellable_progress.run_cancellable", fake_run)
    choices = iter([OcrReviewDialog.ID_RETRY, OcrReviewDialog.ID_DISCARD])
    shown: list[str] = []

    class FakeReview:
        ID_RETRY = OcrReviewDialog.ID_RETRY
        ID_INSERT = OcrReviewDialog.ID_INSERT
        ID_COPY = OcrReviewDialog.ID_COPY

        def __init__(self, parent, title, text, **kw):  # noqa: ANN001, ANN003
            shown.append(text)

        def show_modal(self, **kw):  # noqa: ANN003
            return next(choices)

    monkeypatch.setattr("quill.ui.ocr_review_dialog.OcrReviewDialog", FakeReview)
    status: list[str] = []
    host = SimpleNamespace(
        _wx=SimpleNamespace(ICON_INFORMATION=1, OK=2, ICON_ERROR=4),
        frame=object(),
        _show_message_box=lambda *a, **k: 0,
        _set_status=status.append,
        _announce=lambda m: None,
        _ai_require_connection=lambda _what: ("conn", "key"),
        _pick_image_source=lambda _t: "picture.png",
        _show_style_picker=lambda *a, **k: None,  # the user cancels the picker
        _region_tracker=SimpleNamespace(enter=None, exit=None),
        editor=SimpleNamespace(SetFocus=lambda: None),
    )
    ImageCaptureMixin.describe_image_with_ai(host)
    assert sent == ["submitted"]  # one send only
    assert shown == ["A cat on a sofa.", "A cat on a sofa."]
    assert status[-1] == "Image description discarded"


def test_review_dialog_accepts_the_retry_arguments_describe_image_passes(
    wx_session_app,
) -> None:
    """Describe Image passed allow_retry/text_label to a dialog that rejected them (TypeError)."""
    import wx

    parent = wx.Frame(None)
    review = OcrReviewDialog(
        parent, "Describe Image", "A cat.", allow_retry=True, text_label="Image description"
    )
    assert review.text_ctrl.GetValue() == "A cat."
    assert any(
        isinstance(c, wx.Button) and c.GetId() == OcrReviewDialog.ID_RETRY
        for c in review.dialog.GetChildren()[0].GetChildren()
    )
    plain = OcrReviewDialog(parent, "OCR", "text")
    assert not any(
        isinstance(c, wx.Button) and c.GetId() == OcrReviewDialog.ID_RETRY
        for c in plain.dialog.GetChildren()[0].GetChildren()
    )
    review.dialog.Destroy()
    plain.dialog.Destroy()
    parent.Destroy()
