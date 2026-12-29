"""Preview, apply into a group, and undo an import in one step."""

from __future__ import annotations

import itertools

from quill.core.abbreviations import AUTOCORRECT_CATEGORY, Abbreviation, resolve_expansion
from quill.core.expansion.importers import (
    ConflictPolicy,
    ImportedEntry,
    ImportRecord,
    ImportReport,
    SkipKind,
    apply_plan,
    changed_since_import,
    plan_import,
    undo_import,
)


def _library() -> list[Abbreviation]:
    return [
        Abbreviation(id="mine-sig", abbreviation="sig", expansion="Mine", usage_count=7),
        Abbreviation(id="mine-btw", abbreviation="btw", expansion="by the way"),
        Abbreviation(
            id="ac-teh", abbreviation="teh", expansion="the", category=AUTOCORRECT_CATEGORY
        ),
    ]


def _report() -> ImportReport:
    report = ImportReport(format_name="Espanso", source_name="base.yml")
    report.add(ImportedEntry("sig", "Theirs", "match 1", description="Signature"))
    report.add(ImportedEntry("addr", "12 High Street", "match 2"))
    report.add(ImportedEntry("teh", "the", "match 3"))
    report.skip("match 4", "ip", SkipKind.RUNS_CODE, "runs a shell command")
    report.skip("match 5", "py", SkipKind.RUNS_CODE, "runs a script")
    return report


def _ids():  # type: ignore[no-untyped-def]
    counter = itertools.count(1)
    return lambda: f"new-{next(counter)}"


def test_summary_counts_entries_conflicts_and_skips() -> None:
    plan = plan_import(_report(), _library())
    # "teh" is a correction, not an abbreviation: no conflict.
    assert plan.summary() == "3 entries, 1 conflict, 2 skipped because they run code"
    assert plan.suggested_group == "Imported from Espanso"


def test_summary_with_mixed_and_no_skips() -> None:
    report = _report()
    report.skip("match 6", "x", SkipKind.UNSUPPORTED, "uses a feature")
    assert plan_import(report, []).summary() == (
        "3 entries, 0 conflicts, 3 skipped: 2 run code, 1 use features Inkwell doesn't have yet"
    )
    single = ImportReport(format_name="X", source_name="y")
    single.add(ImportedEntry("a", "b", "line 1"))
    assert plan_import(single, []).summary() == "1 entry, 0 conflicts, none skipped"


def test_details_say_every_skip_and_conflict() -> None:
    lines = plan_import(_report(), _library()).details()
    assert "Skipped ip at match 4: runs a shell command." in lines
    assert any(line.startswith("Conflict: sig") for line in lines)


def test_apply_keeps_existing_by_default_and_undo_removes_all() -> None:
    library = _library()
    plan = plan_import(_report(), library)
    result = apply_plan(library, plan, group="Espanso", new_id=_ids())
    assert library == _library(), "the input list is never changed"
    by_trigger = {(e.abbreviation, e.category): e for e in result.entries}
    assert by_trigger[("sig", "")].expansion == "Mine"
    assert by_trigger[("addr", "Espanso")].id == "new-1"
    assert result.record.added_ids == ("new-1", "new-2")
    assert result.record.replaced == ()
    assert undo_import(result.entries, result.record) == library


def test_replace_keeps_id_place_and_history_and_undo_restores() -> None:
    library = _library()
    plan = plan_import(_report(), library)
    result = apply_plan(library, plan, group="Espanso", policy=ConflictPolicy.REPLACE)
    sig = result.entries[0]
    assert (sig.id, sig.expansion, sig.category, sig.usage_count) == (
        "mine-sig",
        "Theirs",
        "Espanso",
        7,
    )
    assert sig.description == "Signature"
    restored = undo_import(result.entries, result.record)
    assert restored == library


def test_keep_both_adds_beside() -> None:
    library = _library()
    plan = plan_import(_report(), library)
    result = apply_plan(library, plan, policy=ConflictPolicy.KEEP_BOTH, new_id=_ids())
    sigs = [e for e in result.entries if e.abbreviation == "sig"]
    assert [e.expansion for e in sigs] == ["Mine", "Theirs"]
    assert sigs[1].category == "Imported from Espanso"


def test_import_into_autocorrect_conflicts_with_corrections() -> None:
    plan = plan_import(_report(), _library(), suggested_group=AUTOCORRECT_CATEGORY)
    assert [c.entry.trigger for c in plan.conflicts] == ["teh"]


def test_quick_insert_only_and_scoping_carry_over() -> None:
    report = ImportReport(format_name="Clipman", source_name="x")
    report.add(ImportedEntry("Home address", "12 High St", "entry 1", quick_insert_only=True))
    report.add(ImportedEntry("mail", "Sent", "line 2", apps=("outlook",), source_group="Old"))
    result = apply_plan([], plan_import(report, []), group="Clipman", new_id=_ids())
    first, second = result.entries
    assert first.triggers == "manual"
    assert second.apps == ("outlook",)
    assert second.description == "Old"


def test_record_round_trips_through_json_shape() -> None:
    library = _library()
    plan = plan_import(_report(), library)
    result = apply_plan(library, plan, policy=ConflictPolicy.REPLACE, new_id=_ids())
    copy = ImportRecord.from_dict(result.record.to_dict())
    assert copy == result.record
    assert undo_import(result.entries, copy) == library
    assert copy.change_count == 3


def test_changed_since_import_finds_hand_edits() -> None:
    plan = plan_import(_report(), [])
    result = apply_plan([], plan, new_id=_ids())
    assert changed_since_import(result.entries, result.record, plan) == []
    result.entries[0].expansion = "edited"
    assert changed_since_import(result.entries, result.record, plan) == ["sig"]


def test_undo_tolerates_entries_deleted_since() -> None:
    plan = plan_import(_report(), [])
    result = apply_plan([], plan, new_id=_ids())
    remaining = [e for e in result.entries if e.abbreviation != "addr"]
    assert undo_import(remaining, result.record) == []


def test_imported_text_resolves_with_inkwell_variables() -> None:
    text, cursor, has_cursor = resolve_expansion("<b>${cursor}</b> ${clipboard}", "clip")
    assert (text, cursor, has_cursor) == ("<b></b> clip", 3, True)


def test_extra_triggers_and_patterns_reach_the_library() -> None:
    report = ImportReport(format_name="Espanso", source_name="base.yml")
    report.add(ImportedEntry("addr", "12 High Street", "match 1", aliases=("myaddr", "two words")))
    report.add(ImportedEntry(r";(\d+)tsp", "${capture:1} tsp", "match 2", pattern=True))
    report.add(ImportedEntry("(", "never", "match 3", pattern=True))
    report.add(ImportedEntry("myaddr", "again", "match 4"))
    entry = report.entries[0]
    assert entry.aliases == ("myaddr",)
    assert any("two words" in note for note in entry.notes)
    assert [s.source_ref for s in report.skipped] == ["match 3", "match 4"]
    ids = itertools.count()
    result = apply_plan([], plan_import(report, []), new_id=lambda: f"n{next(ids)}")
    by_trigger = {a.abbreviation: a for a in result.entries}
    assert by_trigger["addr"].aliases == ("myaddr",)
    assert by_trigger[r";(\d+)tsp"].pattern is True


def test_conflicts_count_aliases_on_both_sides() -> None:
    """An imported trigger that is a library entry's alias, or an imported alias
    that is a library trigger, is a conflict -- not a silent second entry."""
    library = [
        Abbreviation(id="mine-addr", abbreviation="myaddr", expansion="Mine", aliases=("addr",)),
        Abbreviation(id="mine-sig", abbreviation="sig", expansion="Mine"),
    ]
    report = ImportReport(format_name="Espanso", source_name="base.yml")
    report.add(ImportedEntry("addr", "Theirs", "match 1"))
    report.add(ImportedEntry("signature", "Theirs", "match 2", aliases=("SIG",)))
    report.add(ImportedEntry("fresh", "New", "match 3"))
    plan = plan_import(report, library)
    assert [(c.entry.trigger, c.existing_id) for c in plan.conflicts] == [
        ("addr", "mine-addr"),
        ("signature", "mine-sig"),
    ]


def test_a_pattern_trigger_is_not_compared_as_text_with_a_plain_one() -> None:
    library = [Abbreviation(id="p", abbreviation=r";(\d+)tsp", expansion="x", pattern=True)]
    report = ImportReport(format_name="Espanso", source_name="base.yml")
    report.add(ImportedEntry(r";(\d+)tsp", "y", "match 1", pattern=True))
    report.add(ImportedEntry("tsp", "z", "match 2"))
    plan = plan_import(report, library)
    assert [c.entry.source_ref for c in plan.conflicts] == ["match 1"]
