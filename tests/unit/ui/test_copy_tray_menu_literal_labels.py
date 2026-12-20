"""Copy Tray menu rows show the user's label and clipboard sample literally (#4690 row 22)."""

from __future__ import annotations

from types import SimpleNamespace

from quill.core.copy_tray import CopyTray
from quill.ui.main_frame_copy_tray import CopyTrayMixin


class _Item:
    def __init__(self) -> None:
        self.label = ""

    def SetItemLabel(self, label: str) -> None:  # noqa: N802
        self.label = label


def test_ampersands_in_label_and_sample_are_doubled(tmp_path) -> None:
    tray = CopyTray(tmp_path)
    tray.copy_to(1, "Q&A notes & more")
    tray.set_label(1, "R&D")
    items = {i: _Item() for i in range(100, 112)}
    item = items[100]
    frame = SimpleNamespace(
        frame=SimpleNamespace(GetMenuBar=lambda: SimpleNamespace(FindItemById=lambda i: items[i])),
        _tray=lambda: tray,
        _id_paste_tray_slots=list(range(100, 112)),
    )
    CopyTrayMixin._update_paste_tray_labels(frame)
    assert "(R&&D)" in item.label
    assert "Q&&A notes && more" in item.label
    assert item.label.startswith("&1")
