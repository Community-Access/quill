"""#4699 D101 and D102: output names are legal, and imports never replace.

D101: every builder that turns a title into a file name gives Windows a name
it will create as a file -- never a device (``CON``, ``nul.txt``), never one
that ends in a dot or space, never one longer than the shared cap.

D102: importing local audio into Cast keeps an unrelated file that already
holds the name, gives the new copy a distinct name, keeps the listener's own
name on the record, and a failed copy never deletes the file that was there.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path

import pytest

from quill.core.library.providers import _safe_filename as library_name
from quill.core.podcasts import local_import
from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.transcript_export import safe_filename as transcript_name
from quill.core.publish.auphonic import _safe_name as auphonic_name
from quill.core.safe_paths import is_device_name
from quill.core.speech.document_speech import _safe_filename as speech_name
from quill.core.wordpress.media_tools import safe_filename as wordpress_name

_BUILDERS: list[tuple[str, Callable[[str], str]]] = [
    ("library", library_name),
    ("transcript", lambda t: transcript_name(t, "")),
    ("auphonic", auphonic_name),
    ("document speech", lambda t: speech_name(t, "chapter")),
    ("wordpress", wordpress_name),
]

_HOSTILE = ["CON", "nul.txt", "com1.mp3", "LPT9", "aux .wav", "end. ", "x" * 400, ". . ."]


@pytest.mark.parametrize(("label", "build"), _BUILDERS, ids=[b[0] for b in _BUILDERS])
@pytest.mark.parametrize("title", _HOSTILE)
def test_every_builder_gives_a_legal_windows_name(
    label: str, build: Callable[[str], str], title: str
) -> None:
    name = build(title)
    if not name:
        return  # the caller's own "no name" path (Auphonic skips the output)
    assert not is_device_name(name), (label, title, name)
    assert not name.endswith((".", " ")), (label, title, name)
    assert len(name) <= 130, (label, title, len(name))
    assert not any(ch in name for ch in '<>:"/|?*' + chr(92)), (label, name)


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "store"
    monkeypatch.setattr(local_import, "local_podcasts_root", lambda: root)
    return root


def _audio(folder: Path, name: str, data: bytes) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_bytes(data)
    return path


def test_a_same_name_file_from_another_folder_never_replaces_the_first(
    tmp_path: Path, store: Path
) -> None:
    first = _audio(tmp_path / "a", "intro.mp3", b"first show audio")
    second = _audio(tmp_path / "b", "intro.mp3", b"a different recording")
    show_one = local_import.create_local_show("My Show", [first])
    show_two = local_import.create_local_show("My Show!", [second])  # same folder slug
    one = Path(show_one.episodes[0].downloaded_path)
    two = Path(show_two.episodes[0].downloaded_path)
    assert one != two
    assert one.read_bytes() == b"first show audio"
    assert two.read_bytes() == b"a different recording"
    assert two.name == "intro (2).mp3"
    assert show_two.episodes[0].source_filename == "intro.mp3"


def test_a_failed_copy_never_deletes_the_file_already_there(
    tmp_path: Path, store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    existing = _audio(store / "my-show", "intro.mp3", b"keep me")
    source = _audio(tmp_path / "src", "intro.mp3", b"new")

    def broken_copy(_src: object, dst: object) -> None:
        Path(str(dst)).write_bytes(b"partial")
        raise OSError("disk full")

    monkeypatch.setattr(shutil, "copy2", broken_copy)
    show = local_import.create_local_show("My Show", [source])
    assert show.episodes == []
    assert existing.read_bytes() == b"keep me"
    assert sorted(p.name for p in existing.parent.iterdir()) == ["intro.mp3"]


def test_a_renamed_copy_is_not_imported_again_on_the_next_scan(tmp_path: Path, store: Path) -> None:
    _audio(store / "watched", "intro.mp3", b"unrelated file already here")
    folder = tmp_path / "watch"
    _audio(folder, "intro.mp3", b"the watched recording")
    show = PodcastShow(
        id="s", title="Watched", feed_url="", is_local=True, watched_folder=str(folder)
    )
    assert local_import.scan_watched_folder(show) == 1
    assert local_import.scan_watched_folder(show) == 0
    assert (store / "watched" / "intro.mp3").read_bytes() == b"unrelated file already here"
