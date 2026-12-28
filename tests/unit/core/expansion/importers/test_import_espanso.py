"""Espanso match files become Inkwell entries, and code never comes across."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.expansion.fields import parse_fields
from quill.core.expansion.importers import ImportRefusedError, SkipKind
from quill.core.expansion.importers.espanso import parse

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def report():  # type: ignore[no-untyped-def]
    data = (FIXTURES / "espanso_base.yml").read_bytes()
    return parse(data, source_name="espanso_base.yml")


def _entry(report, trigger):  # type: ignore[no-untyped-def]
    return next(e for e in report.entries if e.trigger == trigger)


def _skip(report, trigger):  # type: ignore[no-untyped-def]
    return next(s for s in report.skipped if s.trigger == trigger)


def test_plain_replacement_and_propagate_case(report) -> None:  # type: ignore[no-untyped-def]
    entry = _entry(report, "btw")
    assert entry.expansion == "by the way"
    # propagate_case is Inkwell's case-insensitive entry with typed case carried.
    assert entry.case_sensitive is False


def test_without_propagate_case_the_trigger_is_exact(report) -> None:  # type: ignore[no-untyped-def]
    assert _entry(report, "addr").case_sensitive is True


def test_label_becomes_the_description(report) -> None:  # type: ignore[no-untyped-def]
    entry = _entry(report, ":sig")
    assert entry.description == "Email signature"
    assert entry.expansion == "Kind regards,\nSam"
    # A trigger with punctuation fires everywhere now; nothing to warn about.
    assert entry.notes == ()


def test_several_triggers_become_one_entry_with_all_of_them(report) -> None:  # type: ignore[no-untyped-def]
    entry = _entry(report, "addr")
    assert entry.aliases == ("myaddr",)
    assert not any(e.trigger == "myaddr" for e in report.entries)


def test_cursor_marker(report) -> None:  # type: ignore[no-untyped-def]
    assert _entry(report, "hug").expansion == "<b>${cursor}</b>"


def test_form_variable_becomes_a_field_with_its_default(report) -> None:  # type: ignore[no-untyped-def]
    entry = _entry(report, "ty")
    assert entry.expansion == "Thank you, ${field:first=friend}."
    (spec,) = parse_fields(entry.expansion)
    assert (spec.label, spec.default) == ("first", "friend")


def test_form_shorthand_fields_and_choices(report) -> None:  # type: ignore[no-untyped-def]
    entry = _entry(report, "meeting")
    assert entry.expansion == "Meeting with ${field:who} about ${choice:topic|Budget|Hiring}"
    specs = parse_fields(entry.expansion)
    assert [s.label for s in specs] == ["who", "topic"]
    assert specs[1].choices == ("Budget", "Hiring")


def test_dates_map_with_their_formats_and_offsets(report) -> None:  # type: ignore[no-untyped-def]
    assert _entry(report, "today").expansion == "Today is ${date}."
    assert _entry(report, "yr").expansion == "${year}"
    assert _entry(report, "isodate").expansion == "${date:yyyy-MM-dd}"
    assert _entry(report, "tomorrow").expansion == "${date+1 days:MMMM dd, yyyy}"


def test_clipboard_and_choice(report) -> None:  # type: ignore[no-untyped-def]
    assert _entry(report, "paste").expansion == "Copied: ${clipboard}"
    # A {label, id} value types its id, as Espanso does.
    assert _entry(report, "tone").expansion == "${choice:t|Warm|Best} regards"


def test_shell_and_script_are_refused_as_code(report) -> None:  # type: ignore[no-untyped-def]
    assert _skip(report, "ip").kind is SkipKind.RUNS_CODE
    assert _skip(report, "ip").reason == "runs a shell command"
    assert _skip(report, "py").reason == "runs a script"


def test_a_regex_trigger_becomes_a_pattern_with_captures(report) -> None:  # type: ignore[no-untyped-def]
    entry = _entry(report, "(?P<n>\\d+)tsp")
    assert entry.pattern is True
    assert entry.expansion == "${capture:1} teaspoons"


def test_nested_matches_and_multi_line_fields_map() -> None:
    data = b"""matches:
  - trigger: ":sig"
    replace: "Regards"
  - trigger: "letter"
    replace: "Dear {{form1.who}}, {{s}}"
    vars:
      - name: s
        type: match
        params: {trigger: ":sig"}
      - name: form1
        type: form
        params:
          layout: "[[who]]"
          fields: {who: {multiline: true}}
  - trigger: "nextweek"
    replace: "{{d}}"
    vars:
      - name: d
        type: date
        params: {format: "%Y-%m-%d", offset: 604800}
  - trigger: "odd"
    replace: "{{d}}"
    vars:
      - name: d
        type: date
        params: {format: "%Y", offset: 30}
"""
    report = parse(data, source_name="x.yml")
    assert _entry(report, "letter").expansion == "Dear ${area:who}, ${abbr::sig}"
    assert _entry(report, "nextweek").expansion == "${date+7 days:yyyy-MM-dd}"
    assert _skip(report, "odd").kind is SkipKind.UNSUPPORTED


def test_pictures_and_formatted_text_are_skipped(report) -> None:  # type: ignore[no-untyped-def]
    reasons = {s.trigger: s for s in report.skipped}
    assert reasons["logo"].kind is SkipKind.FORMATTED
    assert reasons["bold"].kind is SkipKind.FORMATTED


def test_undefined_variable_and_duplicate_trigger(report) -> None:  # type: ignore[no-untyped-def]
    assert "missing" in _skip(report, "lit").reason
    duplicate = _skip(report, "BTW")
    assert duplicate.kind is SkipKind.DUPLICATE
    assert "match 1" in duplicate.reason


def test_imports_are_reported_never_followed(report) -> None:  # type: ignore[no-untyped-def]
    assert any("not read" in w for w in report.warnings)
    assert not any("other.yml" in e.expansion for e in report.entries)


def test_yaml_object_tags_are_refused() -> None:
    data = b"matches:\n  - trigger: x\n    replace: !!python/object/apply:os.system ['echo hi']\n"
    with pytest.raises(ImportRefusedError):
        parse(data, source_name="evil.yml")


def test_alias_bomb_is_refused() -> None:
    lines = ['a: &a ["x","x","x","x","x","x","x","x","x"]']
    for level in range(1, 9):
        refs = ",".join([f"*{chr(96 + level)}"] * 9)
        lines.append(f"{chr(97 + level)}: &{chr(97 + level)} [{refs}]")
    lines.append("matches: []")
    with pytest.raises(ImportRefusedError):
        parse("\n".join(lines).encode(), source_name="bomb.yml")


def test_not_a_match_file_is_refused() -> None:
    with pytest.raises(ImportRefusedError):
        parse(b"- just\n- a list\n", source_name="list.yml")
    with pytest.raises(ImportRefusedError):
        parse(b"matches: [unclosed\n", source_name="broken.yml")


def test_empty_file_imports_nothing() -> None:
    assert parse(b"", source_name="empty.yml").entries == []
