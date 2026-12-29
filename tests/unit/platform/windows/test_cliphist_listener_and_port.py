"""The Windows clipboard listener, reader, port and watcher -- with a fake clipboard.

Only ``test_the_real_listener_hears_a_real_copy`` touches the machine's
clipboard, and it alone is marked ``machine_global``.
"""

from __future__ import annotations

import sys
import threading
from pathlib import Path
from typing import Any

import pytest

from quill.core.clipboard_history.images import MAX_IMAGE_BYTES
from quill.core.clipboard_history.privacy import CaptureContext, ClipboardCapture, SkipReason
from quill.core.clipboard_history.service import ClipboardHistoryService
from quill.platform.windows import clipboard_history_windows as chw
from quill.platform.windows.clipboard_listener import (
    CF_DIB,
    CF_HDROP,
    CF_UNICODETEXT,
    read_capture,
    read_context,
)
from tests.unit.core.clipboard_history.cliphist_fakes import FakeClipboard, FakeProtector


class FakeWin32Clipboard:
    """The few pywin32 calls the reader and the port make."""

    def __init__(self, formats: dict[int, Any] | None = None, *, busy: int = 0) -> None:
        self.formats: dict[int, Any] = dict(formats or {})
        self.busy = busy
        self.opened = 0
        self.closed = 0
        self.registered: dict[str, int] = {}

    def OpenClipboard(self) -> None:  # noqa: N802 - pywin32's name
        if self.busy:
            self.busy -= 1
            raise OSError(5, "in use")
        self.opened += 1

    def CloseClipboard(self) -> None:  # noqa: N802
        self.closed += 1

    def IsClipboardFormatAvailable(self, fmt: int) -> bool:  # noqa: N802
        return fmt in self.formats

    def GetClipboardData(self, fmt: int) -> Any:  # noqa: N802
        return self.formats[fmt]

    def EmptyClipboard(self) -> None:  # noqa: N802
        self.formats.clear()

    def SetClipboardData(self, fmt: int, value: Any) -> None:  # noqa: N802
        self.formats[fmt] = value

    def RegisterClipboardFormat(self, name: str) -> int:  # noqa: N802
        return self.registered.setdefault(name, 0xC000 + len(self.registered))


def _read(api: FakeWin32Clipboard, *, private: bool = False, max_chars: int = 1000):
    return read_capture(
        max_chars,
        api=api,
        is_private=lambda: private,
        sequence=lambda: 77,
        owner_process=lambda: "notepad.exe",
        measure=lambda _api: len(api.formats.get(CF_UNICODETEXT, "")),
    )


# -- reading a change --


def test_text_is_read_with_its_sequence_and_owner() -> None:
    api = FakeWin32Clipboard({CF_UNICODETEXT: "hello"})
    capture, owner, private = _read(api)  # type: ignore[misc]
    assert (capture.text, capture.sequence, owner, private) == ("hello", 77, "notepad.exe", False)
    assert api.opened == api.closed == 1


def test_a_private_copy_is_never_read() -> None:
    api = FakeWin32Clipboard({CF_UNICODETEXT: "hunter2"})
    capture, _owner, private = _read(api, private=True)  # type: ignore[misc]
    assert private and capture.text == "" and api.opened == 0


def test_an_oversized_copy_is_measured_not_loaded() -> None:
    api = FakeWin32Clipboard({CF_UNICODETEXT: "x" * 50})
    calls: list[int] = []
    original = api.GetClipboardData
    api.GetClipboardData = lambda fmt: calls.append(fmt) or original(fmt)  # type: ignore[method-assign]
    capture, _owner, _private = _read(api, max_chars=10)  # type: ignore[misc]
    assert capture.text == "" and capture.text_chars == 50 and calls == []


def test_files_are_read_as_a_list() -> None:
    api = FakeWin32Clipboard({CF_HDROP: ("C:\\a.txt", "C:\\b.txt")})
    capture, _owner, _private = _read(api)  # type: ignore[misc]
    assert capture.files == ("C:\\a.txt", "C:\\b.txt")


def test_a_busy_clipboard_is_retried_then_given_up() -> None:
    assert _read(FakeWin32Clipboard({CF_UNICODETEXT: "x"}, busy=2)) is not None
    assert _read(FakeWin32Clipboard({CF_UNICODETEXT: "x"}, busy=99)) is None


def test_the_context_names_the_window_in_front_and_a_password_field() -> None:
    class Front:
        process_name = "chrome.exe"
        title = "Sign in"
        window_class = "Chrome_WidgetWin_1"

    context = read_context("keepass.exe", False, foreground=Front, password_field=lambda: True)
    assert context == CaptureContext(
        owner_process="keepass.exe",
        foreground_process="chrome.exe",
        foreground_title="Sign in",
        foreground_class="Chrome_WidgetWin_1",
        password_field=True,
        marked_private=False,
    )


# -- the port --


def test_the_port_reads_writes_and_clears() -> None:
    api = FakeWin32Clipboard({CF_UNICODETEXT: "before"})
    port = chw.WindowsHistoryClipboard(api, sequence=lambda: 900)
    assert port.read_text() == "before"
    assert port.write_text("after") == 900
    assert api.formats == {CF_UNICODETEXT: "after"}
    assert port.clear() is True and api.formats == {}
    assert port.read_text() == ""
    busy = chw.WindowsHistoryClipboard(FakeWin32Clipboard(busy=99))
    assert busy.read_text() is None and busy.write_text("x") == 0 and busy.clear() is False


def test_clipman_entries_on_the_clipboard() -> None:
    api = FakeWin32Clipboard()
    assert chw.read_clipman_entries(api) is None
    fmt = api.RegisterClipboardFormat("Clipman.Entries.Json")
    api.formats[fmt] = b'[{"Id": "1", "Text": "from Clipman", "Name": "N"}]'
    entries = chw.read_clipman_entries(api)
    assert entries is not None and entries[0].text == "from Clipman"
    api.formats[fmt] = b"not json"
    assert chw.read_clipman_entries(api) is None


def test_the_clash_probe(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import hotkey_owner

    seen: list[tuple[int, int]] = []

    def owner(modifiers: int, key: int) -> hotkey_owner.ChordOwner:
        seen.append((modifiers, key))
        return {
            ord("1"): hotkey_owner.ChordOwner.ANOTHER_APPLICATION,
            ord("2"): hotkey_owner.ChordOwner.FREE,
        }.get(key, hotkey_owner.ChordOwner.UNKNOWN)

    monkeypatch.setattr(hotkey_owner, "chord_owner", owner)
    assert chw.key_taken_elsewhere("Alt+Shift+1") is True
    assert chw.key_taken_elsewhere("Alt+Shift+2") is False
    assert chw.key_taken_elsewhere("Alt+Shift+3") is None
    assert chw.key_taken_elsewhere("Q") is None
    assert seen[0] == (0x0005, ord("1"))


# -- pictures (IW-CLIP-9) --


def _read_picture(api: FakeWin32Clipboard, *, size: int | None = None):
    return read_capture(
        1000,
        api=api,
        is_private=lambda: False,
        sequence=lambda: 78,
        owner_process=lambda: "msedge.exe",
        measure=lambda _api: len(api.formats.get(CF_UNICODETEXT, "")),
        measure_image=lambda _api: len(api.formats.get(CF_DIB, b"")) if size is None else size,
    )


def test_a_picture_is_read_when_there_is_no_text() -> None:
    picture = b"(\x00\x00\x00" + b"\x00" * 60
    capture, owner, _private = _read_picture(FakeWin32Clipboard({CF_DIB: picture}))  # type: ignore[misc]
    assert capture.image == picture and capture.image_bytes == len(picture)
    assert owner == "msedge.exe" and capture.text == ""


def test_text_wins_when_a_program_offers_text_and_a_picture() -> None:
    api = FakeWin32Clipboard({CF_UNICODETEXT: "cells", CF_DIB: b"picture of the cells"})
    capture, _owner, _private = _read_picture(api)  # type: ignore[misc]
    assert capture.text == "cells" and capture.image == b""


def test_an_oversized_picture_is_measured_not_loaded() -> None:
    api = FakeWin32Clipboard({CF_DIB: b"small stand-in"})
    loaded: list[int] = []
    original = api.GetClipboardData
    api.GetClipboardData = lambda fmt: loaded.append(fmt) or original(fmt)  # type: ignore[method-assign]
    capture, _owner, _private = _read_picture(api, size=MAX_IMAGE_BYTES + 1)  # type: ignore[misc]
    assert capture.image == b"" and capture.image_bytes == MAX_IMAGE_BYTES + 1 and loaded == []


def test_the_port_puts_a_picture_back() -> None:
    api = FakeWin32Clipboard({CF_UNICODETEXT: "before"})
    port = chw.WindowsHistoryClipboard(api, sequence=lambda: 901)
    assert port.write_image(b"dib bytes") == 901
    assert api.formats == {CF_DIB: b"dib bytes"}
    assert chw.WindowsHistoryClipboard(FakeWin32Clipboard(busy=99)).write_image(b"x") == 0


# -- the watcher --


class FakeListener:
    def __init__(self, on_change: Any) -> None:
        self.on_change = on_change
        self.running = False

    def start(self) -> bool:
        self.running = True
        return True

    def stop(self) -> None:
        self.running = False


def _watcher(tmp_path: Path, captures: list[Any], *, on: bool = True):
    service = ClipboardHistoryService(
        tmp_path, protector=FakeProtector(), clipboard=FakeClipboard()
    )
    if on:
        service.set_enabled(True)
    outcomes: list[Any] = []
    reads: list[int] = []

    def reader(max_chars: int) -> Any:
        reads.append(max_chars)
        return captures.pop(0)

    watcher = chw.ClipboardWatcher(
        service,
        on_outcome=outcomes.append,
        listener_factory=FakeListener,
        capture_reader=reader,
        context_reader=lambda owner, private: CaptureContext(
            owner_process=owner, marked_private=private
        ),
    )
    return service, watcher, outcomes, reads


def test_the_watcher_keeps_an_allowed_copy(tmp_path: Path) -> None:
    captures = [(ClipboardCapture(text="kept", sequence=1), "notepad.exe", False)]
    service, watcher, outcomes, _reads = _watcher(tmp_path, captures)
    assert watcher.start() and watcher.running
    watcher.handle_change()
    assert outcomes[0].recorded and [e.text for e in service.store.entries()] == ["kept"]
    watcher.stop()
    assert not watcher.running


def test_the_watcher_never_reads_while_history_and_append_are_off(tmp_path: Path) -> None:
    _service, watcher, outcomes, reads = _watcher(tmp_path, [], on=False)
    watcher.handle_change()
    assert reads == [] and outcomes == []


def test_the_watcher_skips_a_private_copy(tmp_path: Path) -> None:
    captures = [(ClipboardCapture(sequence=2), "app.exe", True)]
    service, watcher, outcomes, _reads = _watcher(tmp_path, captures)
    watcher.handle_change()
    assert outcomes[0].reason is SkipReason.PRIVATE_MARKER and len(service.store) == 0


def test_the_watcher_ignores_its_own_writes_before_reading_context(tmp_path: Path) -> None:
    captures = [(ClipboardCapture(text="mine", sequence=55), "inkwell.exe", False)]
    service, watcher, outcomes, _reads = _watcher(tmp_path, captures)
    service.note_own_write(55)
    watcher.handle_change()
    assert outcomes == [] and len(service.store) == 0


# -- the real thing --


@pytest.mark.skipif(sys.platform != "win32", reason="Windows clipboard only")
@pytest.mark.machine_global
def test_the_real_listener_hears_a_real_copy() -> None:
    """Serialized onto one worker: writes the machine's clipboard, then puts it back."""
    win32clipboard = pytest.importorskip("win32clipboard")
    from quill.platform.windows.clipboard_listener import ClipboardListener

    port = chw.WindowsHistoryClipboard()
    before = port.read_text()
    heard = threading.Event()
    listener = ClipboardListener(heard.set, coalesce_ms=20)
    if not listener.start():
        pytest.skip("this session has no clipboard listener (no desktop)")
    try:
        assert port.write_text("Inkwell listener test") > 0
        assert heard.wait(5.0), "no WM_CLIPBOARDUPDATE arrived"
        read = read_capture(1000)
        assert read is not None and read[0].text == "Inkwell listener test"
    finally:
        listener.stop()
        if before:
            port.write_text(before)
        else:
            port.clear()
    assert not listener.running
    del win32clipboard
