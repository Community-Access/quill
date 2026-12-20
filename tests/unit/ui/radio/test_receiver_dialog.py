"""Radio Receiver discovery dialog contracts."""

from unittest.mock import Mock

import wx

from quill.core.radio.receivers import ReceiverAccess, ReceiverType, RemoteReceiver
from quill.ui.radio.receiver_dialog import RadioReceiverDialog, access_text, result_label


def test_receiver_row_order_and_access_words() -> None:
    receiver = RemoteReceiver(
        identity="https://example.org/",
        name="South Mountain",
        location="Phoenix",
        country="United States",
        receiver_type=ReceiverType.FM_DX,
        address="https://example.org/",
        website="https://example.org/",
        source="FM-DX server directory",
        access=ReceiverAccess.LISTEN_ONLY,
    )
    assert result_label(receiver) == ("South Mountain, Phoenix, FM-DX, listen only")
    assert access_text(ReceiverAccess.UNKNOWN) == "access unknown"


def test_receiver_dialog_has_no_preview_or_playback_action(wx_session_app, monkeypatch):
    frame = wx.Frame(None)
    dialog = RadioReceiverDialog(frame, Mock(), announce=Mock())
    labels = [dialog._refresh.GetLabel(), dialog._manual.GetLabel(), dialog._website.GetLabel()]
    assert "Refresh" in labels
    assert "Open Receiver Website" in labels
    assert all("Play" not in label for label in labels)
    dialog.Destroy()
    frame.Destroy()
