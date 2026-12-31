"""Synthetic session regression: fresh consent, no confirmed dial or automatic scan."""

from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.radio.receiver_adapter import PreparedReceiver
from quill.core.radio.receiver_bridge import confirmed_phantom_bridge, confirmed_uber_bridge
from quill.core.radio.receiver_dial import remember_consent
from quill.core.radio.receivers import (
    ReceiverAccess,
    ReceiverLiveState,
    ReceiverType,
    RemoteReceiver,
)
from quill.io.receiver_bridge import PhantomBridgeAdapter, UberBridgeAdapter
from quill.ui.radio.receiver_listening import ReceiverListening


@pytest.mark.parametrize(
    ("receiver_type", "confirm", "adapter"),
    [
        (ReceiverType.PHANTOM_SDR, confirmed_phantom_bridge, PhantomBridgeAdapter),
        (ReceiverType.UBER_SDR, confirmed_uber_bridge, UberBridgeAdapter),
    ],
)
def test_bridge_session_requires_fresh_consent_and_never_sets_dial(
    monkeypatch, tmp_path, wx_call_after, receiver_type, confirm, adapter
):
    wx_call_after()
    addr = "https://phantom.example.org"
    row = RemoteReceiver(
        addr, "Remote", "", "", receiver_type, addr, addr, "Manual public receiver entry"
    )
    row = confirm(row, Decimal("7.1"), "LSB")
    remember_consent(tmp_path, row.identity)  # Previous unrelated session approval cannot apply.
    close = Mock()
    prepared = PreparedReceiver(
        ReceiverAccess.LISTEN_ONLY,
        ReceiverLiveState(None),
        None,
        "http://127.0.0.1/relay",
        None,
        close=close,
    )
    native = Mock(return_value=prepared)
    monkeypatch.setattr(adapter, "prepare", native)
    consent = Mock(return_value=(False, True))
    said = []
    controller = SimpleNamespace(
        state=SimpleNamespace(station=None, state=SimpleNamespace(name="STOPPED"))
    )

    def play(station):
        controller.state = SimpleNamespace(station=station, state=SimpleNamespace(name="PLAYING"))

    controller.play_station = play
    controller.stop = Mock()

    def submit(name, work, on_success, on_failure):
        on_success(name, work())

    host = SimpleNamespace(
        _announce=said.append,
        _task_manager=SimpleNamespace(submit=submit),
        _radio_controller=controller,
        frame=None,
        _safe_mode=False,
    )
    session = ReceiverListening(host, ask_consent=consent, data_dir=tmp_path)
    assert not session.listen(row)
    native.assert_not_called()
    consent.return_value = (True, True)
    assert session.listen(row)
    assert consent.call_count == 2
    assert native.call_count == 1
    assert session.listening and session.dial is None
    assert any("frequency is unconfirmed" in line for line in said)
    assert not session.tune_to(Decimal("7.2"))
    session.stop()
    close.assert_called_once()
