"""The Radio directory can be used without the optional tuning transport."""

from decimal import Decimal
from types import ModuleType

import pytest

from quill.io import radio_receivers


def test_optional_tuning_transport_absence_reports_unavailable(monkeypatch):
    def missing(name):
        assert name == "websockets.sync.client"
        raise ModuleNotFoundError(name)

    monkeypatch.setattr(radio_receivers, "import_module", missing)
    monkeypatch.setattr(
        radio_receivers, "websocket_connect", radio_receivers._load_websocket_connect()
    )
    monkeypatch.setattr(radio_receivers, "fm_dx_guest_access", lambda _: "allowed")
    with pytest.raises(RuntimeError, match="WebSocket tuning transport is unavailable"):
        radio_receivers.fm_dx_tune("https://receiver.example", Decimal("95.5"))


def test_optional_tuning_transport_keeps_connector(monkeypatch):
    client = ModuleType("websockets.sync.client")
    connector = object()
    client.connect = connector
    monkeypatch.setattr(radio_receivers, "import_module", lambda _: client)
    assert radio_receivers._load_websocket_connect() is connector
