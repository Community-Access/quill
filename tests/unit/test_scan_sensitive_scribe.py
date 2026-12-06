from types import SimpleNamespace
from unittest.mock import Mock

from quill.apps.scan_scribe import ScanScribeMixin


def test_sensitive_page_command_and_direct_callback_stop_before_save_or_service():
    host = ScanScribeMixin()
    host.current = SimpleNamespace(pair_id="fictional")
    host.say = Mock()
    host.save = Mock()
    host._scribe = Mock()
    assert not host.current_page_scribe_allowed()
    _, _, command = host.scribe_file_commands()[0]
    command()
    host.convert_with_scribe(True)
    assert host.say.call_count == 2
    host.save.assert_not_called()
    host._scribe.assert_not_called()
    host.current = SimpleNamespace()
    assert host.current_page_scribe_allowed()


def test_no_page_is_silent_and_ordinary_page_reaches_the_service_check(monkeypatch):
    import quill.apps.scan_scribe as scan_scribe

    host = ScanScribeMixin()
    host.say = Mock()
    host.save = Mock()
    host.current = None
    host.convert_with_scribe(True)
    host.say.assert_not_called()
    host.current = SimpleNamespace(pair_id="")
    monkeypatch.setattr(scan_scribe, "unavailable_reason", lambda _name: "Fictional reason.")
    host.convert_with_scribe(True)
    host.say.assert_called_once_with("Fictional reason.")
    host.save.assert_not_called()
