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
