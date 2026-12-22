"""Keep periodically refreshed Studio status text stable during review."""

from typing import Protocol


class _StatusControl(Protocol):
    def GetValue(self) -> str: ...

    def HasFocus(self) -> bool: ...

    def ChangeValue(self, value: str) -> None: ...


def refresh_status_text(control: _StatusControl, text: str) -> None:
    """Refresh silently without rewriting the text a person is reviewing."""
    if not control.HasFocus() and text != control.GetValue():
        control.ChangeValue(text)
