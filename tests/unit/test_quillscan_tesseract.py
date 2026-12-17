import sys
from threading import Event

import pytest

from quill.io.scanning.models import TESSERACT_ID, WINDOWS_ID
from quill.io.scanning.recognition import Preferences, RecognitionError, recognize


@pytest.mark.parametrize(
    ("program", "message"),
    [
        ("import sys; sys.exit(1)", "language data"),
        ("import time; time.sleep(10)", "timed out"),
        ("import sys; sys.stdout.write('x' * 5000000)", "output exceeded"),
    ],
)
def test_engine_failure(tmp_path, program, message):
    image = tmp_path / "fake.py"
    image.write_text(program)
    with pytest.raises(RecognitionError, match=message):
        recognize(
            image,
            Preferences("Tesseract", sys.executable),
            Event(),
            timeout=0.3 if "sleep" in program else 5,
        )


def test_cancel_and_missing_language(tmp_path):
    source = tmp_path / "page.py"
    source.write_text("import time; time.sleep(10)")
    stop = Event()
    stop.set()
    with pytest.raises(RecognitionError, match="stopped"):
        recognize(source, Preferences("Tesseract", sys.executable), stop)
    with pytest.raises(RecognitionError, match="missing"):
        recognize(source, Preferences("Tesseract", sys.executable, "eng", str(tmp_path)), Event())


def test_defaults_and_success(tmp_path):
    path = tmp_path / "ocr.json"
    assert Preferences.load(path).engine == WINDOWS_ID
    prefs = Preferences(TESSERACT_ID, sys.executable, "deu")
    prefs.save(path)
    assert Preferences.load(path) == prefs
    image = tmp_path / "page.py"
    image.write_text("import sys; assert sys.argv[1:] == ['stdout','-l','deu']; print('Hallo')")
    assert recognize(image, prefs, Event()).text.strip() == "Hallo"
