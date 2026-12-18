"""Exercise the same fields that Preview and Save read."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytest.importorskip("wx")

from quill.ui.podcasts.clip_editor_dialog import ClipEditorDialog  # noqa: E402


@pytest.mark.parametrize("edge", ["start_box", "end_box"])
@pytest.mark.parametrize(
    "bad", ["inf", "-inf", "1e999", "+" + "9" * 400, "9" * 4400 + ":01:23", "nan"]
)
def test_bad_time_does_not_escape_dialog(edge, bad):
    fields = SimpleNamespace(start_box=Mock(), end_box=Mock())
    fields.start_box.GetValue.return_value = "1:23"
    fields.end_box.GetValue.return_value = "+30s"
    getattr(fields, edge).GetValue.return_value = bad
    assert ClipEditorDialog._read(fields) is None
