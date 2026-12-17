"""The spelling commands speak through the announcement service only (#3835 row 21).

``_speak_spellcheck_word`` and ``_speak_with_announcement_backend`` had no
caller anywhere in the tree and called the raw ``sr_announce.announce``
primitive, which speaks without writing braille (GATE-BRAILLE). Dead code
that bypasses the service is how the next caller inherits the bypass, so
they were removed rather than fixed.
"""

from __future__ import annotations

import ast
from pathlib import Path

from quill.ui.main_frame_spellcheck import SpellcheckCommandsMixin

_SOURCE = Path(__file__).resolve().parents[3] / "quill" / "ui" / "main_frame_spellcheck.py"


def test_dead_spoken_spelling_helpers_are_gone() -> None:
    assert not hasattr(SpellcheckCommandsMixin, "_speak_spellcheck_word")
    assert not hasattr(SpellcheckCommandsMixin, "_speak_with_announcement_backend")


def test_spellcheck_mixin_never_imports_the_raw_speech_primitive() -> None:
    tree = ast.parse(_SOURCE.read_text(encoding="utf-8"))
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module == "quill.platform.sr_announce"
        for alias in node.names
    }
    assert "announce" not in imported
