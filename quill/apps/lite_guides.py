"""Help > Open User Guide for QUILL Lite.

Opened by the shared guide code (:mod:`quill.ui.guide_opener`) so Lite and
QUILL find their guides the same way.

The handlers ask their window for nothing but ``_announce``, so the empty
window's menu bar borrows them too (:mod:`quill.apps.lite_shell_menu`).
"""

from __future__ import annotations

from typing import Any

__all__ = ["DocumentGuidesMixin"]


class DocumentGuidesMixin:
    """``cmd_user_guide``, mixed into the document window (QUILL Lite has no GitHub Guide)."""

    _announce: Any

    def cmd_user_guide(self) -> None:
        """Help > Open User Guide (Ctrl+Shift+F1): the guide's contents, in the browser."""
        from quill.core.lite.paths import local_dir
        from quill.ui.guide_opener import open_guide

        found = open_guide(
            "quilllite", "user", render_dir=local_dir() / "user-guide", report=self._announce
        )
        if not found:
            from quill.core.online_docs import open_online

            open_online("quilllite", "userguide", "The user guide", self._announce)
