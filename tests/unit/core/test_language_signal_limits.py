"""A signal must describe one real line and stop at its scoring cap."""

import re
from unittest.mock import Mock

from quill.core import language_detect as ld


def test_split_heading_is_not_markdown():
    result = ld.detect_language("#\nA short note\n#\nAnother note")
    assert ld.MARKDOWN not in result.scores


def test_line_signals_stop_when_more_hits_cannot_change_the_score(monkeypatch):
    probe = Mock(wraps=re.compile(r"^\S", re.M))
    rule = ld._Rule(ld.PYTHON, 4.0, probe, per_line=True, cap=2)
    monkeypatch.setattr(ld, "_RULES", (rule,))
    result = ld.detect_language("\nFirst line\r\n\nSecond line\nThird line")
    assert [args.args[0] for args in probe.match.call_args_list] == ["First line", "Second line"]
    assert result.language == ld.PYTHON
