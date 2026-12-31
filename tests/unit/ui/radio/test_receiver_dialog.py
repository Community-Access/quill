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


class _KeyEvent:
    def __init__(self, code: int, *, control: bool = False) -> None:
        self._code, self._control, self.skipped = code, control, False

    def GetKeyCode(self) -> int:  # noqa: N802 - wx's name
        return self._code

    def ControlDown(self) -> bool:  # noqa: N802
        return self._control

    def Skip(self) -> None:  # noqa: N802
        self.skipped = True


def _live_session(receiver):
    from types import SimpleNamespace
    from unittest.mock import Mock

    session = Mock()
    session.listening = True
    session.receiver = receiver
    session.dial = SimpleNamespace(frequency_mhz=__import__("decimal").Decimal("99.1"))
    session.dial_text.return_value = "99.1"
    session.khz_dial = False
    session.mode = ""
    return session


def test_listen_and_stop_buttons_drive_the_session(wx_session_app):
    from unittest.mock import Mock

    receiver = RemoteReceiver(
        identity="https://r.example",
        name="R",
        location="",
        country="",
        receiver_type=ReceiverType.FM_DX,
        address="https://r.example",
        website="https://r.example",
        source="t",
    )
    session = Mock()
    session.listening = False
    frame = wx.Frame(None)
    announce = Mock()
    dialog = RadioReceiverDialog(frame, Mock(), announce=announce, session=session)
    dialog._listen.listen.Command(wx.CommandEvent(wx.EVT_BUTTON.typeId))
    announce.assert_called_with("Select a receiver first.")
    dialog._selected = receiver
    dialog._listen.listen.Command(wx.CommandEvent(wx.EVT_BUTTON.typeId))
    session.listen.assert_called_once_with(receiver, parent=dialog)
    dialog._listen.stop.Command(wx.CommandEvent(wx.EVT_BUTTON.typeId))
    session.stop.assert_called_once()
    assert dialog._listen.listen.GetLabel() == "&Listen"
    dialog.Destroy()
    frame.Destroy()


def test_frequency_box_arrows_step_the_live_dial(wx_session_app):
    from unittest.mock import Mock

    receiver = RemoteReceiver(
        identity="https://r.example",
        name="R",
        location="",
        country="",
        receiver_type=ReceiverType.FM_DX,
        address="https://r.example",
        website="https://r.example",
        source="t",
    )
    session = _live_session(receiver)
    frame = wx.Frame(None)
    dialog = RadioReceiverDialog(frame, Mock(), announce=Mock(), session=session)
    dialog._selected = receiver
    controls = dialog._listen
    controls._on_key(_KeyEvent(wx.WXK_UP))
    session.step.assert_called_with(1)
    controls._on_key(_KeyEvent(wx.WXK_DOWN))
    session.step.assert_called_with(-1)
    controls._on_key(_KeyEvent(wx.WXK_PAGEUP))
    session.step.assert_called_with(1, big=True)
    controls._on_key(_KeyEvent(wx.WXK_END, control=True))
    session.edge.assert_called_with(high=True)
    assert dialog._frequency.GetValue() == "99.1"
    plain_home = _KeyEvent(wx.WXK_HOME)
    controls._on_key(plain_home)  # Home alone still moves the caret in the text box
    assert plain_home.skipped
    dialog.Destroy()
    frame.Destroy()


def test_arrows_do_nothing_when_not_listening_to_the_highlighted_receiver(wx_session_app):
    from unittest.mock import Mock

    receiver = RemoteReceiver(
        identity="https://r.example",
        name="R",
        location="",
        country="",
        receiver_type=ReceiverType.FM_DX,
        address="https://r.example",
        website="https://r.example",
        source="t",
    )
    session = Mock()
    session.listening = False
    frame = wx.Frame(None)
    dialog = RadioReceiverDialog(frame, Mock(), announce=Mock(), session=session)
    dialog._selected = receiver
    event = _KeyEvent(wx.WXK_UP)
    dialog._listen._on_key(event)
    session.step.assert_not_called()
    assert event.skipped
    dialog.Destroy()
    frame.Destroy()


def test_a_kiwi_receiver_offers_shortwave_modes_and_reads_bare_numbers_as_khz(wx_session_app):
    from decimal import Decimal
    from unittest.mock import Mock

    kiwi = RemoteReceiver(
        identity="https://k.example",
        name="K",
        location="",
        country="",
        receiver_type=ReceiverType.KIWI_SDR,
        address="https://k.example",
        website="https://k.example",
        source="t",
    )
    session = _live_session(kiwi)
    session.khz_dial = True
    session.mode = "usb"
    session.dial_text.return_value = "7200"
    frame = wx.Frame(None)
    dialog = RadioReceiverDialog(frame, Mock(), announce=Mock(), session=session)
    dialog._rows = (kiwi,)
    dialog._results.Set(["K"])
    dialog._results.SetSelection(0)
    dialog._show_selected()
    assert list(dialog._mode.GetStrings()) == [
        "AM", "AMN", "SAM", "USB", "LSB", "CW", "CWN", "NBFM"
    ]  # fmt: skip
    dialog._mode.SetValue("LSB")
    dialog._frequency.SetValue("7200")
    dialog._apply_frequency()
    session.tune_to.assert_called_once_with(Decimal("7.2"), "LSB")
    assert dialog._frequency.GetValue() == "7200"
    assert dialog._mode.GetValue() == "USB"  # the dial's own mode is shown after a tune
    dialog.Destroy()
    frame.Destroy()


def test_receiver_refresh_survives_reopening_without_connecting(
    wx_session_app, monkeypatch, tmp_path
):
    from quill.core.radio.receivers import ReceiverCache
    from quill.ui.radio import receiver_dialog

    monkeypatch.setattr(receiver_dialog, "app_data_dir", lambda: tmp_path)
    listing = RemoteReceiver(
        identity="https://receiver.example",
        name="Saved listing",
        location="",
        country="",
        receiver_type=ReceiverType.FM_DX,
        address="https://receiver.example",
        website="https://receiver.example",
        source="test directory",
        access=ReceiverAccess.ALLOWED,
    )
    session, tasks = Mock(), Mock()
    session.listening = False
    frame = wx.Frame(None)
    dialog = RadioReceiverDialog(frame, tasks, announce=Mock(), session=session)
    reopened = None
    try:
        fresh = ReceiverCache((listing,))
        dialog._received_refresh((fresh, fresh.receivers))
        reopened = RadioReceiverDialog(frame, tasks, announce=Mock(), session=session)
        assert reopened._selected is not None
        assert reopened._selected.name == "Saved listing"
        assert reopened._selected.access == ReceiverAccess.UNKNOWN
        tasks.submit.assert_not_called()
        session.listen.assert_not_called()
    finally:
        if reopened is not None:
            reopened.Destroy()
        dialog.Destroy()
        frame.Destroy()


class _Choice:
    """Stands in for the kind chooser: answers OK with a fixed row."""

    def __init__(self, row: int) -> None:
        self._row = row

    def __call__(self, *_a, **_k):
        return self

    def SetSelection(self, _row):  # noqa: N802
        return None

    def GetSelection(self) -> int:  # noqa: N802
        return self._row

    def Destroy(self) -> None:  # noqa: N802
        return None


class _Entry:
    def __init__(self, answers):
        self._answers = list(answers)
        self._current = ""

    def __call__(self, *_a, **_k):
        self._current = self._answers.pop(0)
        return self

    def GetValue(self) -> str:  # noqa: N802
        return self._current

    def Destroy(self) -> None:  # noqa: N802
        return None


def test_add_manual_receiver_asks_which_kind_and_keeps_it(wx_session_app, monkeypatch, tmp_path):
    monkeypatch.setattr("quill.ui.radio.receiver_dialog.app_data_dir", lambda: tmp_path)
    frame = wx.Frame(None)
    session = Mock()
    dialog = RadioReceiverDialog(frame, Mock(), announce=Mock(), session=session)
    monkeypatch.setattr(wx, "SingleChoiceDialog", _Choice(2))  # OpenWebRX
    monkeypatch.setattr(wx, "TextEntryDialog", _Entry(["https://owrx.example/", "Hill"]))
    monkeypatch.setattr(
        "quill.ui.radio.receiver_dialog.show_modal_dialog", lambda *_a, **_k: wx.ID_OK
    )
    dialog._add_manual()
    added = [r for r in dialog._cache.receivers if r.name == "Hill"]
    assert added and added[0].receiver_type is ReceiverType.OPENWEBRX
    session.note_receivers.assert_called_once()
    dialog.Destroy()
    frame.Destroy()


def test_openwebrx_profile_help_and_explicit_website_route(wx_session_app, monkeypatch):
    receiver = RemoteReceiver(
        "https://example.org/",
        "Test",
        "",
        "",
        ReceiverType.OPENWEBRX,
        "https://example.org/",
        "https://example.org/",
        "test",
    )
    launch = Mock(return_value=True)
    monkeypatch.setattr(wx, "LaunchDefaultApplication", launch)
    frame = wx.Frame(None)
    dialog = RadioReceiverDialog(frame, Mock(), announce=Mock())
    try:
        dialog._rows = [receiver]
        dialog._results.Set(["Test"])
        dialog._results.SetSelection(0)
        dialog._show_selected()
        assert "interrupt other listeners" in dialog._details.GetValue()
        assert "Open Receiver Website" in dialog._details.GetValue()
        launch.assert_not_called()
        dialog._website.Command(wx.CommandEvent(wx.EVT_BUTTON.typeId))
        launch.assert_called_once_with(receiver.website)
    finally:
        dialog.Destroy()
        frame.Destroy()


def test_new_directory_types_show_notes_and_use_browser_without_connecting(
    wx_session_app, monkeypatch, tmp_path
):
    from quill.core.radio.receivers import ReceiverCache
    from quill.ui.radio import receiver_dialog

    monkeypatch.setattr(receiver_dialog, "app_data_dir", lambda: tmp_path)
    launch = Mock(return_value=True)
    monkeypatch.setattr(wx, "LaunchDefaultApplication", launch)
    rows = tuple(
        RemoteReceiver(
            identity=f"https://{label}.example.org",
            name=label,
            location="Tucson",
            country="US",
            receiver_type=kind,
            address=f"https://{label}.example.org",
            website=f"https://{label}.example.org",
            source="Test directory",
            operator_notes="Antenna: dipole; Equipment: RX888",
        )
        for label, kind in (("Uber", ReceiverType.UBER_SDR), ("Phantom", ReceiverType.PHANTOM_SDR))
    )
    frame = wx.Frame(None)
    session, tasks = Mock(), Mock()
    dialog = RadioReceiverDialog(frame, tasks, announce=Mock(), session=session)
    try:
        cache = ReceiverCache(rows)
        dialog._received_refresh((cache, rows))
        dialog._type.SetValue("PhantomSDR")
        dialog._apply_filters()
        assert len(dialog._rows) == 1
        assert "Antenna: dipole" in dialog._details.GetValue()
        assert "Native listening and tuning are not verified" in dialog._details.GetValue()
        assert not dialog._listen.listen.IsEnabled()
        assert dialog._website.IsEnabled()
        session.listen.assert_not_called()
        launch.assert_not_called()
        dialog._open_website()
        launch.assert_called_once_with("https://Phantom.example.org")
        session.listen.assert_not_called()
    finally:
        dialog.Destroy()
        frame.Destroy()
