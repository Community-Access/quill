"""Declined pictures (#2277) and "Edited by you" (#2281), the wx-free half.

A refusal is noticed conservatively and kept as its own state; a person's edit
saved in the descriptions document is read back and protected, and the one
saved into copies; provenance goes into the copy's file.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from quill.core.ai import picture_batch as batch
from quill.core.ai.picture_batch_document import adopt_document_edits
from quill.core.ai.picture_declines import (
    declined_reason,
    is_declined,
    is_declined_failure,
    retry_styles,
    retry_words,
)

DECLINED = [
    "I'm sorry, but I can't help with that.",
    "I’m sorry, I can’t describe this image.",
    "I cannot describe this picture.",
    "Sorry, I am unable to provide a description of this image.",
    "Unfortunately, I'm not able to assist with this request.",
    "I must decline to describe this photo.",
    "I'm not comfortable describing this image.",
    "This image violates our content policy, so I can't describe it.",
]
DESCRIBED = [
    "A woman in a red coat walks a dog along a beach at sunset.",
    "I can't identify the person, but the picture shows a man in a blue shirt at a desk.",
    "I can't read the sign clearly. A shop front with a green awning and two bicycles.",
    "Sorry to say the photo is blurry: a cat, mostly grey, asleep on a sofa.",
    "I'm sorry, but I can't help with that. " + "The picture shows a busy market. " * 20,
    "",
]


@pytest.mark.parametrize("text", DECLINED)
def test_a_refusal_is_noticed(text: str) -> None:
    assert is_declined(text)


@pytest.mark.parametrize("text", DESCRIBED)
def test_a_description_with_a_caveat_is_still_a_description(text: str) -> None:
    assert not is_declined(text)


def test_the_providers_policy_refusal_is_a_decline_and_other_failures_are_not() -> None:
    assert is_declined_failure("OpenAI said: Your request was rejected by our content_policy.")
    assert is_declined_failure("Gemini said: blocked for safety reasons (finish_reason SAFETY).")
    assert not is_declined_failure("The connection timed out. Nothing was described.")
    assert not is_declined_failure("Rate limited; try again in a minute.")


def test_the_reason_is_the_first_sentence_short_enough_to_list() -> None:
    assert declined_reason("I can't help with that. Try another picture.") == (
        "I can't help with that."
    )
    long = "I cannot describe this picture because " + "it seems to show something " * 10 + "."
    reason = declined_reason(long)
    assert len(reason) <= 140 and reason.endswith("…")


def test_the_retry_ladder_is_technical_then_artistic_and_never_for_a_custom_prompt() -> None:
    assert retry_styles("accessibility") == ("technical", "artistic")
    assert retry_styles("technical") == ("artistic",)
    assert retry_styles("artistic") == ("technical",)
    assert retry_styles("my-own-prompt") == ()
    assert retry_words("accessibility") == "the Technical style, then the Artistic style"
    assert retry_words("my-own-prompt") == ""


def test_the_question_names_the_retry_and_that_declines_do_not_count(tmp_path: Path) -> None:
    folder = tmp_path / "pics"
    for n in range(3):
        _picture(folder / f"p{n}.png")
    plan = batch.plan_batch(folder, tmp_path / "r", ceiling=2)
    sentence = batch.confirmation_sentence(
        plan, "OpenAI", retry="the Technical style, then the Artistic style"
    )
    assert "A picture the AI declines is asked again in the Technical style, then the " in (
        sentence
    )
    assert "A picture the AI declines does not count, and the next one takes its place." in (
        sentence
    )


def test_the_end_sentence_counts_described_retried_declined_and_unreadable_apart() -> None:
    sentence = batch.finished_sentence(
        4,
        ["broken.heic"],
        declined=[("beach.jpg", "I can't help with that.")],
        retried=[("party.jpg", "Technical")],
    )
    assert sentence == (
        "Described 4 pictures. 1 picture was described after a retry: party.jpg in the "
        "Technical style. The AI declined 1 picture. beach.jpg: I can't help with that. "
        "1 picture could not be read: broken.heic."
    )


def test_a_declined_count_is_finished_but_not_described() -> None:
    counter = batch.ProgressCounter(3)
    counter.step(declined=True)
    counter.step()
    assert (counter.described, counter.declined, counter.finished) == (1, 1, 2)


# -- edits, provenance and the chosen description ---------------------------------- #


def _picture(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (16, 12), "orange").save(path)
    return path


def _ai(text: str, **changes) -> batch.Description:
    values = {
        "text": text,
        "connection": "own_key",
        "provider": "claude",
        "model": "claude-sonnet-5",
        "style": "accessibility",
        "style_title": "Accessibility",
        "at": "2026-12-09T10:00:00",
    }
    values.update(changes)
    return batch.Description(**values)


def _keep(results: Path, folder: Path, picture: Path, *descriptions) -> None:
    result = batch.new_result(folder, picture)
    for description in descriptions:
        result = batch.with_description(result, description)
    batch.save_result(batch.result_path(results, folder, picture), result)


def _only(results: Path) -> batch.PictureResult:
    (result,) = batch.load_results(results)
    return result


def test_an_edit_saved_in_the_document_is_read_back_as_edited_by_you(tmp_path: Path) -> None:
    folder, results = tmp_path / "Trip", tmp_path / "results"
    picture = _picture(folder / "sub" / "boat.png")
    _keep(results, folder, picture, _ai("A boat on a lake."))
    document = batch.write_document(results, folder)
    text = document.read_text(encoding="utf-8")
    assert "- Folder: sub" in text and "A boat on a lake." in text
    document.write_text(
        text.replace("A boat on a lake.", "Dad's red rowing boat on Loch Ness."), encoding="utf-8"
    )
    assert adopt_document_edits(results, folder, now="2026-12-10T09:00:00") == 1
    edited = _only(results).descriptions[0]
    assert edited.text == "A boat on a lake."  # what the AI wrote is kept
    assert edited.words == "Dad's red rowing boat on Loch Ness." and edited.edited
    again = batch.write_document(results, folder).read_text(encoding="utf-8")
    assert "Dad's red rowing boat on Loch Ness." in again
    assert "Edited by you on 2026-12-10." in again
    assert adopt_document_edits(results, folder) == 0  # an unchanged document adds nothing


def test_an_edit_to_the_second_of_two_descriptions_lands_on_the_second(tmp_path: Path) -> None:
    folder, results = tmp_path / "pics", tmp_path / "results"
    picture = _picture(folder / "cake.png")
    _keep(results, folder, picture, _ai("A cake."), _ai("A tall cake.", style_title="Detailed"))
    document = batch.write_document(results, folder)
    text = document.read_text(encoding="utf-8")
    assert "### Description 2: Detailed style" in text
    document.write_text(text.replace("A tall cake.", "Gran's lemon cake."), encoding="utf-8")
    assert adopt_document_edits(results, folder) == 1
    first, second = _only(results).descriptions
    assert not first.edited and second.words == "Gran's lemon cake."


def test_the_edit_stays_the_chosen_one_when_a_newer_description_is_held(tmp_path: Path) -> None:
    edited = _ai("A dog.", edited_text="Biscuit, our spaniel.", edited_at="2026-12-10")
    newer = _ai("A brown dog on grass.", held=True)
    declined = _ai("I can't help with that.", declined=True)
    result = batch.PictureResult("p.png", "p.png", 1, 0.0, descriptions=(edited, newer, declined))
    assert batch.chosen_description(result) is edited
    chosen = batch.PictureResult("p.png", "p.png", 1, 0.0, descriptions=(edited, _ai("New.")))
    assert batch.chosen_description(chosen).text == "New."  # you said the new one wins
    only_declined = batch.PictureResult("p.png", "p.png", 1, 0.0, descriptions=(declined,))
    assert batch.chosen_description(only_declined) is None


def test_every_new_field_survives_the_results_file(tmp_path: Path) -> None:
    folder, results = tmp_path / "pics", tmp_path / "results"
    picture = _picture(folder / "a.png")
    _keep(
        results,
        folder,
        picture,
        _ai("I can't help with that.", declined=True),
        _ai("A lamp.", style="technical", retried_after="Accessibility", held=True),
        _ai("A desk lamp.", edited_text="My reading lamp.", edited_at="2026-12-10T08:00:00"),
    )
    declined, retried, edited = _only(results).descriptions
    assert declined.declined and not retried.declined
    assert retried.retried_after == "Accessibility" and retried.held
    assert edited.edited_text == "My reading lamp." and edited.edited_at.startswith("2026-12-10")


def test_a_declined_description_is_listed_in_the_document_never_as_words(tmp_path: Path) -> None:
    folder, results = tmp_path / "pics", tmp_path / "results"
    picture = _picture(folder / "a.png")
    _keep(
        results,
        folder,
        picture,
        _ai("I can't help with that.", declined=True),
        _ai("A lamp.", style="technical", style_title="Technical", retried_after="Accessibility"),
    )
    text = batch.write_document(results, folder).read_text(encoding="utf-8")
    assert (
        "### Description 1: Accessibility style, My own key (Anthropic Claude), claude-sonnet-5, "
        in (text)
    )
    assert "declined" in text and "The AI declined: I can't help with that." in text
    assert "Written after the Accessibility style was declined." in text


def test_save_described_copies_writes_the_edit_and_its_provenance(tmp_path: Path) -> None:
    from quill.io.picture_description_read import read_description
    from quill.io.picture_metadata import write_described_copies

    folder, results = tmp_path / "pics", tmp_path / "results"
    picture = _picture(folder / "a.png")
    _keep(
        results,
        folder,
        picture,
        _ai("A dog.", edited_text="Biscuit, our spaniel.", edited_at="2026-12-10T08:00:00"),
        _ai("A brown dog on grass.", held=True),
    )
    outcome = write_described_copies(batch.load_results(results), tmp_path / "copies")
    assert outcome.edited == 1 and "1 holds a description you edited." in outcome.sentence("x")
    found = read_description(outcome.written[0])
    assert found.alt == "Biscuit, our spaniel."
    assert found.provenance.origin == "edited" and found.provenance.model == "claude-sonnet-5"
    assert found.provenance.edited_at == "2026-12-10T08:00:00"
    assert found.provenance.described_by == "My own key (Anthropic Claude)"
    assert found.provenance.app == "QUILL Studio"


def test_pictures_keeping_their_own_words_are_left_out_by_name(tmp_path: Path) -> None:
    from quill.io.picture_metadata import write_described_copies

    folder, results = tmp_path / "pics", tmp_path / "results"
    picture = _picture(folder / "a.png")
    _keep(results, folder, picture, _ai("A dog."))
    outcome = write_described_copies(
        batch.load_results(results), tmp_path / "copies", keep_own=[str(picture)]
    )
    assert outcome.written == [] and outcome.kept_own == ["a.png"]
    assert "keeping the description already in its file" in outcome.sentence("copies")
