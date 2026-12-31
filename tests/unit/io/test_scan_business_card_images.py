"""Synthetic cards only; exercise segmentation and private orientation entry points."""

from __future__ import annotations

import shutil

import pytest
from PIL import Image, ImageChops, ImageDraw, ImageFont

from quill.io.ocr import OcrCancelledError, OcrLine, OcrResult
from quill.io.scanning.card_split import split_cards, whole_card
from quill.io.scanning.card_upright import orient_card, read_card_as_is, turn_card

_WHITE = (248, 248, 245)
_DARK = (22, 25, 28)
_TEXT = "Test Example\nExample Studio\ncontact@example.invalid"
_FONT = "DejaVuSans.ttf"


def _card(
    portrait: bool = False, *, vertical_line: bool = False, dark_face: bool = False
) -> Image.Image:
    w, h = (126, 210) if portrait else (210, 126)
    face = _DARK if dark_face else _WHITE
    ink = _WHITE if dark_face else _DARK
    card = Image.new("RGBA", (w, h), (*face, 255))
    draw = ImageDraw.Draw(card)
    draw.rectangle((8, 8, 24, 24), fill=(255, 20, 20, 255))  # synthetic orientation marker
    for y in range(35, h - 10, 14):
        draw.rectangle((12, y, w - 26, y + 4), fill=(*ink, 255))
    if vertical_line:
        draw.rectangle((w - 15, 8, w - 11, h - 11), fill=(*ink, 255))
    return card


def _page(
    count: int, angles: tuple[int, ...] = (0,), *, dark_background: bool = True
) -> Image.Image:
    width = 320 * min(count, 5)
    height = 320 * ((count + 4) // 5)
    page = Image.new("RGB", (width, height), _DARK if dark_background else _WHITE)
    for index in range(count):
        card = _card(index % 2 == 1, dark_face=not dark_background, vertical_line=index % 3 == 1)
        card = card.rotate(angles[index % len(angles)], Image.Resampling.BICUBIC, expand=True)
        x, y = 320 * (index % 5) + 160, 320 * (index // 5) + 160
        page.paste(card, (x - card.width // 2, y - card.height // 2), card)
    return page


def _marker(image: Image.Image) -> tuple[float, float] | None:
    r, g, b = image.convert("RGB").split()
    red = r.point(lambda value: 255 if value > 210 else 0)
    green = g.point(lambda value: 255 if value < 75 else 0)
    blue = b.point(lambda value: 255 if value < 75 else 0)
    box = ImageChops.multiply(red, ImageChops.multiply(green, blue)).getbbox()
    if box is None:
        return None
    return ((box[0] + box[2]) / 2 / image.width, (box[1] + box[3]) / 2 / image.height)


def _recognizer(image: Image.Image) -> OcrResult:
    marker = _marker(image)
    upright = marker is not None and marker[0] < 0.3 and marker[1] < 0.3
    if upright:
        return OcrResult(
            _TEXT, "synthetic", lines=[OcrLine(line, 98) for line in _TEXT.splitlines()]
        )
    return OcrResult("xx zz", "synthetic", lines=[OcrLine("xx zz", 22)])


@pytest.mark.parametrize("count", [1, 4, 10])
@pytest.mark.parametrize("dark_background", [True, False])
def test_separate_mixed_glass(count: int, dark_background: bool) -> None:
    page = _page(count, (0, 95, 210, 315, 90, 180, 270, 35, 5, 45), dark_background=dark_background)
    original = page.tobytes()
    result = split_cards(page, expected_count=count)
    assert len(result.cards) == count, result.warning
    assert not result.warning
    assert page.tobytes() == original
    for index, card in enumerate(result.cards):
        left, top, right, bottom = card.source_bounds
        assert 320 * (index % 5) < (left + right) / 2 < 320 * ((index % 5) + 1)
        assert 320 * (index // 5) < (top + bottom) / 2 < 320 * ((index // 5) + 1)
        before = card.image.tobytes()
        read = orient_card(card.image, _recognizer, "tesseract")
        assert not read.orientation_unsure
        assert (
            _marker(read.image) is not None
            and _marker(read.image)[0] < 0.3
            and _marker(read.image)[1] < 0.3
        )
        assert read.recognition.text == _TEXT
        assert card.image.tobytes() == before


@pytest.mark.parametrize("portrait", [False, True])
@pytest.mark.parametrize(
    "angle", [0, 90, 180, 270, 5, 30, 45, 95, 120, 135, 185, 210, 225, 275, 300, 315]
)
def test_card_independent_angles_and_shape(portrait: bool, angle: int) -> None:
    card = _card(portrait, vertical_line=True).rotate(angle, Image.Resampling.BICUBIC, expand=True)
    page = Image.new("RGB", (360, 360), _DARK)
    page.paste(card, ((360 - card.width) // 2, (360 - card.height) // 2), card)
    result = split_cards(page, expected_count=1)
    assert len(result.cards) == 1, result.warning
    calls: list[tuple[int, int]] = []

    def recognize(image: Image.Image) -> OcrResult:
        calls.append(image.size)
        return _recognizer(image)

    reading = orient_card(result.cards[0].image, recognize, "tesseract")
    assert len(calls) == 4
    assert not reading.orientation_unsure
    assert reading.recognition.text == _TEXT
    assert (reading.image.height > reading.image.width) == portrait


def test_touching_and_clipped_are_not_guessed() -> None:
    page = Image.new("RGB", (600, 500), _DARK)
    a = _card()
    page.paste(a, (40, 30), a)
    page.paste(a, (250, 30), a)  # no gap; a too-wide merged rectangle
    page.paste(a, (40, 250), a)
    page.paste(a, (500, 250), a)  # clipped at page edge
    result = split_cards(page, expected_count=4)
    # A nonuniform border is itself reason to stop; no false crops.
    assert len(result.cards) <= 1
    assert result.warning


def test_ambiguous_low_contrast_and_explicit_whole_card() -> None:
    image = Image.new("RGB", (300, 300), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((60, 95, 250, 205), fill=(245, 245, 245))
    assert split_cards(image).cards == ()
    assert "No separate" in split_cards(image).warning
    explicit = whole_card(image)
    assert explicit.image is not image
    assert explicit.source_bounds == (0, 0, 300, 300)


def test_card_count_mismatch_and_limit() -> None:
    assert "Expected 4 cards but found 1" in split_cards(_page(1), expected_count=4).warning
    overflow = split_cards(_page(11))
    assert not overflow.cards
    assert "More than ten" in overflow.warning
    with pytest.raises(ValueError, match="between 1 and 10"):
        split_cards(_page(1), expected_count=11)


@pytest.mark.parametrize("confidence", [99, -1, 20])
def test_uncertain_when_qr_absent_and_ocr_model_does_not_prove_orientation(confidence: int) -> None:
    image = _card()
    calls = []

    def read(candidate: Image.Image) -> OcrResult:
        calls.append(candidate.size)
        return OcrResult(_TEXT, "synthetic", lines=[OcrLine(_TEXT, confidence)])

    result = orient_card(image, read, "tesseract")
    assert len(calls) == 4
    assert result.turns == 0
    assert result.orientation_unsure
    assert "Orientation unsure" in result.message
    assert result.image.tobytes() == image.tobytes()


def test_qr_only_corrects_rotation_and_preserves_raw_contact_payload() -> None:
    zxingcpp = pytest.importorskip("zxingcpp")
    np = pytest.importorskip("numpy")
    payload = "BEGIN:VCARD\r\nVERSION:3.0\r\nFN:Test Example\r\nEND:VCARD"
    barcode = zxingcpp.create_barcode(payload, zxingcpp.BarcodeFormat.QRCode)
    logo = Image.fromarray(np.array(zxingcpp.write_barcode_to_image(barcode, scale=5))).convert(
        "RGB"
    )
    w, h = logo.size
    card = Image.new("RGB", (w * 2, h + 40), _WHITE)
    card.paste(logo, (20, 20))

    def empty(_candidate: Image.Image) -> OcrResult:
        return OcrResult("", "synthetic")

    for turns in range(4):
        original = turn_card(card, turns)
        result = orient_card(original, empty, "tesseract")
        assert not result.orientation_unsure
        assert result.turns == (-turns) % 4
        assert result.image.tobytes() == card.tobytes()
        assert len(result.contact_codes) == 1
        assert result.contact_codes[0].splitlines() == payload.splitlines()


def test_manual_turn_and_cancellation() -> None:
    card = _card()
    rotated = turn_card(card, 1)
    restored = turn_card(rotated, -1)
    assert restored.tobytes() == card.tobytes()
    calls = 0

    def read(candidate: Image.Image) -> OcrResult:
        nonlocal calls
        calls += 1
        return _recognizer(candidate)

    result = read_card_as_is(restored, read, "tesseract")
    assert calls == 1
    assert result.recognition.text == _TEXT
    with pytest.raises(OcrCancelledError):
        orient_card(card, read, "tesseract", cancelled=lambda: calls >= 2)
    assert calls == 2
    with pytest.raises(OcrCancelledError):
        split_cards(_page(4), cancelled=lambda: True)


@pytest.mark.skipif(
    shutil.which("tesseract") is None, reason="Optional local Tesseract runtime not installed"
)
@pytest.mark.parametrize("turns", [0, 1, 2, 3])
def test_real_local_ocr_on_synthetic_printed_text(turns: int) -> None:
    card = Image.new("RGB", (720, 420), "white")
    draw = ImageDraw.Draw(card)
    try:
        font = ImageFont.truetype(_FONT, 40)
    except OSError:
        pytest.skip("Synthetic font not installed")
    draw.multiline_text(
        (30, 50),
        "Test Example\nExample Studio\nResearch Engineer\ncontact@example.invalid\nPhone 555 0100",
        fill="black",
        font=font,
        spacing=24,
    )

    from threading import Event

    from quill.io.scanning.card_workflow import card_reader
    from quill.io.scanning.recognition import Preferences

    read = card_reader(Preferences(engine="tesseract"), Event())

    # This test does invoke a real local OCR model; it may conservatively
    # leave direction unsure but must never be confident about a wrong turn.
    reading = orient_card(turn_card(card, turns), read, "tesseract")
    assert not reading.recognition.error
    if turns == 0:
        assert "Example Studio" in reading.recognition.text
    if not reading.orientation_unsure:
        assert reading.turns == (-turns) % 4
        assert "Example Studio" in reading.recognition.text
