"""#2182 programme information, hum / leveler strength / loudness method, only my presets.

Everything runs through the real client and Runner against the shared local fake
(``tests/unit/core/auphonic_fake.py``): no network, no account, no token.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.publish import auphonic
from quill.core.publish.auphonic_history import HistoryEntry, load_history, record_sent
from quill.core.publish.auphonic_plan import (
    MULTITRACK,
    AuphonicChoices,
    PendingProduction,
    confirmation_text,
    load_pending,
    problem,
    production_body,
    programme_lines,
)
from quill.core.publish.auphonic_preset_filter import only_mine
from quill.core.publish.auphonic_preset_save import plan_save
from quill.core.publish.auphonic_programme import (
    EPISODE_MAX,
    METADATA_KEYS,
    SHORT_DESCRIPTION_MAX,
    AuphonicProgrammeError,
    ProgrammeInfo,
)
from quill.core.publish.auphonic_run import SAVED, Runner
from tests.unit.core.auphonic_fake import FakeAuphonic

FULL = ProgrammeInfo(
    short_description="A talk about  hands",
    long_description="Line one.\nLine two has more words.",
    episode="12",
    website="https://example.org/ep12",
)


def _files(folder: Path, *names: str) -> list[Path]:
    out = []
    for name in names:
        path = folder / name
        path.write_bytes(b"x" * 8)
        out.append(path)
    return out


# -- the value ---------------------------------------------------------------------


def test_the_four_new_facts_map_to_metadata_keys_in_one_table() -> None:
    assert METADATA_KEYS == {
        "short_description": "subtitle",
        "long_description": "summary",
        "episode": "track",
        "website": "url",
    }
    assert FULL.metadata() == {
        "subtitle": "A talk about hands",  # spaces collapsed
        "summary": "Line one.\nLine two has more words.",  # line breaks kept
        "track": "12",
        "url": "https://example.org/ep12",
    }


def test_nothing_filled_in_sends_nothing() -> None:
    assert ProgrammeInfo().metadata() == {} and ProgrammeInfo().is_empty
    assert ProgrammeInfo("  ", "\n", " ", " ").is_empty


@pytest.mark.parametrize(
    ("info", "words"),
    [
        (ProgrammeInfo(short_description="x" * (SHORT_DESCRIPTION_MAX + 1)), "short description"),
        (ProgrammeInfo(episode="1" * (EPISODE_MAX + 1)), "episode number"),
        (ProgrammeInfo(website="example.org"), "http://"),
        (ProgrammeInfo(website="https://exa mple.org"), "no spaces"),
        (ProgrammeInfo(website="https://"), "http://"),
    ],
)
def test_a_value_auphonic_would_not_take_is_refused_in_words(
    info: ProgrammeInfo, words: str
) -> None:
    assert words in info.problem()
    assert words in (problem(AuphonicChoices(programme=info), [Path("a.wav")]) or "")


def test_the_error_class_is_coded() -> None:
    assert AuphonicProgrammeError.code == "QUILL-PUBLISH-AUPHONIC-PROGRAMME"


# -- the request ---------------------------------------------------------------------


def test_the_production_body_carries_all_six_facts() -> None:
    body = production_body(
        AuphonicChoices(artist="Jeff", album="Season 2", programme=FULL), title="Talk"
    )
    assert body["metadata"] == {
        "title": "Talk",
        "artist": "Jeff",
        "album": "Season 2",
        "subtitle": "A talk about hands",
        "summary": "Line one.\nLine two has more words.",
        "track": "12",
        "url": "https://example.org/ep12",
    }


def test_a_multitrack_production_carries_them_too() -> None:
    body = production_body(
        AuphonicChoices(mode=MULTITRACK, title="Panel", programme=FULL),
        title="Panel",
        tracks=["a", "b"],
    )
    assert body["metadata"]["track"] == "12"  # type: ignore[index]


def test_no_programme_leaves_the_body_as_before() -> None:
    assert production_body(AuphonicChoices(), title="Talk")["metadata"] == {"title": "Talk"}


def test_the_confirmation_names_the_programme_information() -> None:
    text = confirmation_text(AuphonicChoices(programme=FULL), [Path("a.wav")], [], Path("out"))
    assert "Programme information: Short description: A talk about hands" in text
    assert "Long description: 7 words" in text and "Episode number: 12" in text


def test_programme_info_is_never_saved_in_a_preset() -> None:
    choices = AuphonicChoices(
        processing="quick", artist="Somebody", programme=FULL, output_format="mp3"
    )
    request = plan_save(choices, [Path("a.wav")], name="Clean")
    text = repr(request.body)
    for fact in ("Somebody", "A talk about", "https://example.org", "subtitle", "summary"):
        assert fact not in text


def test_a_sent_production_posts_the_metadata_and_the_history_remembers_it(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    history = tmp_path / "history.json"
    runner = Runner(
        "tok", tmp_path / "pending.json", sleep=lambda _s: None, poll_seconds=1.0, history=history
    )
    choices = AuphonicChoices(artist="Jeff", programme=FULL)
    result = runner.send(choices, _files(tmp_path, "a.wav"), tmp_path / "out")
    assert result.outcomes[0].state == SAVED
    (create,) = auphonic_fake.posts("/productions.json")
    sent = create.json()["metadata"]
    assert sent["subtitle"] == "A talk about hands" and sent["track"] == "12"
    assert sent["url"] == "https://example.org/ep12" and sent["artist"] == "Jeff"
    (entry,) = load_history(history)
    assert entry.programme == [
        "Author: Jeff",
        "Short description: A talk about hands",
        "Long description: 7 words",
        "Episode number: 12",
        "Website: https://example.org/ep12",
    ]
    assert "Programme information sent:" in entry.details()
    assert "  Episode number: 12" in entry.details()
    # Session only: nothing about it is written to the pending file either.
    assert load_pending(tmp_path / "pending.json") == []


def test_each_file_in_a_batch_is_remembered_with_its_own_choices(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    history = tmp_path / "history.json"
    runner = Runner(
        "tok", tmp_path / "pending.json", sleep=lambda _s: None, poll_seconds=1.0, history=history
    )
    runner.send(AuphonicChoices(programme=FULL), _files(tmp_path, "a.wav"), tmp_path / "out")
    runner.send(AuphonicChoices(), _files(tmp_path, "b.wav"), tmp_path / "out")
    by_title = {e.title: e for e in load_history(history)}
    assert by_title["a"].programme and by_title["b"].programme == []


def test_an_old_history_entry_without_the_field_still_loads(tmp_path: Path) -> None:
    path = tmp_path / "history.json"
    record_sent(path, PendingProduction("U1", "separate", "Talk", ["t.wav"], "", "x"))
    (entry,) = load_history(path)
    assert isinstance(entry, HistoryEntry) and entry.programme == []
    assert "Programme information" not in entry.details()


def test_programme_lines_say_author_and_series_first() -> None:
    assert programme_lines(AuphonicChoices(artist=" A ", album="B"))[:2] == [
        "Author: A",
        "Series or album: B",
    ]


# -- hum, leveler strength, loudness method (the field-by-field window) ------------------


def test_the_new_processing_fields_reach_the_production_body() -> None:
    from quill.core.publish.auphonic_fields import SET, FieldChoice, FieldPlan
    from quill.core.publish.auphonic_plan import FIELDS

    plan = FieldPlan()
    for key, value in (("hum", 60), ("leveler_strength", 70), ("loudness_method", "rms")):
        plan = plan.with_choice(key, FieldChoice(SET, value))
    body = production_body(AuphonicChoices(processing=FIELDS, fields=plan), title="Talk")
    assert body["algorithms"] == {"dehum": 60, "levelerstrength": 70, "loudnessmethod": "rms"}


# -- show only my presets ------------------------------------------------------------


def _presets(fake: FakeAuphonic) -> list[auphonic.Preset]:
    fake.presets = [("U1", "Mine"), ("U2", "Auphonic Voice"), ("U3", "Also mine")]
    fake.supplied_presets = {"U2"}
    return auphonic.list_presets("tok")


def test_the_list_reads_which_presets_are_auphonics_own(auphonic_fake: FakeAuphonic) -> None:
    presets = _presets(auphonic_fake)
    assert [p.supplied for p in presets] == [False, True, False]


def test_only_mine_hides_the_supplied_ones_and_says_how_many(auphonic_fake: FakeAuphonic) -> None:
    shown, note = only_mine(_presets(auphonic_fake))
    assert [p.name for p in shown] == ["Mine", "Also mine"]
    assert note == "1 supplied preset hidden."


def test_a_chosen_supplied_preset_stays_outside_the_filter(auphonic_fake: FakeAuphonic) -> None:
    shown, note = only_mine(_presets(auphonic_fake), keep="U2")
    assert [p.name for p in shown] == ["Mine", "Auphonic Voice", "Also mine"]
    assert "Auphonic Voice is shown because it is chosen" in note


def test_when_the_list_does_not_say_nothing_is_hidden(auphonic_fake: FakeAuphonic) -> None:
    auphonic_fake.presets = [("U1", "One"), ("U2", "Two")]  # no marker at all
    shown, note = only_mine(auphonic.list_presets("tok"))
    assert len(shown) == 2 and "did not say which presets are its own" in note
    assert only_mine([]) == ([], "")
