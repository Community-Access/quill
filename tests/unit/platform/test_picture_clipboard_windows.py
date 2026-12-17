"""Copy Picture with Description on the real Windows clipboard (#2280).

These drive the machine's own clipboard, so each is marked ``machine_global``
(one shared worker under ``-n --dist loadgroup``; see ``tests/conftest.py``).
The bytes read back must be exactly the bytes built, plus Windows' terminator.
"""

from __future__ import annotations

import io
import os
from pathlib import Path

import pytest
from PIL import Image

from quill.io import picture_clipboard as pc

pytestmark = pytest.mark.skipif(os.name != "nt", reason="the Windows clipboard")


def _png() -> bytes:
    out = io.BytesIO()
    Image.new("RGBA", (16, 12), (10, 200, 30, 255)).save(out, "PNG")
    return out.getvalue()


@pytest.mark.machine_global
def test_every_format_of_everything_goes_on_together(tmp_path: Path) -> None:
    from quill.platform.windows.picture_clipboard import read_formats, write_payload

    picture = tmp_path / "green.png"
    picture.write_bytes(_png())
    payload = pc.build_payload(
        pc.EVERYTHING, _png(), 'A green "tile" & café', file=picture, paragraphs=["Read."]
    )
    assert write_payload(payload)
    found = read_formats()
    assert (found["HTML Format"].rstrip(b"\0")) == payload.html
    assert found["PNG"][: len(payload.png or b"")] == payload.png
    assert found["CF_DIB"][: len(payload.dib or b"")] == payload.dib
    text = found["CF_UNICODETEXT"].decode("utf-16-le").split("\0", 1)[0]
    assert text == 'A green "tile" & café\n\nRead.'
    names = found["CF_HDROP"][20:].decode("utf-16-le").split("\0")
    assert names[0] == str(picture)
    assert found["Preferred DropEffect"][:4] == (1).to_bytes(4, "little")


@pytest.mark.machine_global
@pytest.mark.parametrize(
    ("key", "expected"),
    [
        (pc.HTML, {"HTML Format", "CF_UNICODETEXT"}),
        (pc.PNG, {"PNG"}),
        (pc.BITMAP, {"CF_DIB"}),
        (pc.TEXT, {"CF_UNICODETEXT"}),
    ],
)
def test_one_choice_replaces_whatever_was_there(key: str, expected: set[str]) -> None:
    from quill.platform.windows.picture_clipboard import read_formats, write_payload

    assert write_payload(pc.ClipboardPayload(text="left over", png=b"\x89PNG old"))
    assert write_payload(pc.build_payload(key, _png(), "A green tile"))
    found = set(read_formats())
    assert expected <= found
    left = {"PNG", "CF_UNICODETEXT", "HTML Format", "CF_HDROP"} - expected
    assert not (left & found), f"{key} left {left & found} on the clipboard"


@pytest.mark.machine_global
def test_a_file_copy_is_a_file_list_explorer_can_paste(tmp_path: Path) -> None:
    from quill.platform.windows.picture_clipboard import read_formats, write_payload

    picture = pc.stage_picture(_png(), "Page 2", tmp_path)
    assert write_payload(pc.build_payload(pc.FILE, _png(), "", file=picture))
    found = read_formats()
    assert found["CF_HDROP"][20:].decode("utf-16-le").split("\0")[0] == str(picture)
    assert "CF_UNICODETEXT" not in found
