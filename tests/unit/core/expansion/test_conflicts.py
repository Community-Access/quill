"""Trigger conflicts said in words, and groups switched on and off (IW-ORG-1, IW-ORG-4)."""

from __future__ import annotations

from pathlib import Path

from quill.core.abbreviations import (
    AUTOCORRECT_CATEGORY,
    Abbreviation,
    AbbreviationLibrary,
    load_abbreviation_library,
    quick_insert_order,
    save_abbreviation_library,
    try_expand,
)
from quill.core.expansion.conflicts import entry_conflicts, library_conflicts, plain_triggers


def _entry(trigger: str, *, id: str = "", group: str = "", **kw: object) -> Abbreviation:
    return Abbreviation(
        id=id or trigger,
        abbreviation=trigger,
        expansion=f"{trigger} text",
        category=group,
        **kw,  # type: ignore[arg-type]
    )


def test_the_prd_sentence_for_a_prefix_in_another_group() -> None:
    sig, sig2 = _entry("sig"), _entry("sig2", group="Work")
    assert entry_conflicts(sig, [sig, sig2]) == ["sig is also the start of sig2 in the Work group"]
    assert entry_conflicts(sig2, [sig, sig2]) == ["sig2 starts with sig, another abbreviation"]


def test_the_same_trigger_and_an_extra_trigger_are_said() -> None:
    mine = _entry("addr", id="new")
    other = _entry("addr", id="old", group="Home")
    aliased = _entry("myaddr", id="alias", aliases=("ADDR",))
    assert entry_conflicts(mine, [other, aliased]) == [
        "addr is also the trigger of another abbreviation in the Home group",
        "addr is also an extra trigger of myaddr",
    ]


def test_an_extra_trigger_of_the_entry_itself_is_checked() -> None:
    mine = _entry("address", aliases=("sig",))
    assert entry_conflicts(mine, [_entry("sig")]) == [
        "sig is also the trigger of another abbreviation"
    ]


def test_an_entry_never_conflicts_with_itself_or_autocorrect_or_a_pattern() -> None:
    mine = _entry("teh", id="x")
    assert entry_conflicts(mine, [mine, _entry("teh", id="y", group=AUTOCORRECT_CATEGORY)]) == []
    pattern = _entry(r";(\d+)tsp", pattern=True)
    assert plain_triggers(pattern) == []
    assert entry_conflicts(pattern, [_entry(";3tsp")]) == []


def test_library_conflicts_say_each_pair_once() -> None:
    lines = library_conflicts([_entry("sig"), _entry("sig2", group="Work"), _entry("btw")])
    assert lines == ["sig: sig is also the start of sig2 in the Work group."]


def test_a_group_switched_off_neither_expands_nor_shows_and_comes_back(tmp_path: Path) -> None:
    work = _entry("wsig", group="Work")
    home = _entry("hsig", group="Home", enabled=False)
    library = AbbreviationLibrary(version=2, abbreviations=[work, home, _entry("btw")])
    library.set_group_on("Work", False)
    assert library.group_is_on("work") is False and library.group_is_on("") is True
    assert try_expand("wsig ", 5, library) is None
    assert [a.abbreviation for a in quick_insert_order(library)] == ["btw"]
    save_abbreviation_library(library, tmp_path)
    reread = load_abbreviation_library(tmp_path)
    assert reread.disabled_groups == ["Work"]
    reread.set_group_on("work", True)
    assert reread.disabled_groups == []
    assert try_expand("wsig ", 5, reread) is not None
    # Each entry keeps its own switch: Home's entry was off and stays off.
    assert [a.abbreviation for a in quick_insert_order(reread)] == ["btw", "wsig"]


def test_a_library_with_no_group_off_saves_as_before(tmp_path: Path) -> None:
    import json

    save_abbreviation_library(
        AbbreviationLibrary(version=2, abbreviations=[_entry("btw")]), tmp_path
    )
    payload = json.loads((tmp_path / "abbreviations.json").read_text(encoding="utf-8"))
    assert "disabled_groups" not in payload
