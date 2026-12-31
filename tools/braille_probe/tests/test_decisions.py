"""The Decisions block: answers in, verdicts out. No window needed."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import decisions  # noqa: E402
from checks import (  # noqa: E402
    AFTER_MESSAGE_CHOICES,
    BRAILLE_CHOICES,
    CHECKS,
    EDITOR_CHECKS,
    NO_DISPLAY,
    NOT_ANSWERED,
    is_good,
)

GOOD_BRAILLE = BRAILLE_CHOICES[1]
BLANK = "Blank"


def _good_editor(step: str) -> dict:
    return {
        step: {
            "braille": GOOD_BRAILLE,
            "checks": {key: next(iter(CHECKS[key].good)) for key in EDITOR_CHECKS},
        }
    }


def _verdict(results: dict, key: str, *, setup: dict | None = None, env: dict | None = None):
    found = decisions.decide(results, setup or {"Screen reader": "JAWS"}, env or {})
    return next(v for v in found if v.concern.id == key)


def test_every_check_has_a_right_answer_among_its_choices() -> None:
    for check in CHECKS.values():
        assert check.choices[0] == NOT_ANSWERED
        assert len(set(check.choices)) == len(check.choices), check.key
        if not check.record_only:
            assert check.good and check.good <= set(check.choices), check.key


def test_every_concern_names_known_fields() -> None:
    for concern in decisions.CONCERNS:
        assert concern.needs, concern.id
        for step, name in concern.needs:
            if step == "setup":
                continue
            assert name in ("speech", "braille", "after") or name in CHECKS, (concern.id, name)
    ids = [concern.id for concern in decisions.CONCERNS]
    assert len(ids) == len(set(ids))


def test_is_good_is_three_valued() -> None:
    assert is_good("braille", GOOD_BRAILLE) is True
    assert is_good("braille", BLANK) is False
    assert is_good("braille", NO_DISPLAY) is None
    assert is_good("braille", "") is None
    assert is_good("burst", "Only the last one") is None  # a record-only question
    assert is_good("cell_start", "One cell in (the second cell)") is False


def test_all_good_claim_is_confirmed_only_when_every_answer_is_right() -> None:
    results = _good_editor("Q07")
    assert _verdict(results, "E-B").verdict == decisions.CONFIRMED


def test_one_wrong_answer_refutes_and_is_named() -> None:
    results = _good_editor("Q07")
    results["Q07"]["checks"]["cell_start"] = "One cell in (the second cell)"
    verdict = _verdict(results, "E-B")
    assert verdict.verdict == decisions.REFUTED
    assert "Q07 (cell_start)" in verdict.detail


def test_a_missing_answer_is_not_decided_and_names_the_step() -> None:
    results = _good_editor("Q07")
    del results["Q07"]["checks"]["routing"]
    verdict = _verdict(results, "E-B")
    assert verdict.verdict == decisions.NOT_DECIDED
    assert "Q07 (routing)" in verdict.detail


def test_wrong_beats_missing() -> None:
    results = {"Q07": {"braille": BLANK, "checks": {}}}
    assert _verdict(results, "E-B").verdict == decisions.REFUTED


def test_no_display_never_decides() -> None:
    results = {"Q07": {"braille": NO_DISPLAY, "checks": {}}}
    assert _verdict(results, "E-B").verdict == decisions.NOT_DECIDED


def test_a_fault_is_confirmed_by_one_wrong_answer() -> None:
    results = {"M04": {"braille": BLANK}}
    assert _verdict(results, "S2").verdict == decisions.CONFIRMED


def test_a_fault_is_refuted_only_when_every_step_is_right() -> None:
    results = {step: {"braille": GOOD_BRAILLE} for step in ("M04", "Q01")}
    assert _verdict(results, "S2").verdict == decisions.NOT_DECIDED
    results["Q11"] = {"braille": GOOD_BRAILLE}
    assert _verdict(results, "S2").verdict == decisions.REFUTED


def test_a_record_concern_reports_the_answer() -> None:
    verdict = _verdict({"X02": {"checks": {"burst": "Only the last one"}}}, "N5-burst")
    assert verdict.verdict == decisions.RECORDED and verdict.detail == "Only the last one"


def test_the_settings_name_comes_from_the_setup_page() -> None:
    setup = {"Screen reader": "JAWS", "JAWS settings name": "wx._core"}
    assert _verdict({}, "D1", setup=setup).detail == "wx._core"
    assert _verdict({}, "D1").verdict == decisions.NOT_DECIDED


def test_jaws_only_concerns_are_left_out_for_other_readers() -> None:
    found = decisions.decide({}, {"Screen reader": "NVDA"}, {})
    ids = {v.concern.id for v in found}
    assert "D1" not in ids and "N5-list" not in ids and "E-B" in ids


def test_dpi_concerns_need_the_matching_mode() -> None:
    results = {step: {"braille": GOOD_BRAILLE} for step in ("B01", "Q01")}
    setup = {"Screen reader": "JAWS"}
    aware = {v.concern.id for v in decisions.decide(results, setup, {"dpi_mode": "permonitor"})}
    assert "D2-unaware" not in aware
    verdict = _verdict(results, "D2-unaware", env={"dpi_mode": "unaware"})
    assert verdict.verdict == decisions.CONFIRMED


def test_a_short_set_gives_a_short_block() -> None:
    found = decisions.decide({}, {"Screen reader": "JAWS"}, {}, shown={"Q07", "Q08"})
    ids = {v.concern.id for v in found}
    assert "E-B" in ids and "D4" in ids and "RO-R04" not in ids and "D1" in ids


def test_results_may_be_objects_as_well_as_dictionaries() -> None:
    class Result:
        speech = ""
        braille = GOOD_BRAILLE
        after = AFTER_MESSAGE_CHOICES[1]
        checks = {key: next(iter(CHECKS[key].good)) for key in EDITOR_CHECKS}

    assert _verdict({"Q07": Result()}, "E-B").verdict == decisions.CONFIRMED


def test_editor_choice_takes_the_first_option_that_held() -> None:
    results = {**_good_editor("Q07"), **_good_editor("K02")}
    results["Q01"] = {"braille": BLANK, "checks": {}}
    verdicts = decisions.decide(results, {"Screen reader": "JAWS"}, {})
    choice = decisions.editor_choice(verdicts)
    assert choice.startswith("E-B") and "raw Windows edit box" in choice


def test_editor_choice_says_what_is_still_open() -> None:
    verdicts = decisions.decide({}, {"Screen reader": "JAWS"}, {})
    assert decisions.editor_choice(verdicts).startswith("Not decided")


def test_the_block_and_the_map_render() -> None:
    lines = decisions.decisions_lines(_good_editor("Q07"), {"Screen reader": "NVDA"}, {})
    text = "\n".join(lines)
    assert "E-B: RichEdit 2.0 is right as an editor" in text and "CONFIRMED" in text
    table = decisions.markdown()
    assert "| E-B |" in table and "Cannot be tested in the probe" in table
