"""Issue #4697 rows 20-25: hostile inputs to the GitHub core loaders and parsers."""

from __future__ import annotations

import datetime as dt
import json
import time
from pathlib import Path

import pytest

from quill.core.github.actions_yaml import ActionsYamlError, load_mapping
from quill.core.github.dependabot_config import check_config, entry_summary, load_config
from quill.core.github.filter_builder import BuilderRow, render_query, render_row
from quill.core.github.issue_forms import parse_issue_form
from quill.core.github.references import GitHubReferenceError, parse_github_reference
from quill.core.github.saved_items import GitHubSavedItems

# -- row 20: actions_yaml.load_mapping ------------------------------------- #


def test_deeply_nested_yaml_is_an_actions_yaml_error() -> None:
    text = "on: " + "[" * 5000 + "]" * 5000
    with pytest.raises(ActionsYamlError, match="nested too deeply"):
        load_mapping(text, "workflow")


def test_ordinary_yaml_still_loads() -> None:
    assert load_mapping("on: [push]\njobs: {}\n", "workflow") == {"on": ["push"], "jobs": {}}


# -- row 21: dependabot entry_summary --------------------------------------- #


@pytest.mark.parametrize("entry", ["pip", 5, None, ["a"]])
def test_entry_summary_of_a_non_mapping_says_so(entry: object) -> None:
    assert "not a set of keys" in entry_summary(entry)  # type: ignore[arg-type]


def test_hand_written_scalar_entries_keep_their_rows_and_positions() -> None:
    draft = load_config(
        "version: 2\nupdates:\n  - pip\n"
        "  - package-ecosystem: npm\n    directory: /\n    schedule: {interval: weekly}\n"
    )
    summaries = [entry_summary(e) for e in draft.entries]
    assert len(summaries) == 2
    assert "not a set of keys" in summaries[0]
    assert summaries[1].startswith("npm in /")
    assert "Entry 1: an entry must be a set of keys." in check_config(draft)


def test_entry_summary_counts_only_real_lists() -> None:
    summary = entry_summary({"package-ecosystem": "pip", "groups": 5, "ignore": [1, 2]})
    assert summary == "pip in no directory, 2 ignore rules"


# -- row 22: filter builder "in the last n days" ---------------------------- #

_TODAY = dt.date(2026, 12, 19)


def _last_days(value: str) -> str:
    return render_row(BuilderRow("created", "in the last n days", (value,)), today=_TODAY)


def test_last_n_days_with_a_number() -> None:
    assert _last_days("7") == "created:>=2026-12-12"


@pytest.mark.parametrize("value", ["abc", "-3", "1.5", "seven days"])
def test_last_n_days_with_text_is_written_as_typed(value: str) -> None:
    rendered = _last_days(value)
    assert rendered.startswith("created:>=")
    assert value in rendered


@pytest.mark.parametrize("value", ["99999999", "9" * 5000])
def test_last_n_days_past_the_calendar_is_its_start(value: str) -> None:
    assert _last_days(value) == "created:>=0001-01-01"


def test_render_query_with_a_bad_days_row_still_renders() -> None:
    rows = [
        BuilderRow("created", "in the last n days", ("abc",)),
        BuilderRow("label", "is", ("bug",)),
    ]
    assert render_query(rows, today=_TODAY) == "created:>=abc label:bug"


# -- row 23: issue forms bound alias expansion ------------------------------ #


def _laughs(depth: int = 40) -> tuple[str, str]:
    lines = ["l1: &l1 [x, x, x, x, x, x, x, x, x, x]"]
    for level in range(2, depth):
        refs = ", ".join([f"*l{level - 1}"] * 10)
        lines.append(f"l{level}: &l{level} [{refs}]")
    return "\n".join(lines) + "\n", f"*l{depth - 1}"


def test_alias_bomb_in_text_fields_is_bounded() -> None:
    prefix, bomb = _laughs()
    text = (
        prefix
        + f"name: {bomb}\ndescription: {bomb}\ntitle: {bomb}\nlabels: {bomb}\n"
        + f"body:\n  - type: input\n    attributes:\n      label: {bomb}\n"
        + f"      description: {bomb}\n      value: {bomb}\n"
    )
    started = time.perf_counter()
    form = parse_issue_form(text, "bug.yml")
    assert time.perf_counter() - started < 5
    assert 0 < len(form.name) <= 200
    assert len(form.title) <= 300
    assert len(form.fields) == 1
    assert len(form.fields[0].value) <= 50_000


def test_container_values_still_read_as_str_would() -> None:
    form = parse_issue_form(
        "name: [a, 1]\nbody:\n  - type: input\n    attributes:\n      label: {k: [null, true]}\n"
    )
    assert form.name == "['a', 1]"
    assert form.fields[0].label == "{'k': [None, True]}"


def test_deeply_nested_form_is_unsupported_not_raised() -> None:
    form = parse_issue_form("name: " + "[" * 5000 + "]" * 5000, "deep.yml")
    assert form.unsupported == "The form is nested too deeply to read."


# -- row 24: references with column anchors --------------------------------- #

_BLOB = "https://github.com/owner/repo/blob/main/a.py#"


@pytest.mark.parametrize(
    ("fragment", "first", "last"),
    [("L10C5", 10, 10), ("L10C5-L12C8", 10, 12), ("L10-L12C3", 10, 12), ("L10", 10, 10)],
)
def test_column_anchors_parse(fragment: str, first: int, last: int) -> None:
    ref = parse_github_reference(_BLOB + fragment)
    assert (ref.kind, ref.line, ref.line_end) == ("file", first, last)


@pytest.mark.parametrize("fragment", ["L10Cx", "L10C", "L0C5", "L10C5-"])
def test_malformed_column_anchors_still_refused(fragment: str) -> None:
    with pytest.raises(GitHubReferenceError, match="malformed"):
        parse_github_reference(_BLOB + fragment)


def test_backward_range_with_columns_still_refused() -> None:
    with pytest.raises(GitHubReferenceError, match="ends before"):
        parse_github_reference(_BLOB + "L12C1-L10C1")


# -- row 25: saved items tolerate wrong-typed fields ------------------------ #


def test_wrong_typed_fields_keep_the_good_data(tmp_path: Path) -> None:
    target = tmp_path / "github_saved_items.json"
    target.write_text(
        json.dumps({
            "pinned": 5,
            "favorites": [{"repo": "o/r", "url": "https://github.com/o/r/issues/1"}, 7],
            "pinned_searches": 3,
            "searches": ["is:pr"],
            "recent": "o/r",
            "columns": [],
        }),
        encoding="utf-8",
    )
    store = GitHubSavedItems.load(target)
    assert store.pinned == []
    assert [f.repo for f in store.favorites] == ["o/r"]
    assert store.searches == ["is:pr"]
    assert store.pinned_searches == []
    assert store.writable


@pytest.mark.parametrize("payload", ["not json at all", "[1, 2]"])
def test_damaged_file_is_moved_aside_before_any_save(tmp_path: Path, payload: str) -> None:
    target = tmp_path / "github_saved_items.json"
    target.write_text(payload, encoding="utf-8")
    store = GitHubSavedItems.load(target)
    assert store.pinned == [] and store.writable
    kept = tmp_path / "github_saved_items.json.bad-1"
    assert kept.read_text(encoding="utf-8") == payload
    assert store.pin_repo("owner/repo")
    assert json.loads(target.read_text(encoding="utf-8"))["pinned"] == ["owner/repo"]
    assert kept.read_text(encoding="utf-8") == payload


def test_unreadable_file_is_never_saved_over(tmp_path: Path) -> None:
    target = tmp_path / "github_saved_items.json"
    target.mkdir()  # exists, but reading it fails as a locked file would
    store = GitHubSavedItems.load(target)
    assert store.pinned == [] and not store.writable
    store.pin_repo("owner/repo")
    assert target.is_dir()
