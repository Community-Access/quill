"""Read-only transaction provenance; never a file restore or permission token."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from dataclasses import dataclass, field

_HASH = re.compile(r"[0-9a-f]{64}\Z")


def digest(data: bytes | None) -> str | None:
    return hashlib.sha256(data).hexdigest() if data is not None else None


@dataclass(frozen=True, slots=True)
class FileReceipt:
    """Actual existing accepted transaction's observed backup and staged bytes."""

    path: str
    before: str | None
    after: str | None


def _valid(receipt: FileReceipt) -> bool:
    return (
        isinstance(receipt.path, str)
        and bool(receipt.path)
        and all(
            mark is None or (isinstance(mark, str) and _HASH.fullmatch(mark) is not None)
            for mark in (receipt.before, receipt.after)
        )
    )


@dataclass(slots=True)
class ReceiptChain:
    """In-memory chain from successful applies of one exact live direct turn."""

    _files: dict[str, FileReceipt] = field(default_factory=dict)
    valid: bool = True

    def add(self, receipts: tuple[FileReceipt, ...] | None) -> None:
        if not self.valid:
            return
        if receipts is None or len({item.path for item in receipts}) != len(receipts):
            self.valid = False
            return
        for receipt in receipts:
            previous = self._files.get(receipt.path)
            if not _valid(receipt) or (previous is not None and previous.after != receipt.before):
                self.valid = False
                return
            self._files[receipt.path] = FileReceipt(
                receipt.path,
                previous.before if previous is not None else receipt.before,
                receipt.after,
            )

    def receipts(self) -> tuple[FileReceipt, ...] | None:
        return tuple(self._files[path] for path in sorted(self._files)) if self.valid else None


def matches_snapshot(
    receipts: tuple[FileReceipt, ...] | None,
    before: Mapping[str, str],
    after: Mapping[str, str],
) -> bool:
    """Every changed file must be evidenced; same-path or unrelated drift refuses."""
    if receipts is None or len({item.path for item in receipts}) != len(receipts):
        return False
    changed = {path for path in before.keys() | after.keys() if before.get(path) != after.get(path)}
    return changed == {item.path for item in receipts if item.before != item.after} and all(
        _valid(item) and before.get(item.path) == item.before and after.get(item.path) == item.after
        for item in receipts
    )
