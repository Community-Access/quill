"""QUILL's adapter for Mastodon: the shared commands under the main frame's name.

Every command lives in :mod:`quill.ui.mastodon_commands`, which QUILL Lite
reaches too (``quill/apps/lite_mastodon.py``). This module has no commands of
its own, and ``tests/unit/ui/test_mastodon_shared_commands.py`` asserts that
absence: a second implementation is how the two editors drift apart.
"""

from __future__ import annotations

from quill.ui.mastodon_commands import MastodonCommandsMixin
from quill.ui.off_thread import run_off_thread

__all__ = ["MastodonSocialMixin", "run_off_thread"]

#: The name ``MainFrame`` has always mixed in.
MastodonSocialMixin = MastodonCommandsMixin
