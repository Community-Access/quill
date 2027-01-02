"""Native review/commands; generated contacts only."""

from threading import Event
from types import SimpleNamespace

import pytest
from PIL import Image

wx = pytest.importorskip("wx")

from quill.apps.scan_cards import ScanCards  # noqa: E402
from quill.apps.scan_cards_review import FIELDS, CardReviewDialog  # noqa: E402
from quill.io.scanning.attempts import ScanRecognition  # noqa: E402
from quill.io.scanning.card_upright import CardReading  # noqa: E402
from quill.io.scanning.card_workflow import selected_contacts  # noqa: E402
from quill.io.scanning.options import ScanOptions  # noqa: E402
from quill.io.scanning.recognition import Preferences  # noqa: E402


def test_entry_is_off_by_default():
    spoken = []
    standin = SimpleNamespace(options=ScanOptions(), busy=False, say=spoken.append)
    ScanCards.business_cards(standin)
    assert "Enable Business Cards" in spoken[0]


def test_review_focus_order_and_no_unreviewed_export(wx_session_app):
    host = wx.Frame(None)
    host._announce = lambda message: None
    reading = CardReading(
        Image.new("RGB", (300, 150), "white"),
        ScanRecognition("synthetic", "Synthetic", "Name: Example User"),
        orientation_unsure=True,
    )
    dialog = CardReviewDialog(host, [reading, reading], Preferences(), "Found 2 cards.")
    try:
        assert list(dialog.fields) == [key for key, _label in FIELDS]
        assert all(control.GetHelpText() for control in dialog.fields.values())
        dialog.approve.SetValue(True)
        dialog.store()
        dialog.move(1)
        assert dialog.index == 1 and not dialog.approve.GetValue()
        with pytest.raises(ValueError, match="Review"):
            selected_contacts(dialog.drafts)
        dialog.skip.SetValue(True)
        dialog.store()
        assert len(selected_contacts(dialog.drafts)) == 1
        dialog.move(-1)
        assert dialog.approve.GetValue()
        dialog.fields["first_name"].SetValue("Corrected")
        assert not dialog.approve.GetValue()
        dialog.store()
        with pytest.raises(ValueError, match="Review"):
            selected_contacts(dialog.drafts)
        dialog.set_pending(Event())
        assert dialog.stop_button.IsShown()
        dialog.cancel_read()
        assert dialog.pending.is_set()
        dialog.set_pending(None)
    finally:
        dialog.Destroy()
        host.Destroy()


def test_every_suggested_field_is_named_as_the_review_names_it():
    from dataclasses import fields

    from quill.apps.scan_cards_review import evidence_lines
    from quill.io.scanning.contact_fields import Contact

    keys = [field.name for field in fields(Contact)]
    assert sorted(keys) == sorted(key for key, _label in FIELDS)
    lines = evidence_lines(dict.fromkeys(keys, "OCR text: check card")).splitlines()
    assert "Work phones: OCR text: check card" in lines
    assert len(lines) == len(keys) and not any("_" in line or "&" in line for line in lines)


@pytest.mark.parametrize(
    ("row", "whole", "count"),
    [(None, False, None), (4, False, 4), (None, True, None), (1, True, 1)],
)
def test_card_count_starts_at_not_sure(wx_session_app, monkeypatch, row, whole, count):
    from dataclasses import replace

    from quill.apps import scan_cards

    host = wx.Frame(None)
    captured = []
    for name, value in {
        "busy": False,
        "options": replace(ScanOptions(), experimental_business_cards=True),
        "ocr": Preferences(),
        "current": None,
        "say": captured.append,
        "capture_card_glass": lambda *args: captured.append(args[:2]),
    }.items():
        setattr(host, name, value)

    def answer(dialog, _title):
        choice = next(c for c in dialog.GetChildren() if isinstance(c, wx.Choice))
        assert choice.GetStringSelection() == "I am not sure"
        assert choice.GetCount() == 11 and choice.GetHelpText()
        if row is not None:
            choice.SetStringSelection(str(row))
        boxes = [c for c in dialog.GetChildren() if isinstance(c, wx.CheckBox)]
        boxes[0].SetValue(whole)
        return wx.ID_OK

    monkeypatch.setattr(scan_cards, "engine_available", lambda prefs: True)
    monkeypatch.setattr(scan_cards, "show_modal_dialog", answer)
    try:
        ScanCards.business_cards(host)
    finally:
        host.Destroy()
    assert captured == [(count, whole)]


def test_not_sure_reports_no_mismatch():
    from PIL import ImageDraw

    from quill.io.scanning.card_split import split_cards

    page = Image.new("RGB", (500, 300), "black")
    ImageDraw.Draw(page).rectangle((50, 50, 450, 250), fill="white")
    assert "Expected 2" in split_cards(page, expected_count=2).warning
    unsure = split_cards(page, expected_count=None)
    assert len(unsure.cards) == 1 and not unsure.warning
