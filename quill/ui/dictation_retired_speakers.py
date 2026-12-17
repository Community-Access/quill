"""Speech Models' remove-only row for the retired earlier speaker pair.

Find speakers ran sherpa-onnx's pyannote segmentation with TitaNet small after
the words for two days of test builds (2026-12-15 to 16), until Nemotron-3
replaced it; it was retired on 2026-12-17 (speaker-finding T11) and never
reached a release. A computer that downloaded it still sees one row, *Earlier
speaker finding models*, that can only be removed: Download and Use stay
disabled, the dialog never starts on it, and Remove asks its own question.

Speech after Remove (accessibility review, 2026-12-17): the progress field is
updated without speaking, focus goes back to the list before Remove is
disabled (so it is never left on a disabled button), the list re-reads the
row ending "Removed." as focus speech, and one announcement follows, after the
focus move so it is not cut off.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.windows_dictation import model_store
from quill.core.windows_dictation.model_catalog_speakers import is_retired
from quill.core.windows_dictation.model_types import DownloadableModel, megabytes
from quill.ui import dictation_model_text as model_text

__all__ = ["is_retired", "remove_retired"]


def remove_retired(dialog: Any, model: DownloadableModel) -> None:
    """Ask, remove the earlier pair, and say so once."""
    freed = megabytes(model_text.present_bytes(model))
    if not dialog._ask(
        "Remove the earlier speaker finding models? Find speakers no longer uses them. "
        f"QUILL and QUILL Lite share these files, so this frees {freed} for both."
    ):
        return
    try:
        model_store.remove(model.id)
    except model_store.ModelDownloadError as error:
        dialog._tell(str(error.args[0]), wx.ICON_WARNING)
        return
    dialog.progress.ChangeValue(f"{model.name} removed. {freed} freed.")  # not spoken
    dialog.models.SetFocus()  # before Remove is disabled, so focus is never lost
    dialog._refresh()
    wx.CallAfter(dialog._announce, f"{model.name} removed. {freed} freed.")
