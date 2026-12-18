"""Monitor-aware splitter lengths for document tabs and Notebook Entries."""

from __future__ import annotations

from typing import Any

from quill.ui.dpi import dip, scale_factor


def _available(splitter: Any) -> int:
    return max(0, splitter.GetClientSize().x - splitter.GetSashSize())


def _minimum(splitter: Any) -> int:
    normal = dip(splitter, 160)
    available = _available(splitter)
    # Leave room to drag the sash even when two normal minima won't fit.
    return max(1, min(normal, available // 3)) if available else normal


def configure_editor_splitter(splitter: Any, wx: Any) -> None:
    """Recompute only the minimum, leaving the user's sash where possible."""

    def update(event: Any) -> None:
        minimum = _minimum(splitter)
        if splitter.GetMinimumPaneSize() != minimum:
            splitter.SetMinimumPaneSize(minimum)
        event.Skip()

    splitter.SetMinimumPaneSize(_minimum(splitter))
    splitter.Bind(wx.EVT_SIZE, update)
    if hasattr(wx, "EVT_DPI_CHANGED"):
        splitter.Bind(wx.EVT_DPI_CHANGED, update)


def entries_sash(splitter: Any, saved_dip: float | None) -> int:
    width = _available(splitter)
    requested = round(saved_dip * scale_factor(splitter)) if saved_dip else dip(splitter, 220)
    if not width:
        return requested
    return max(1, min(requested, width - _minimum(splitter)))
