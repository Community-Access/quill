"""DECtalk's output path: a name it cannot take is its own error (#2710 item 5)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from quill.core.speech import dectalk_say

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="the mbcs codec is Windows-only")


def test_a_name_outside_the_code_page_is_a_dectalk_error(tmp_path: Path) -> None:
    path = tmp_path / "\U0001f600 Жук 漢字.wav"
    try:
        str(path).encode("mbcs")
    except UnicodeEncodeError:
        pass
    else:  # a UTF-8 system code page takes anything
        pytest.skip("this computer's code page encodes every character")
    with pytest.raises(dectalk_say.DectalkSayError):
        dectalk_say._native_path(path)


def test_a_plain_name_is_encoded_as_is(tmp_path: Path) -> None:
    path = tmp_path / "speech.wav"
    assert dectalk_say._native_path(path) == str(path).encode("mbcs")
