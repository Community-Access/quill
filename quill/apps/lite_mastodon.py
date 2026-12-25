"""QUILL Lite's adapter for Mastodon: QUILL's commands over one of its windows.

Every command is :class:`quill.ui.mastodon_commands.MastodonCommandsMixin`, the
class QUILL's main frame mixes in. This adapter only names what a QUILL Lite
window calls the six things that class asks its host for, and it has no
commands of its own (``tests/unit/ui/test_mastodon_shared_commands.py``).
Accounts and their sign-ins are the ones QUILL keeps, so an account added in
either editor is there in the other.
"""

from __future__ import annotations

from typing import Any

from quill.ui.mastodon_commands import MastodonCommandsMixin

__all__ = ["LiteMastodon"]


class LiteMastodon(MastodonCommandsMixin):
    """The shared Mastodon commands, hosted by one QUILL Lite window."""

    def __init__(self, window: Any) -> None:
        import os
        import sys

        import wx

        from quill.apps.lite_window_open import app_task_manager
        from quill.stability.safe_mode import should_enable_safe_mode

        self.frame = window
        self._wx = wx
        self._safe_mode = should_enable_safe_mode(sys.argv[1:], os.environ)
        self._task_manager = app_task_manager(window.app)
        self.editor = window.control

    def _announce_result(self, message: str) -> None:
        self.frame._announce(message)

    def _show_modal_dialog(self, dialog: Any, label: str) -> int:
        from quill.ui.dialog_contract import show_modal_dialog

        return int(show_modal_dialog(dialog, label))
