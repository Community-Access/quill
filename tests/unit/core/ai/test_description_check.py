"""Check AI Description's core: the shipped sample, the synonym lists, the verdicts,
the saved result and its place in the diagnostic bundle (#2284)."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from quill.core.ai import description_check as check
from quill.core.ai.description_check import (
    EXPECTED,
    SAMPLE_PATH,
    bundle_text,
    check_answer,
    consent_question,
    failed_result,
    load_result,
    render_sample,
    result_path,
    save_result,
)

GOOD = (
    "The picture shows three shapes on a white background: a red circle on the left, "
    "a blue square in the middle and a green triangle on the right."
)


def test_the_shipped_sample_is_exactly_what_render_sample_draws() -> None:
    assert SAMPLE_PATH.is_file(), "regenerate: python -m quill.core.ai.description_check --write"
    assert SAMPLE_PATH.read_bytes() == render_sample()
    assert check.main([]) == 0


def test_the_sample_is_tiny_and_holds_the_three_shapes() -> None:
    from PIL import Image

    data = render_sample()
    assert len(data) < 4_096
    with Image.open(SAMPLE_PATH) as image:
        assert image.size == (384, 160)
        assert image.getpixel((64, 80)) == (214, 32, 32)  # the red circle
        assert image.getpixel((192, 80)) == (32, 72, 214)  # the blue square
        assert image.getpixel((320, 110)) == (24, 150, 56)  # the green triangle
        assert image.getpixel((2, 2)) == (255, 255, 255)


def test_the_sample_ships_inside_the_package() -> None:
    import quill

    assert Path(quill.__file__).resolve().parent in SAMPLE_PATH.parents


def test_a_good_answer_passes_and_names_everything() -> None:
    result = check_answer(GOOD, connection="OpenAI on your ChatGPT plan", model="gpt-x")
    assert result.verdict == "passed"
    assert result.missed == ()
    assert result.sentence() == (
        "Check AI Description passed. The answer from OpenAI on your ChatGPT plan, gpt-x, "
        "named all 6 things in the sample: a circle, a square, a triangle, red, blue and "
        "green. Your AI, account and model can describe pictures."
    )


@pytest.mark.parametrize(
    ("answer", "name"),
    [
        ("A crimson disc.", "a circle"),
        ("A round shape.", "a circle"),
        ("Two dots.", "a circle"),
        ("A navy rectangle.", "a square"),
        ("Some boxes.", "a square"),
        ("A triangular shape.", "a triangle"),
        ("A pyramid.", "a triangle"),
        ("Scarlet.", "red"),
        ("Cobalt.", "blue"),
        ("Emerald.", "green"),
        ("GREEN", "green"),
    ],
)
def test_synonyms_count(answer: str, name: str) -> None:
    assert name in check_answer(answer).found


@pytest.mark.parametrize(
    ("answer", "name"),
    [
        ("A reddish boredom.", "red"),  # "red" inside another word does not count
        ("Squarely unclear.", "a square"),
        ("Bluetooth logo.", "blue"),
    ],
)
def test_a_word_inside_another_word_does_not_count(answer: str, name: str) -> None:
    assert name not in check_answer(answer).found


def test_every_expected_thing_has_words_and_they_are_lowercase() -> None:
    assert len(EXPECTED) == 6
    for item in EXPECTED:
        assert item.words and all(w == w.lower() for w in item.words)


def test_half_or_more_is_partly() -> None:
    result = check_answer("A red circle and a blue square.")
    assert result.verdict == "partly"
    assert result.missed == ("a triangle", "green")
    assert result.sentence() == (
        "Check AI Description partly passed. The answer named 4 of the 6 things in the "
        "sample. It missed a triangle and green. Descriptions work but may leave things "
        "out; another model may do better."
    )


def test_less_than_half_fails() -> None:
    result = check_answer("A photograph of a cat on a sofa, maybe red.")
    assert result.verdict == "failed"
    assert "named only red." in result.sentence()
    assert "Choose another model or AI and check again." in result.sentence()


def test_nothing_named_fails() -> None:
    sentence = check_answer("A landscape.").sentence()
    assert "named none of them." in sentence


def test_an_empty_answer_fails_and_says_nothing_came_back() -> None:
    result = check_answer("   ", connection="My own key")
    assert result.verdict == "failed"
    assert result.sentence().startswith(
        "Check AI Description failed: no description came back from My own key."
    )


def test_a_failed_request_is_an_error_with_the_services_sentence() -> None:
    result = failed_result("The key was refused. Nothing was sent.", connection="My own key")
    assert result.verdict == "error"
    assert result.sentence() == (
        "Check AI Description could not finish. The key was refused. Nothing was sent."
    )


def test_the_consent_question_names_the_sample_and_the_receiver() -> None:
    question = consent_question("OpenAI, billed to your own key")
    assert "one small sample picture that comes with QUILL" in question
    assert "nothing of yours" in question
    assert "to OpenAI, billed to your own key" in question
    assert question.endswith("Send it?")


def test_the_result_is_saved_atomically_and_read_back(tmp_path: Path) -> None:
    result = check_answer(GOOD, connection="QUILL's free AI", model="m1")
    path = save_result(result, tmp_path)
    assert path == result_path(tmp_path) == tmp_path / "diagnostics" / "ai-description-check.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["verdict"] == "passed"
    assert saved["model"] == "m1"
    assert saved["answer"] == GOOD
    assert len(saved["sample_sha256"]) == 64
    assert load_result(tmp_path) == saved


def test_no_saved_result_is_no_bundle_text(tmp_path: Path) -> None:
    assert load_result(tmp_path) is None
    assert bundle_text(tmp_path) == ""


def test_bundle_text_says_who_answered_and_wraps_the_answer(tmp_path: Path) -> None:
    save_result(check_answer(GOOD * 3, connection="My own key", model="gpt-x"), tmp_path)
    text = bundle_text(tmp_path)
    assert text.startswith("Check AI Description, last run\n")
    assert "Verdict: passed" in text and "Connection: My own key" in text
    assert "Model: gpt-x" in text
    assert all(len(line) <= 100 for line in text.splitlines())


def test_the_diagnostic_bundle_carries_the_last_check(quill_data_dir: Path) -> None:
    from quill.stability.crash_report import build_diagnostic_bundle

    save_result(failed_result("The plan's limit was reached.", connection="ChatGPT plan"))
    bundle = build_diagnostic_bundle(output_path=quill_data_dir / "bundle.zip")
    with zipfile.ZipFile(bundle) as archive:
        text = archive.read("ai-description-check.txt").decode("utf-8")
        metadata = json.loads(archive.read("metadata.json"))
    assert "Verdict: error" in text
    assert "Error: The plan's limit was reached." in text
    assert "ai-description-check.txt" in metadata["redaction"]


def test_a_bundle_without_a_check_has_no_such_file(quill_data_dir: Path) -> None:
    from quill.stability.crash_report import build_diagnostic_bundle

    bundle = build_diagnostic_bundle(output_path=quill_data_dir / "bundle.zip")
    with zipfile.ZipFile(bundle) as archive:
        assert "ai-description-check.txt" not in archive.namelist()
