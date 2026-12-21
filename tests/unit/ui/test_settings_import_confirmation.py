"""Settings Import asks before replacing anything (#4690 row 31)."""

from __future__ import annotations

from pathlib import Path


def test_import_confirms_scope_before_marking_the_import() -> None:
    source = Path("quill/ui/main_frame_preferences.py").read_text(encoding="utf-8")
    start = source.index("def _on_import(_event: object)")
    body = source[start : source.index("def _on_reset", start)]
    confirm = body.index('"Import Settings"')
    assert "replaces your" in body and "not" in body
    assert "wx.NO_DEFAULT" in body[confirm:]
    # The dialog is only ended, and the mode only set, after the confirmation.
    assert confirm < body.index('action["mode"] = "import"')
    assert confirm < body.index("dialog.EndModal")
