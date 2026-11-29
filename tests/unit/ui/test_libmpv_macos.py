"""find_libmpv on macOS: the library's own file names, and Homebrew's folders.

Until 2026-11 the search only knew ``libmpv-2.dll`` and its Windows siblings,
so a Mac running the shared Radio found no libmpv however it was installed and
Preferences offered no mpv engine. The Windows names must stay exactly as they
were (the second test), and the first two cover the Mac spelling.
"""

from __future__ import annotations

import sys

import pytest

from quill.ui.audio import mpv_engine


@pytest.fixture
def isolated(monkeypatch, tmp_path):
    monkeypatch.delattr(sys, "frozen", raising=False)
    monkeypatch.delenv("QUILL_LIBMPV", raising=False)
    monkeypatch.delenv("QUILL_APP_ROOT", raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "bin" / "python"))
    monkeypatch.setattr(mpv_engine, "mpv_pack_dir", lambda: tmp_path / "pack")
    from quill.core import source_tools

    monkeypatch.setattr(source_tools, "staged_tool_dir", lambda name: None)
    return tmp_path


def test_a_mac_override_folder_finds_the_dylib(isolated, monkeypatch) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")
    folder = isolated / "mine"
    folder.mkdir()
    dylib = folder / "libmpv.2.dylib"
    dylib.write_bytes(b"x")
    (folder / "libmpv-2.dll").write_bytes(b"x")  # never the Windows name on a Mac
    monkeypatch.setenv("QUILL_LIBMPV", str(folder))
    assert mpv_engine.find_libmpv() == dylib


def test_a_mac_falls_back_to_homebrew(isolated, monkeypatch) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")
    brew = isolated / "opt" / "homebrew" / "lib"
    brew.mkdir(parents=True)
    dylib = brew / "libmpv.dylib"
    dylib.write_bytes(b"x")
    monkeypatch.setattr(mpv_engine, "_HOMEBREW_LIB_DIRS", (brew,))
    assert mpv_engine.find_libmpv() == dylib


def test_windows_names_are_unchanged(isolated, monkeypatch) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    assert mpv_engine._library_names() == ("libmpv-2.dll", "mpv-2.dll", "libmpv.dll")
    brew = isolated / "brew"
    brew.mkdir()
    (brew / "libmpv.dylib").write_bytes(b"x")
    monkeypatch.setattr(mpv_engine, "_HOMEBREW_LIB_DIRS", (brew,))
    assert mpv_engine.find_libmpv() is None  # Homebrew is a Mac fallback only
