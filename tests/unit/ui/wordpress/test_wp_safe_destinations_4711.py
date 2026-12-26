"""#4711 B21, B22, B23: the backup is proved, the file name stays put, only web pages open."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.wordpress.media_tools import CopySizeDiffers, MediaDownloadError
from quill.core.wordpress.workbench_read_site import read_site_filename
from quill.ui.wordpress_site_commands import backup_media

# -- B21: Remove from Library deletes only after a proved copy -------------------


class _Response:
    def __init__(self, data: bytes, status: int = 200, kind: str = "image/png") -> None:
        self.data, self.status, self.headers = data, status, {"Content-Type": kind}

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_a: object) -> bool:
        return False

    def read(self) -> bytes:
        return self.data


def _api(response: _Response) -> Any:
    return SimpleNamespace(timeout=5, _opener=lambda _r, timeout=0: response)


def _media(**extra: Any) -> Any:
    facts = {
        "id": 7,
        "filename": "fair.png",
        "source_url": "https://radio.example/wp-content/uploads/fair.png",
        "filesize": 13,
        "mime_type": "image/png",
    }
    return SimpleNamespace(**{**facts, **extra})


def test_a_whole_copy_is_kept(tmp_path: Path) -> None:
    saved = backup_media(_api(_Response(b"picture bytes")), _media(), "Radio", root=tmp_path)
    assert saved.read_bytes() == b"picture bytes"


@pytest.mark.parametrize(
    ("response", "media", "words"),
    [
        (_Response(b"<html>Sign in</html>", kind="text/html; charset=utf-8"), {"filesize": 0},
         "sent a web page instead of the file"),
        (_Response(b""), {"filesize": 0}, "did not send the file"),
        (_Response(b"picture bytes", status=206), {}, "did not send the file"),
        (_Response(b"picture bytes"), {"source_url": "file:///C:/secret.txt"},
         "gave no web address"),
    ],
)  # fmt: skip
def test_an_unproved_copy_is_refused_and_nothing_is_written(
    tmp_path: Path, response: _Response, media: dict[str, Any], words: str
) -> None:
    with pytest.raises(MediaDownloadError) as caught:
        backup_media(_api(response), _media(**media), "Radio", root=tmp_path)
    assert words in str(caught.value) and str(caught.value).endswith("Nothing was removed.")
    assert not list(tmp_path.rglob("*.png"))


def test_remove_from_library_deletes_nothing_when_the_copy_is_not_proved(
    wp, wp_site, wp_dialogs, monkeypatch
) -> None:
    from quill.ui import wordpress_media_library as mlib
    from tests.unit.ui.wordpress.test_wp_media_library import API, library, media

    library(wp_site, [media(5, "fair.jpg")])
    wp_site.on("DELETE", f"{API}/media/5", {"deleted": True})

    def refuse(*_a: Any, **_k: Any) -> Path:
        raise MediaDownloadError("Radio sent a web page instead of the file. Nothing was removed.")

    monkeypatch.setattr(mlib, "backup_media", refuse)
    wp.cmd_media_library()
    before = list(wp_dialogs.window["rows"])
    wp_dialogs.answer("confirm", True)
    remove = next(a.label for a in wp_dialogs.window["actions"] if "Remove" in a.label)
    wp_dialogs.press(remove, 0)
    assert wp_site.sent("DELETE", f"{API}/media/5") == []
    assert wp_dialogs.window["rows"] == before
    assert "Nothing was removed." in wp.host.announced[-1]


# -- B21 softened (owner decision 2026-12-25): a different size asks, never refuses --


def test_a_copy_of_a_different_size_is_held_for_the_question_and_not_written(
    tmp_path: Path,
) -> None:
    with pytest.raises(CopySizeDiffers) as caught:
        backup_media(_api(_Response(b"picture")), _media(), "Radio", root=tmp_path)
    assert caught.value.data == b"picture"
    assert (caught.value.got, caught.value.expected) == (7, 13)
    assert not list(tmp_path.rglob("*.png"))


def _size_differs(wp, wp_site, monkeypatch, tmp_path: Path) -> list[bytes]:
    from quill.ui import wordpress_media_library as mlib
    from tests.unit.ui.wordpress.test_wp_media_library import API, library, media

    library(wp_site, [media(5, "fair.jpg")])
    wp_site.on("DELETE", f"{API}/media/5", {"deleted": True})
    written: list[bytes] = []

    def differs(*_a: Any, **_k: Any) -> Path:
        raise CopySizeDiffers("The copy from Radio is 7 bytes.", b"picture", 7, 13)

    def save(data: bytes, *_a: Any, **_k: Any) -> Path:
        written.append(data)
        return tmp_path / "fair.jpg"

    monkeypatch.setattr(mlib, "backup_media", differs)
    monkeypatch.setattr(mlib, "save_backup", save)
    wp.cmd_media_library()
    return written


QUESTION = (
    "The copy on this computer is a different size from the site's. "
    "Remove it from the library anyway?"
)


def test_a_different_size_asks_and_no_removes_nothing(
    wp, wp_site, wp_dialogs, monkeypatch, tmp_path: Path
) -> None:
    from tests.unit.ui.wordpress.test_wp_media_library import API

    written = _size_differs(wp, wp_site, monkeypatch, tmp_path)
    before = list(wp_dialogs.window["rows"])
    wp_dialogs.answer("confirm", True)  # the first question only; the second is left to No
    wp_dialogs.press("&Remove from Library...", 0)
    asked = wp_dialogs.asked("confirm")[-1]
    assert asked["message"] == QUESTION
    assert (asked["yes_label"], asked["no_label"]) == ("Yes", "No")
    assert wp_site.sent("DELETE", f"{API}/media/5") == [] and written == []
    assert wp_dialogs.window["rows"] == before
    assert wp.host.announced[-1] == "Nothing was removed."


def test_a_different_size_answered_yes_keeps_that_copy_and_removes(
    wp, wp_site, wp_dialogs, monkeypatch, tmp_path: Path
) -> None:
    from tests.unit.ui.wordpress.test_wp_media_library import API

    written = _size_differs(wp, wp_site, monkeypatch, tmp_path)
    wp_dialogs.answer("confirm", True, True)
    wp_dialogs.press("&Remove from Library...", 0)
    assert written == [b"picture"]  # the copy already downloaded, not a second download
    assert "force=true" in wp_site.sent("DELETE", f"{API}/media/5")[0].full_url
    assert wp_dialogs.window["rows"] == []
    assert f"A copy is in {tmp_path}" in wp.host.said


def test_confirm_lets_escape_answer_no(monkeypatch) -> None:
    import wx

    from quill.ui import wordpress_dialogs as dlg

    seen: dict[str, Any] = {}

    class _Box:
        def __init__(self, *_a: Any, style: int = 0, **_k: Any) -> None:
            seen["style"] = style

        def SetYesNoLabels(self, *labels: str) -> None:  # noqa: N802 - wx's name
            seen["labels"] = labels

        def Destroy(self) -> None:  # noqa: N802 - wx's name
            return None

    monkeypatch.setattr(dlg.wx, "MessageDialog", _Box)
    monkeypatch.setattr(dlg, "apply_modal_ids", lambda _d, **ids: seen.setdefault("ids", ids))
    assert not dlg.confirm(
        None, lambda _d, _t: wx.ID_NO, title="T", message="M", yes_label="Yes", no_label="No"
    )
    assert seen["ids"] == {"affirmative_id": wx.ID_YES, "escape_id": wx.ID_NO}
    assert seen["style"] & wx.NO_DEFAULT


# -- B22: Read Site as Document names its file from other people's words -----------


def test_an_ordinary_site_and_menu_read_as_before() -> None:
    assert read_site_filename("Community Radio") == "Community Radio as a document.md"
    assert read_site_filename("Community Radio", "Main") == "Community Radio Main as a document.md"


@pytest.mark.parametrize(
    "scope",
    ["..\\..\\Startup\\run", "../../etc/passwd", "C:\\Windows\\x", "news:stream", "a\x00b", "CON"],
)
def test_a_category_or_menu_name_can_never_leave_the_folder(tmp_path: Path, scope: str) -> None:
    name = read_site_filename("Radio", scope)
    assert name.endswith(" as a document.md")
    assert not any(c in name for c in '\\/:*?"<>|\x00')
    assert (tmp_path / name).resolve().parent == tmp_path.resolve()


def test_a_very_long_name_is_cut_and_an_empty_one_has_a_name() -> None:
    assert len(read_site_filename("R" * 300, "c" * 300)) <= 120
    assert read_site_filename("...", "") == "site as a document.md"


# -- B23: Open in Browser hands the system only a web page -------------------------


@pytest.mark.parametrize(
    ("address", "opened", "said"),
    [
        ("https://radio.example/?p=5", ["https://radio.example/?p=5"], []),
        ("file:///C:/Windows/System32/calc.exe", [], ["not a web page"]),
        ("\\\\server\\share\\run.hta", [], ["not a web page"]),
        ("ms-settings:privacy", [], ["not a web page"]),
        ("javascript:alert(1)", [], ["not a web page"]),
        ("", [], ["Could not open this in your browser."]),
    ],
)
def test_open_in_browser_refuses_what_is_not_a_web_page(
    monkeypatch, address: str, opened: list[str], said: list[str]
) -> None:
    import webbrowser

    from quill.ui.workbench_frame_actions import WorkbenchActionsMixin

    went: list[str] = []
    monkeypatch.setattr(webbrowser, "open", lambda url, new=0: went.append(url) or True)
    heard: list[str] = []
    frame = WorkbenchActionsMixin.__new__(WorkbenchActionsMixin)
    frame.current = object()
    frame.provider = SimpleNamespace(url=lambda _ref, _row: address)
    frame.selected_row = lambda: None  # type: ignore[method-assign]
    frame._say = heard.append  # type: ignore[method-assign]
    frame.open_in_browser()
    assert went == opened
    assert len(heard) == len(said) and all(s in h for s, h in zip(said, heard, strict=True))
