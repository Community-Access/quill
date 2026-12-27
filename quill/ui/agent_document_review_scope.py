"""Exact native document selection and revision for a parked AI diff review."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class DocumentReviewTarget:
    control: Any
    document: str
    selection: tuple[int, int]
    caret: int
    start: int
    end: int

    @classmethod
    def capture(cls, control: Any, original: str) -> DocumentReviewTarget | None:
        try:
            document = str(control.GetValue())
            selection = tuple(control.GetSelection())
            if len(selection) != 2:
                return None
            start, end = selection
            caret = int(control.GetInsertionPoint())
            if original == document:
                span = (0, int(control.GetLastPosition()))
            elif not original:
                span = (caret, caret)
            elif control.GetRange(start, end) == original:
                span = (start, end)
            else:
                return None
            return cls(control, document, (start, end), caret, *span)
        except (AttributeError, RuntimeError, TypeError, ValueError):
            return None

    def current(self, control: Any) -> bool:
        if control is not self.control:
            return False
        try:
            return (
                control.GetValue() == self.document
                and tuple(control.GetSelection()) == self.selection
                and control.GetInsertionPoint() == self.caret
            )
        except (AttributeError, RuntimeError):
            return False
