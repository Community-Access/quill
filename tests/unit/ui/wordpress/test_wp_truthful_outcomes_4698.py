"""WordPress outcomes said truly (#4698 rows 30, 32, 33, 35)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

pytest.importorskip("wx")


# -- row 30: a report's Copy All says what happened ---------------------------


@pytest.mark.parametrize(("ok", "said"), [(True, "Report copied."), (False, None)])
def test_report_copy_all_is_said_once_and_truly(monkeypatch, ok: bool, said: str | None) -> None:
    from quill.platform import sr_announce
    from quill.ui import outcome_announce
    from quill.ui.wordpress_dialogs import ReportDialog

    heard: list[str] = []
    monkeypatch.setattr(sr_announce, "announce", heard.append)
    monkeypatch.setattr(outcome_announce, "write_clipboard_text", lambda _wx, _t: ok)
    dialog = ReportDialog.__new__(ReportDialog)
    dialog.text = SimpleNamespace(GetValue=lambda: "the report")
    dialog._on_copy(None)
    assert heard == [said or outcome_announce.CLIPBOARD_FAILED]


# -- row 32: a removed file's backup has a safe name and never overwrites -----


class _Response:
    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_a: object) -> bool:
        return False

    def read(self) -> bytes:
        return b"picture bytes"


def test_backup_media_sanitises_the_name_and_keeps_an_earlier_copy(tmp_path: Path) -> None:
    from quill.ui.wordpress_site_commands import backup_media

    api = SimpleNamespace(timeout=5, _opener=lambda _r, timeout=0: _Response())
    media = SimpleNamespace(id=7, filename="../../evil:name.png", source_url="https://x/e.png")
    first = backup_media(api, media, "Radio/Site", root=tmp_path)
    second = backup_media(api, media, "Radio/Site", root=tmp_path)
    folder = tmp_path / "Removed from WordPress"
    assert first.parent.parent == folder and second.parent == first.parent
    assert first != second and first.read_bytes() == second.read_bytes() == b"picture bytes"
    assert not any(c in first.name for c in ("/", ":", "\\"))  # stays inside its folder


# -- row 33: several uploads, each with its own outcome ------------------------


def test_a_failed_upload_keeps_the_earlier_addresses(tmp_path: Path) -> None:
    from quill.core.wordpress.api import WordPressApiError
    from quill.ui.wordpress_listen_pages import WordPressListenPages

    one, two = tmp_path / "one.mp3", tmp_path / "two.mp3"
    one.write_bytes(b"1")
    two.write_bytes(b"2")
    host = SimpleNamespace(said=[], clipboard=[])
    host.announce = host.said.append
    host.set_clipboard_text = host.clipboard.append

    class Pages(WordPressListenPages):
        def __init__(self) -> None:
            self.host = host

        def _family_site(self, _title: str) -> Any:
            return SimpleNamespace(name="Radio")

        def upload_with_reuse(self, _profile, path, *, title, then, failed=None) -> None:
            if path.name == "two.mp3":
                failed(WordPressApiError("The file is too large for the site."))
            else:
                then(SimpleNamespace(source_url=f"https://radio.example/{path.name}"))

    Pages().upload_files([one, two])
    assert host.clipboard == ["https://radio.example/one.mp3"]
    assert host.said[-1].startswith("1 of 2 files is in Radio's Media Library; its address is")
    assert "two.mp3 was not uploaded" in host.said[-1]


# -- row 35: a player that could not start is not left open --------------------


def test_play_that_cannot_start_opens_no_player(monkeypatch) -> None:
    from quill.core.wordpress.media_play import Playable
    from quill.ui import wordpress_player_window as mod

    events: list[str] = []

    class Window:
        def __init__(self, *_a: Any, **_k: Any) -> None:
            pass

        def start(self) -> bool:
            return False

        def GetTitle(self) -> str:  # noqa: N802
            return "Player"

        def release(self) -> None:
            events.append("released")

        def Destroy(self) -> None:  # noqa: N802
            events.append("destroyed")

    monkeypatch.setattr(mod, "MediaPlayerWindow", Window)
    said: list[str] = []
    shown: list[object] = []
    mod.play(None, lambda w, _l: shown.append(w), Playable("Gala", "https://x/a.mp3", "audio"),
             announce=said.append)  # fmt: skip
    assert shown == []
    assert said == [
        "Gala could not start playing here, so no player was opened. "
        "A web browser can play it from the site."
    ]
    assert events == ["released", "destroyed"]
