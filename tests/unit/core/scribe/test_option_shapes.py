"""Read partially invalid preferences without discarding unrelated choices."""

import json

import pytest

from quill.core.scribe.options import load_options


@pytest.mark.parametrize("bad", [[], {"unknown": True}])
@pytest.mark.parametrize("field", ["open_results", "speak_stages", "stage_scope"])
def test_invalid_choice_only_resets_that_field(tmp_path, field, bad):
    path = tmp_path / "options.json"
    row = {"open_results": "offer", "speak_stages": "always", "download_folder": "Documents"}
    if field == "stage_scope":
        row["feedback"] = {"stage_scope": bad}
    else:
        row[field] = bad
    path.write_text(json.dumps(row))
    original = path.read_bytes()
    opts = load_options(path)
    assert opts.download_folder == "Documents"
    assert opts.open_results == ("yes" if field == "open_results" else "offer")
    assert opts.speak_stages == ("front" if field == "speak_stages" else "always")
    if field == "stage_scope":
        assert (
            opts.feedback.stage_scope
            == load_options(tmp_path / "missing.json").feedback.stage_scope
        )
    assert path.read_bytes() == original
