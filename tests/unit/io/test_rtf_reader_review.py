"""RTF reader fixes from the shared-components review (#2233)."""

from __future__ import annotations

from quill.io.rtf import rtf_to_markdown

_HEAD = "{" + chr(92) + "rtf1" + chr(92) + "ansi" + chr(92) + "ansicpg1252 "
_BS = chr(92)


def _doc(body: str) -> str:
    return _HEAD + body + "}"


def test_word_curly_quotes_and_dashes_decode_through_the_code_page() -> None:
    body = f"{_BS}'93hi{_BS}'94 {_BS}'97 ok{_BS}par"
    text = rtf_to_markdown(_doc(body))
    assert "“hi”" in text
    assert "—" in text
    assert not any(0x80 <= ord(c) <= 0x9F for c in text)


def test_a_surrogate_pair_becomes_one_astral_character() -> None:
    # U+1F600 as Word writes it: two signed 16-bit \u values, each followed by ?.
    body = f"{_BS}u-10179?{_BS}u-8704?{_BS}par"
    text = rtf_to_markdown(_doc(body))
    assert "\U0001f600" in text
    assert not any(0xD800 <= ord(c) <= 0xDFFF for c in text)
    text.encode("utf-8")  # a save must not raise


def test_embedded_picture_data_is_not_read_as_text() -> None:
    hexdata = "89504e470d0a1a0a" * 50
    body = (
        "{"
        + _BS
        + "*"
        + _BS
        + "shppict{"
        + _BS
        + "pict"
        + _BS
        + "pngblip "
        + hexdata
        + "}}after"
        + _BS
        + "par"
    )
    text = rtf_to_markdown(_doc(body))
    assert "after" in text
    assert "89504e47" not in text
