"""Check each Cast feed command is offered once and invokes its original handler."""

from unittest.mock import Mock

from quill.core.commands import CommandRegistry
from quill.ui.podcasts.palette_commands import register_podcast_commands


def test_feed_commands_register_once_and_run(monkeypatch):
    registry = CommandRegistry()
    register = Mock(wraps=registry.try_register)
    monkeypatch.setattr(registry, "try_register", register)
    host = Mock(commands=registry)
    host._binding_for.return_value = None
    register_podcast_commands(host)

    ids = [call.args[0] for call in register.call_args_list]
    for command_id, handler in (
        ("podcasts.check_all_feeds", host.podcast_check_all_feeds),
        ("podcasts.stop_feed_checks", host.podcast_stop_feed_checks),
    ):
        assert ids.count(command_id) == 1
        registry.run(command_id)
        handler.assert_called_once_with()
