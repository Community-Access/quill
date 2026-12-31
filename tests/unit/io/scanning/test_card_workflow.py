"""Experimental Scan's production local worker and reviewed export policy."""

from dataclasses import replace
from threading import Event

import pytest
from PIL import Image, ImageDraw

from quill.io.ocr import OcrLine, OcrResult
from quill.io.scanning import card_workflow
from quill.io.scanning.options import ScanOptions
from quill.io.scanning.recognition import Preferences
from quill.io.vcard import export_contacts


def test_default_and_explicit_experimental_preference(tmp_path):
    path = tmp_path / "options.json"
    assert not ScanOptions.load(path).experimental_business_cards
    replace(ScanOptions(), experimental_business_cards=True).save(path)
    assert ScanOptions.load(path).experimental_business_cards
    ScanOptions().save(path)
    assert not ScanOptions.load(path).experimental_business_cards


def test_worker_review_and_export(tmp_path, monkeypatch):
    text = "Name: Test Example\nCompany: Example LLC\nEmail: test@example.invalid"
    paths = []

    def recognize(path, prefs, stop):
        assert path.is_file()
        paths.append(path)
        return OcrResult(text, "Synthetic", lines=[OcrLine(line, 95) for line in text.splitlines()])

    monkeypatch.setattr(card_workflow, "recognize_card", recognize)
    page = Image.new("RGB", (500, 300), "black")
    ImageDraw.Draw(page).rectangle((50, 50, 450, 250), fill="white")
    before = page.tobytes()
    results, warning = card_workflow.process_cards(page, 1, True, Preferences(), Event())
    assert len(results) == 1 and not warning
    assert page.tobytes() == before
    assert len(paths) == 4 and all(not path.exists() for path in paths)
    card = card_workflow.Draft.from_reading(results[0])
    with pytest.raises(ValueError, match="Review"):
        card_workflow.selected_contacts([card])
    card.reviewed = True
    card.contact = replace(card.contact, first_name="Test", last_name="Example")
    file = tmp_path / "reviewed.vcf"
    assert export_contacts(card_workflow.selected_contacts([card]), file) == (file,)
    assert "test@example.invalid" in file.read_text()
    card.skipped = True
    with pytest.raises(ValueError, match="No contacts"):
        card_workflow.selected_contacts([card])


def test_pair_reads_back_independently_and_requires_review_again():
    from quill.io.scanning.attempts import ScanRecognition
    from quill.io.scanning.card_upright import CardReading

    front = CardReading(
        Image.new("RGB", (200, 100)),
        ScanRecognition("local", "Synthetic", "Name: Test Example\nEmail: bad@example.invalid"),
    )
    back = CardReading(
        Image.new("RGB", (100, 200)),
        ScanRecognition("local", "Synthetic", "Email: also-bad@example.invalid"),
        turns=1,
        contact_codes=(
            "BEGIN:VCARD\nVERSION:3.0\nN:Example;Test;;;\n"
            "EMAIL:verified@example.invalid\nEND:VCARD",
        ),
    )
    draft = card_workflow.Draft.from_reading(front)
    draft.reviewed = True
    paired = draft.with_reading(back, back=True)
    assert paired.reading is front and paired.back is back and paired.back.turns == 1
    assert paired.contact.emails == ("verified@example.invalid",)
    assert not paired.reviewed and paired.undo[-1] is None
    with pytest.raises(ValueError, match="Review"):
        card_workflow.selected_contacts([paired])
