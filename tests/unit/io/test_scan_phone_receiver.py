"""Receive from phone over Wi-Fi: the code, the limits and the files (qs.md stage 13).

A real server on loopback, driven by a real HTTP client: the guards are only
worth what a request that breaks them proves.
"""

import time
import urllib.error
import urllib.request
import uuid

import pytest

from quill.io.scanning import phone_receiver as pr

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
HEIC = b"\x00\x00\x00\x18ftypheic" + b"\x00" * 64


def test_files_are_judged_by_their_first_bytes():
    assert pr.kind_of(JPEG) == ".jpg" and pr.kind_of(PNG) == ".png"
    assert pr.kind_of(HEIC) == ".heic" and pr.kind_of(b"%PDF-1.7") == ".pdf"
    assert pr.kind_of(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == ".webp"
    assert pr.kind_of(b"MZ\x90\x00 an exe") == ""


def test_only_local_network_addresses_count():
    assert pr.is_private("192.168.1.20") and pr.is_private("10.0.0.5")
    assert pr.is_private("172.20.1.1") and not pr.is_private("172.32.1.1")
    assert not pr.is_private("8.8.8.8") and not pr.is_private("")


def form(*files):
    boundary = uuid.uuid4().hex
    body = b""
    for name, data in files:
        body += (
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="pages"; filename="{name}"\r\n'
                "Content-Type: application/octet-stream\r\n\r\n"
            ).encode()
            + data
            + b"\r\n"
        )
    body += f"--{boundary}--\r\n".encode()
    return f"multipart/form-data; boundary={boundary}", body


def test_a_form_yields_only_readable_files_within_the_limits(monkeypatch):
    kind, body = form(("a.jpg", JPEG), ("b.exe", b"MZ nothing"), ("c.png", PNG))
    assert [suffix for suffix, _ in pr.files_in(kind, body)] == [".jpg", ".png"]
    with pytest.raises(ValueError, match="Choose a photo"):
        pr.files_in(*form(("b.exe", b"MZ nothing")))
    with pytest.raises(ValueError, match="not a file upload"):
        pr.files_in("text/plain", b"hello")
    monkeypatch.setattr(pr, "MAX_FILES", 1)
    with pytest.raises(ValueError, match="1 files or fewer"):
        pr.files_in(*form(("a.jpg", JPEG), ("c.png", PNG)))


@pytest.fixture
def receiver(tmp_path):
    got, closed = [], []
    receiver = pr.Receiver(tmp_path / "in", got.extend, closed.append, host="127.0.0.1")
    receiver.start()
    receiver.got, receiver.closed_with = got, closed
    yield receiver
    receiver.stop()


def fetch(url, data=None, kind=None):
    request = urllib.request.Request(url, data=data, headers={"Content-Type": kind} if kind else {})
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()


def test_the_right_code_gets_the_page_and_a_wrong_one_nothing(receiver):
    status, body = fetch(receiver.address)
    assert status == 200 and "Take photo or choose files" in body and 'lang="en"' in body
    base = receiver.address.rsplit("/", 1)[0]
    assert fetch(f"{base}/000000x")[0] == 404
    assert fetch(base + "/")[0] == 404


def test_sent_pictures_are_kept_and_handed_on(receiver):
    kind, body = form(("a.jpg", JPEG), ("b.heic", HEIC))
    status, text = fetch(receiver.address, body, kind)
    assert status == 200 and "2 pages sent to QUILL Scan." in text
    assert [p.suffix for p in receiver.got] == [".jpg", ".heic"]
    assert receiver.got[0].read_bytes() == JPEG and receiver.received == 2


def test_a_send_with_nothing_readable_is_refused_and_explained(receiver):
    status, text = fetch(receiver.address, *reversed(form(("x.exe", b"MZ"))))
    assert status == 400 and receiver.got == []
    # Said in words, first in the title a screen reader reads on load, and tied to the control.
    assert "<title>Not sent: Choose a photo" in text
    assert '<p id="result">Not sent: Choose a photo' in text
    assert 'aria-invalid="true" aria-describedby="result"' in text


def test_a_result_leads_the_title_and_the_page():
    text = pr.page("123456", "2 pages sent to QUILL Scan.").decode()
    assert "<title>2 pages sent to QUILL Scan. - Send to QUILL Scan</title>" in text
    assert text.index('id="result"') < text.index("<h1>")
    assert "aria-invalid" not in text and 'id="result"' not in pr.page("123456").decode()


def test_too_many_wrong_codes_close_the_receiver(receiver, monkeypatch):
    monkeypatch.setattr(pr, "WRONG_CODES", 3)
    base = receiver.address.rsplit("/", 1)[0]
    for guess in ("111111", "222222", "333333"):
        fetch(f"{base}/{guess}")
    assert receiver.closed_with == ["Receive from Phone closed after too many wrong addresses."]
    assert receiver.server is None


def test_ten_quiet_minutes_count_as_idle(receiver):
    assert not receiver.idle()
    assert receiver.idle(time.monotonic() + pr.IDLE_SECONDS + 1)


@pytest.fixture
def checking_receiver(tmp_path):
    """A receiver with Scan's own page check, as the app builds it."""
    from quill.io.scanning.inbox import check_picture

    got = []
    receiver = pr.Receiver(
        tmp_path / "in", got.extend, lambda _r: None, host="127.0.0.1", check=check_picture
    )
    receiver.start()
    receiver.got = got
    yield receiver
    receiver.stop()


def _picture(kind, **save):
    import io

    from PIL import Image

    data = io.BytesIO()
    frames = [Image.new("RGB", (60, 40), "white"), Image.new("RGB", (60, 40), "black")]
    if save.pop("two", False):
        frames[0].save(data, kind, save_all=True, append_images=frames[1:], **save)
    else:
        frames[0].save(data, kind, **save)
    return data.getvalue()


def test_a_picture_scan_cannot_make_a_page_of_is_told_to_the_phone(checking_receiver):
    """Once, a refused photo was reported as sent and dropped in silence (2026-12-08)."""
    good = _picture("JPEG")
    animated = _picture("TIFF", two=True)
    status, text = fetch(
        checking_receiver.address, *reversed(form(("a.jpg", good), ("b.tif", animated)))
    )
    assert status == 200
    assert "1 page sent to QUILL Scan. 1 picture was not sent: Choose a single picture" in text
    assert len(checking_receiver.got) == 1 and checking_receiver.received == 1
    assert len(list(checking_receiver.folder.iterdir())) == 1  # the refused one is not kept


def test_when_every_picture_is_refused_the_phone_hears_not_sent(checking_receiver):
    status, text = fetch(
        checking_receiver.address, *reversed(form(("b.tif", _picture("TIFF", two=True))))
    )
    assert status == 400 and checking_receiver.got == []
    assert "Not sent: Choose a single picture" in text


def test_a_phone_photo_with_a_second_picture_is_received(checking_receiver):
    status, text = fetch(
        checking_receiver.address, *reversed(form(("p.jpg", _picture("MPO", two=True))))
    )
    assert status == 200 and "1 page sent to QUILL Scan." in text and "not sent" not in text
