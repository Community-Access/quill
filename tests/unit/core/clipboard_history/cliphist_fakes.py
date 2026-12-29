"""Fakes for the clipboard history tests: a protector and a process-local clipboard."""

from __future__ import annotations

import base64


class FakeProtector:
    """Reversible, but never the plain text: base64 of the reversed UTF-8 bytes."""

    def __init__(self) -> None:
        self.protected = 0

    def protect(self, text: str) -> str:
        self.protected += 1
        return "fake:" + base64.b64encode(text.encode("utf-8")[::-1]).decode("ascii")

    def unprotect(self, token: str) -> str:
        if not token.startswith("fake:"):
            raise ValueError("not ours")
        return base64.b64decode(token[5:])[::-1].decode("utf-8")


class OtherAccountProtector(FakeProtector):
    """A protector that cannot read anything: another Windows account's file."""

    def unprotect(self, token: str) -> str:
        raise OSError(13, "CryptUnprotectData failed")


class FakeClipboard:
    """A clipboard that lives in the test, with Windows' sequence numbers."""

    def __init__(self, text: str = "") -> None:
        self.text = text
        self.sequence = 100
        self.busy = False
        self.writes: list[str] = []
        self.image = b""

    def read_text(self) -> str | None:
        return None if self.busy else self.text

    def write_text(self, text: str) -> int:
        if self.busy:
            return 0
        self.text = text
        self.sequence += 1
        self.writes.append(text)
        return self.sequence

    def write_image(self, dib: bytes) -> int:
        """A picture put back, as Windows' port does with ``CF_DIB``."""
        if self.busy:
            return 0
        self.text = ""
        self.image = dib
        self.sequence += 1
        return self.sequence

    def clear(self) -> bool:
        if self.busy:
            return False
        self.text = ""
        self.sequence += 1
        return True

    def copy(self, text: str) -> int:
        """Another program copies *text*."""
        self.text = text
        self.sequence += 1
        return self.sequence
