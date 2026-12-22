"""A second model reads a page when the first reads it poorly (qs.md Part 4, item 3).

Synthetic results only: ``read`` is a table of what each model "returns".
"""

import pytest

from quill.io.ocr import OcrCancelledError, OcrFailedError, OcrLine, OcrResult
from quill.io.scanning import smart_read
from quill.io.scanning.models import (
    PPOCRV5_MOBILE_ID,
    PPOCRV5_MOBILE_IDS,
    RAPIDOCR_V6_ID,
    TESSERACT_ID,
    WINDOWS_ID,
    plain_label,
)


def result(text, *confidences):
    lines = [OcrLine(f"line {i}", c) for i, c in enumerate(confidences)]
    return OcrResult(text=text, engine="synthetic", lines=lines)


def reader(table, asked):
    def read(model_id):
        asked.append(model_id)
        outcome = table[model_id]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    return read


READY = (WINDOWS_ID, TESSERACT_ID, RAPIDOCR_V6_ID)


def test_multilingual_mobile_does_not_fall_back_to_an_unrelated_language():
    for model_id in PPOCRV5_MOBILE_IDS:
        if model_id != PPOCRV5_MOBILE_ID:
            assert smart_read.second_choice(model_id, READY, "eng") is None
    assert smart_read.second_choice(PPOCRV5_MOBILE_ID, READY, "eng") == TESSERACT_ID


@pytest.mark.parametrize("language", ["ara", "eng+ara", "fra", "", "unknown"])
def test_tesseract_does_not_fall_back_to_english_for_unproven_languages(language):
    assert smart_read.second_choice(TESSERACT_ID, READY, language) is None


def test_system_and_multilingual_primary_language_is_not_assumed():
    assert smart_read.second_choice(WINDOWS_ID, READY, "eng") is None
    assert smart_read.second_choice(RAPIDOCR_V6_ID, READY, "eng") is None


def test_unavailable_compatible_fallback_is_explained():
    asked = []
    outcome = smart_read.read_best(
        reader({TESSERACT_ID: result("نص", 30)}, asked),
        TESSERACT_ID,
        READY,
        second_model=True,
        language="ara",
    )
    assert asked == [TESSERACT_ID]
    assert "compare models manually" in smart_read.outcome_sentence(outcome)


def test_primary_failure_explains_suppressed_fallback():
    with pytest.raises(OcrFailedError, match="compare models manually"):
        smart_read.read_best(
            reader({TESSERACT_ID: OcrFailedError("missing language")}, []),
            TESSERACT_ID,
            READY,
            second_model=True,
            language="ara",
        )


def test_a_confident_reading_asks_no_second_model():
    asked = []
    table = {RAPIDOCR_V6_ID: result("Dear reader", 95, 92)}
    outcome = smart_read.read_best(reader(table, asked), RAPIDOCR_V6_ID, READY, second_model=True)
    assert asked == [RAPIDOCR_V6_ID]
    assert not outcome.switched
    assert smart_read.outcome_sentence(outcome) == ""


def test_a_poor_reading_tries_the_next_model_and_keeps_the_better():
    asked = []
    table = {
        PPOCRV5_MOBILE_ID: result("Dcar rcader", 50, 40),
        TESSERACT_ID: result("Dear reader", 90, 55),
    }
    outcome = smart_read.read_best(
        reader(table, asked), PPOCRV5_MOBILE_ID, READY, second_model=True, language="eng"
    )
    assert asked == [PPOCRV5_MOBILE_ID, TESSERACT_ID]
    assert outcome.switched and outcome.kept.text == "Dear reader"
    sentence = smart_read.outcome_sentence(outcome)
    assert sentence.startswith("Read with Tesseract, because PP-OCRv5")
    assert sentence.endswith("1 line worth checking.")


def test_the_first_reading_is_kept_when_the_second_is_no_better():
    asked = []
    table = {PPOCRV5_MOBILE_ID: result("text", 50), TESSERACT_ID: result("txet", 40)}
    outcome = smart_read.read_best(
        reader(table, asked), PPOCRV5_MOBILE_ID, READY, second_model=True, language="eng"
    )
    assert not outcome.switched and outcome.kept.text == "text"
    assert smart_read.outcome_sentence(outcome) == "1 line worth checking."


def test_switched_off_means_one_reading_only():
    asked = []
    table = {RAPIDOCR_V6_ID: result("Dcar", 30)}
    smart_read.read_best(reader(table, asked), RAPIDOCR_V6_ID, READY, second_model=False)
    assert asked == [RAPIDOCR_V6_ID]


def test_a_failed_first_model_is_rescued_by_the_second():
    asked = []
    table = {
        TESSERACT_ID: OcrFailedError("Tesseract timed out."),
        RAPIDOCR_V6_ID: result("Hello", 90),
    }
    outcome = smart_read.read_best(
        reader(table, asked), TESSERACT_ID, READY, second_model=True, language="eng"
    )
    assert outcome.kept.text == "Hello"
    assert "because Tesseract could not read it" in smart_read.outcome_sentence(outcome)


def test_every_model_failing_raises_the_first_reason():
    table = {
        TESSERACT_ID: OcrFailedError("Tesseract timed out."),
        RAPIDOCR_V6_ID: OcrFailedError("other"),
    }
    with pytest.raises(OcrFailedError, match="Tesseract timed out"):
        smart_read.read_best(
            reader(table, []), TESSERACT_ID, READY, second_model=True, language="eng"
        )


def test_stopping_is_never_mistaken_for_a_failure():
    table = {RAPIDOCR_V6_ID: OcrCancelledError("stopped")}
    with pytest.raises(OcrCancelledError):
        smart_read.read_best(reader(table, []), RAPIDOCR_V6_ID, READY, second_model=True)


def test_a_blank_page_or_no_confidence_is_not_poor():
    assert not smart_read.reads_poorly(
        smart_read.ScanRecognition.from_result("w", result(""), elapsed_ms=0)
    )
    assert not smart_read.reads_poorly(
        smart_read.ScanRecognition.from_result("w", result("words", -1), elapsed_ms=0)
    )


def test_generative_and_experimental_models_are_never_asked_unbidden():
    assert smart_read.second_choice(WINDOWS_ID, ["docling", "openvino"]) is None


def test_plain_labels_lead_with_what_the_model_is_good_at():
    assert plain_label(TESSERACT_ID) == "Best for many languages (Tesseract)"
    assert plain_label("no-such-model") == "no-such-model"
