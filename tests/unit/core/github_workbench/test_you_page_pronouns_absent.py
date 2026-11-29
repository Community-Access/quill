"""No You page or quick row offers profile pronouns: GitHub's REST API has no such field (Y16-P).

If GitHub ever adds one, this fails on purpose and PRD 16.7 gets its sentence
changed with it; until then a pronouns field would be a control that cannot save.
"""

from __future__ import annotations

from quill.core.github.quick_tables import QUICK
from quill.core.github.sheet_catalog import SHEETS


def test_no_sheet_page_or_field_mentions_pronouns() -> None:
    found = []
    for name, definition in SHEETS.items():
        for page in definition.sheet.pages:
            for field in page.fields:
                words = f"{field.key} {field.label} {field.help}".casefold()
                if "pronoun" in words:
                    found.append((name, page.key, field.key))
    assert found == []


def test_no_quick_row_is_about_pronouns() -> None:
    assert [q.verb for q in QUICK if "pronoun" in f"{q.verb} {q.label}".casefold()] == []
