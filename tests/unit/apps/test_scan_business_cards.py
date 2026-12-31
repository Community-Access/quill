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
